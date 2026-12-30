"""Offline contrasts for BR-OPENCODE; no server, plugin loader or host policy."""

from __future__ import annotations

from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "adapters/opencode/index.mjs"

FIXTURE = r"""
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { default as plugin, createOpenCodePlugin, isStackCheckDiagnostic } from './adapters/opencode/index.mjs'

const directory = mkdtempSync('/scratch/opencode-')
mkdirSync(`${directory}/src`)
mkdirSync(`${directory}/excluded`)
writeFileSync(`${directory}/src/a`, 'fixture')
const composition = {
  harness: 'opencode', version: '2.6.7', backend_sha256: 'a'.repeat(64),
  binary_sha256: 'b'.repeat(64), plugin_sha256s: ['c'.repeat(64), 'd'.repeat(64)],
  adapter_revision: 'e'.repeat(40), capability: 'direct-local-file',
  policy_sha256: 'f'.repeat(64), root: 'root-1', target: 'target-1',
}
const expected = {
  directory, server: 'server-1', workspace: 'workspace-1', snapshot: 'snap-1',
  assignment: 'assign-1', change: 'portable-bridge', scope: 'scope-1', composition,
  routes: {
    edit: { producer: 'core.edit', paths: ['src/a'] },
    write: { producer: 'core.write', paths: ['src/a'] },
    patch: { producer: 'core.patch', paths: ['src/a', 'src/b', 'src/c', 'src/d'] },
    read: { producer: 'core.read', paths: ['src/a'] },
  },
}
const veto = reason => ({ message: `BRIDGE_OPENCODE_HELD:${reason}` })
const opaque = { message: 'BRIDGE_OPENCODE_OPAQUE:route-unqualified' }
const reply = (event, decision = 'abstain', reason = 'no-objection') => ({
  version: 1, kind: 'gate-result', composition: event.composition, binding: event.binding, decision, reason,
})

async function fixture(name = 'edit', options = {}) {
  const hooks = new Map(), transforms = new Set(), sent = [], executed = []
  const nativeRefusal = new Error('native refusal')
  const config = options.expected ?? expected
  const native = {
    id: name, name, input: { codec: 'preserve-original' }, output: { codec: 'preserve-output' },
    options: { permission: 'edit', ...options.toolOptions },
    async execute(input, context) {
      if (options.executorRefuses) throw nativeRefusal
      executed.push([input, context])
      return input
    },
  }
  const gate = Object.hasOwn(options, 'gate') ? options.gate : reply
  const adapter = options.unbound ? plugin : createOpenCodePlugin({
    expected: config,
    observe: async ({ phase, tool, sessionID, id, messageID }) => ({
      directory: config.directory, server: config.server, clientServer: config.server,
      workspace: config.workspace, snapshot: config.snapshot, clientSnapshot: config.snapshot,
      assignment: config.assignment, change: config.change, scope: config.scope,
      composition: { ...config.composition, operation: tool },
      producer: config.routes[tool]?.producer, session: sessionID, call: id, message: messageID,
      ...options.override?.(phase),
    }),
    gate: gate && (async event => {
      sent.push(structuredClone(event))
      return gate(event)
    }),
  })
  const cleanup = await adapter.setup({
    location: { directory, ...options.location },
    tool: {
      async hook(key, handler) {
        hooks.set(key, handler)
        return { async dispose() { hooks.delete(key) } }
      },
      async transform(handler) {
        transforms.add(handler)
        return { async dispose() {
          transforms.delete(handler)
          if (options.disposeTransformFails) throw new Error('private disposal failure')
        } }
      },
    },
  })
  const snapshot = () => {
    const definition = { ...native }
    for (const transform of transforms)
      transform({ get: key => key === name ? definition : undefined,
        update(key, update) { if (key === name) update(definition) } })
    return definition
  }
  const definition = snapshot()
  let next = 0
  async function invoke(input, decoded = input, final = {}) {
    const context = { sessionID: 'ses_fixture', agent: 'build', messageID: 'msg_fixture',
      id: `call_${++next}`, progress: async () => {}, signal: new AbortController().signal }
    const event = { ...context, info: definition, tool: name, input, codemode: false }
    if (options.skipBefore !== true) await hooks.get('execute.before')?.(event)
    try {
      if (options.nativeRefuses) throw nativeRefusal
      return await definition.execute(decoded, { ...context, ...final })
    } finally {
      await hooks.get('execute.after')?.(event)
    }
  }
  return { definition, native, invoke, cleanup, hooks, transforms, snapshot, executed, sent, nativeRefusal }
}

const move = `*** Begin Patch
*** Add File: src/a
+*** Move to: not a header
*** Update File: src/b
*** Move to: src/c
@@
-PRIVATE_OLD
+PRIVATE_NEW
*** Delete File: src/d
*** End Patch`

const cases = {
  async decoded_target() {
    const h = await fixture()
    const preview = { path: 'src/a', oldString: 'PRIVATE_OLD', newString: 'PRIVATE_NEW' }
    await assert.rejects(h.invoke(preview, { ...preview, path: 'excluded/a' }), veto('policy-blocked'))
    assert.equal(h.executed.length, 0)
    assert.equal(h.sent.length, 0)
  },
  async move_endpoints() {
    const h = await fixture('patch')
    for (const needle of ['src/a', 'src/b', 'src/c', 'src/d']) {
      const decoded = move.replace(needle, 'excluded/x')
      await assert.rejects(h.invoke({ patchText: move }, { patchText: decoded }), veto('policy-blocked'))
    }
    assert.equal(h.executed.length, 0)
    assert.equal(h.sent.length, 0)
    const args = { patchText: move.replaceAll('\n', '\r\n') }
    assert.equal(await h.invoke(args), args)
    assert.equal(h.executed.length, 1)
    assert.equal(h.sent.length, 1)
  },
  async allowed_once() {
    const h = await fixture('write')
    const initial = { path: 'preview', content: 'INITIAL_PRIVATE' }
    const final = { path: 'src/a', content: 'FINAL_PRIVATE', sessionID: 'agent-spoof', approved: true }
    assert.equal(await h.invoke(initial, final), final)
    assert.equal(h.executed.length, 1)
    assert.equal(h.executed[0][0], final)
    assert.equal(h.executed[0][1].id, 'call_1')
    assert.equal(h.definition.input, h.native.input)
    assert.equal(h.definition.output, h.native.output)
    assert.equal(h.definition.options, h.native.options)
    const wire = h.sent[0]
    const digest = createHash('sha256').update(
      'bridge.opencode.request.v1\0' + JSON.stringify([
        'assign-1', 'portable-bridge', 'scope-1', 'snap-1', 'write',
        { approved: true, content: 'FINAL_PRIVATE', path: 'src/a', sessionID: 'agent-spoof' },
      ]),
    ).digest('hex')
    assert.deepEqual(wire, {
      version: 1, kind: 'native-event', phase: 'final', composition: { ...composition, operation: 'write' },
      binding: { session: 'ses_fixture', root: 'root-1', target: 'target-1', call: 'call_1',
        request_sha256: digest },
    })
    for (const secret of ['PRIVATE', 'agent-spoof', 'approved', 'src/a', directory])
      assert.ok(!JSON.stringify(wire).includes(secret))
  },
  async native_refusal() {
    for (const options of [{ nativeRefuses: true }, { executorRefuses: true }]) {
      const h = await fixture('edit', options)
      await assert.rejects(h.invoke({ path: 'src/a' }), err => err === h.nativeRefusal)
      assert.equal(h.executed.length, 0)
      assert.equal(h.sent.length, options.nativeRefuses ? 0 : 1)
    }
  },
  async provider_opaque() {
    const args = { path: 'src/a', id: 'known-skill', knownProducer: true, content: 'PRIVATE' }
    for (const [tool, input, options] of [
      ['skill', args, {}],
      ['read', args, { override: () => ({ producer: 'unbound.reader' }) }],
      ['read', args, { toolOptions: { namespace: 'mcp' } }],
      ['read', { path: 'skill://known-skill/SKILL.md' }, {}],
      ['shell', { command: '/trusted/stack-check bridge --json --dag' }, {}],
    ]) {
      const h = await fixture(tool, options)
      await assert.rejects(h.invoke(input), opaque)
      assert.equal(h.executed.length, 0)
      assert.equal(h.sent.length, 0)
    }
    const local = await fixture('read')
    const input = { path: 'src/a' }
    assert.equal(await local.invoke(input), input)
    assert.equal(local.executed.length, 1)
  },
  async backend_opaque() {
    for (const options of [
      { override: () => ({ clientServer: 'another-server' }) },
      { override: () => ({ clientSnapshot: 'another-snapshot' }) },
      { override: () => ({ server: 'other-server', clientServer: 'other-server' }) },
      { override: () => ({ workspace: 'another-workspace' }) },
      { location: { workspaceID: 'remote' } },
      { location: { directory: '/scratch/unknown-local-root' } },
    ]) {
      const h = await fixture('edit', options)
      await assert.rejects(h.invoke({ path: 'src/a' }), opaque)
      assert.equal(h.executed.length, 0)
      assert.equal(h.sent.length, 0)
    }
  },
  async backend_identity_opaque() {
    const backend_sha256 = process.argv[2] === 'different' ? '9'.repeat(64) : null
    const rejectedVisit = Number(process.argv[3])
    const phases = []
    const h = await fixture('edit', { override: phase => {
      phases.push(phase)
      if (phases.length === rejectedVisit) {
        return { composition: { ...composition, operation: 'edit', backend_sha256 } }
      }
    } })
    await assert.rejects(h.invoke({ path: 'src/a' }), opaque)
    assert.deepEqual(phases, ['before', 'final', 'final'].slice(0, rejectedVisit))
    assert.equal(h.sent.length, rejectedVisit === 3 ? 1 : 0)
    assert.equal(h.executed.length, 0)
  },
  async drift() {
    for (const options of [
      { override: phase => phase === 'final' && ({ composition: {
        ...composition, operation: 'edit', binary_sha256: '9'.repeat(64) } }) },
      { override: phase => phase === 'final' && ({ composition: {
        ...composition, operation: 'edit', plugin_sha256s: [...composition.plugin_sha256s].reverse() } }) },
      { override: phase => phase === 'final' && ({ assignment: 'different' }) },
      { override: phase => phase === 'final' && ({ call: 'call_other' }) },
    ]) {
      const h = await fixture('edit', options)
      await assert.rejects(h.invoke({ path: 'src/a' }), veto('binding-drift'))
      assert.equal(h.executed.length, 0)
      assert.equal(h.sent.length, 0)
    }
    for (const final of [{ sessionID: 'ses_other' }, { id: 'call_other' }, { messageID: 'msg_other' }]) {
      const h = await fixture()
      await assert.rejects(h.invoke({ path: 'src/a' }, undefined, final), veto('binding-drift'))
      assert.equal(h.executed.length, 0)
      assert.equal(h.sent.length, 0)
    }
    const args = { path: 'src/a', oldString: 'old', newString: 'new' }
    const h = await fixture('edit', { gate: event => {
      args.path = 'excluded/a'
      return reply(event)
    } })
    await assert.rejects(h.invoke(args), veto('binding-drift'))
    assert.equal(h.executed.length, 0)
  },
  async unavailable_gate() {
    for (const [gate, reason] of [
      [null, 'gate-unavailable'],
      [() => { throw new Error('PRIVATE_GATE_FAILURE') }, 'gate-unavailable'],
      [event => reply(event, 'allow', 'no-objection'), 'gate-unavailable'],
      [event => ({ ...reply(event), binding: { ...event.binding, call: 'old' } }), 'binding-drift'],
      [event => reply(event, 'refuse', 'policy-blocked'), 'policy-blocked'],
    ]) {
      const h = await fixture('edit', { gate })
      await assert.rejects(h.invoke({ path: 'src/a' }), veto(reason))
      assert.equal(h.executed.length, 0)
    }
    const unbound = await fixture('write', { unbound: true })
    await assert.rejects(unbound.invoke({ path: 'src/a' }), veto('identity-unbound'))
    assert.equal(unbound.executed.length, 0)
    const skipped = await fixture('edit', { skipBefore: true })
    await assert.rejects(skipped.invoke({ path: 'src/a' }), veto('binding-drift'))
    assert.equal(skipped.executed.length, 0)
  },
  async ambiguous_paths() {
    const h = await fixture('edit')
    symlinkSync(`${directory}/excluded`, `${directory}/src/link`)
    for (const path of [
      'src/../src/a', '/outside', '~/a', 'src//a', 'src/a\n', 'remote:src/a',
    ]) {
      await assert.rejects(h.invoke({ path: 'src/a' }, { path }), opaque)
    }
    await assert.rejects(h.invoke({ path: 'src/a' }, { path: 'src/link/a' }), veto('policy-blocked'))
    assert.equal(h.sent.length, 0)
    assert.equal(h.executed.length, 0)
    const linked = await fixture('edit', { expected: {
      ...expected, routes: { edit: { producer: 'core.edit', paths: ['src/link/a'] } },
    } })
    await assert.rejects(linked.invoke({ path: 'src/link/a' }), opaque)
    await assert.rejects(linked.invoke({ path: 'src/a' }, { path: 'src/link/a' }), opaque)
    assert.equal(linked.sent.length, 0)
    assert.equal(linked.executed.length, 0)
    const patch = await fixture('patch')
    for (const text of [
      move.replace('\n*** Move', '\n *** Move'), move.replace('\n*** Move to:', '\n*** Rename:'),
      move.replace('*** Move to: src/c', '@@\n*** Move to: src/c'),
      move.replace('*** End Patch', '*** Add File: src/c'), move + '\ntrailer',
    ]) await assert.rejects(patch.invoke({ patchText: text }), opaque)
    assert.equal(h.executed.length + patch.executed.length, 0)
  },
  async cleanup_owns_registration() {
    const h = await fixture('edit')
    h.hooks.set('external.hook', () => {})
    await h.cleanup()
    assert.deepEqual([...h.hooks.keys()], ['external.hook'])
    assert.equal(h.transforms.size, 0)
    assert.equal(h.snapshot().execute, h.native.execute)
    await assert.rejects(h.invoke({ path: 'src/a' }), veto('binding-drift'))
    assert.equal(h.executed.length, 0)
  },
  async cleanup_after_error() {
    const h = await fixture('edit', { disposeTransformFails: true })
    h.hooks.set('external.hook', () => {})
    await assert.rejects(h.cleanup(), veto('route-unqualified'))
    assert.deepEqual([...h.hooks.keys()], ['external.hook'])
    assert.equal(h.transforms.size, 0)
  },
  async literal_diagnostic() {
    const bin = '/trusted/bin/stack-check'
    for (const flags of ['--json', '--dag', '--json --dag']) {
      assert.equal(isStackCheckDiagnostic(`${bin} example ${flags}`, bin), true)
    }
    for (const flags of ['--dag --json', '--json  --dag', '--json --dag\n', '--json --dag; pwd', '--json --dag --x']) {
      assert.equal(isStackCheckDiagnostic(`${bin} example ${flags}`, bin), false)
    }
    assert.equal(isStackCheckDiagnostic('/other/stack-check example --json --dag', bin), false)
  },
}
if (!Object.hasOwn(cases, process.argv[1])) throw new Error('unknown fixture case')
await cases[process.argv[1]]()
"""


class OpenCodeAdapterTest(unittest.TestCase):
    def exercise(self, case: str, *args: str) -> None:
        self.assertTrue(ENTRY.is_file(), f"No OpenCode plugin to exercise {case}")
        completed = subprocess.run(
            ["/usr/bin/node", "--jitless", "--max-old-space-size=64", "--input-type=module",
             "-e", FIXTURE, case, *args],
            cwd=ROOT, capture_output=True, text=True, check=False, timeout=8,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_decoded_excluded_target_has_zero_effects(self) -> None:
        self.exercise("decoded_target")

    def test_every_decoded_patch_endpoint_including_moves_is_checked(self) -> None:
        self.exercise("move_endpoints")

    def test_permitted_control_executes_once_without_exposing_arguments(self) -> None:
        self.exercise("allowed_once")

    def test_native_refusal_is_not_retried_or_converted(self) -> None:
        self.exercise("native_refusal")

    def test_skill_shadow_and_virtual_reader_remain_opaque(self) -> None:
        self.exercise("provider_opaque")

    def test_another_server_workspace_or_snapshot_cannot_borrow_attestation(self) -> None:
        self.exercise("backend_opaque")

    def test_changed_or_unknown_backend_is_opaque_at_every_visit(self) -> None:
        for backend in ("different", "unknown"):
            for visit in (1, 2, 3):
                with self.subTest(backend=backend, visit=visit):
                    self.exercise("backend_identity_opaque", backend, str(visit))

    def test_call_or_composition_drift_refuses_without_effects(self) -> None:
        self.exercise("drift")

    def test_missing_or_invalid_gate_cannot_authorize_dispatch(self) -> None:
        self.exercise("unavailable_gate")

    def test_ambiguous_paths_do_not_become_file_targets(self) -> None:
        self.exercise("ambiguous_paths")

    def test_cleanup_disposes_only_own_registrations(self) -> None:
        self.exercise("cleanup_owns_registration")

    def test_cleanup_retires_remaining_registrations_after_disposal_failure(self) -> None:
        self.exercise("cleanup_after_error")

    def test_combined_diagnostic_is_a_literal_not_shell_permission(self) -> None:
        self.exercise("literal_diagnostic")
