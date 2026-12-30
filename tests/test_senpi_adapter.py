"""Offline BR-SENPI hook and read-only transport contrasts; no native host."""

from __future__ import annotations

from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
NODE = ("/usr/bin/node", "--jitless", "--no-expose-wasm", "--v8-pool-size=1",
        "--max-semi-space-size=1", "--max-old-space-size=48")

TRANSPILE = r"""
const { transformFileSync } = require('@babel/core')
const { code } = transformFileSync('adapters/senpi/index.ts', {
  babelrc: false, configFile: false,
  plugins: ['@babel/plugin-transform-typescript', '@babel/plugin-transform-modules-commonjs'],
})
process.stdout.write(code)
"""

FIXTURE = r"""
const assert = require('node:assert/strict')
const { createHash } = require('node:crypto')
const { mkdirSync, mkdtempSync, linkSync, symlinkSync, writeFileSync } = require('node:fs')
const { resolve } = require('node:path')
const Module = require('node:module')
const filename = resolve('adapters/senpi/index.ts')
const compiled = new Module(filename, module)
compiled.filename = filename
compiled._compile(process.argv[2], filename)
const adapter = compiled.exports

const directory = mkdtempSync('/scratch/senpi-')
mkdirSync(`${directory}/allowed`)
writeFileSync(`${directory}/allowed/a`, 'fixture')
writeFileSync(`${directory}/allowed/b`, 'fixture')
const row = {
  harness: 'omo', version: '5.1.201', backend_sha256: 'a'.repeat(64),
  binary_sha256: 'b'.repeat(64), plugin_sha256s: ['c'.repeat(64), 'd'.repeat(64)],
  adapter_revision: 'e'.repeat(40), operation: 'edit', capability: 'direct',
  policy_sha256: 'f'.repeat(64), root: 'root-fixture', target: 'local-fixture',
}
const input = (path = 'allowed/a', newText = 'PRIVATE_NEW') =>
  ({ path, edits: [{ oldText: 'PRIVATE_OLD', newText }] })
const context = (id = 'session-1', cwd = directory) => ({
  cwd, sessionManager: { getSessionId: () => id },
})
const event = (id, args = input(), parentToolCallId) => ({
  toolName: 'edit', toolCallId: id, parentToolCallId, input: args,
})
const callID = id => `call-${createHash('sha256').update(id).digest('hex')}`
const expectedDigest = args => createHash('sha256').update('bridge.senpi.request.v1\0')
  .update(JSON.stringify(['assignment-1', 'portable-bridge', 'local', 'snapshot-1', 'edit', {
    edits: [{ newText: args.edits[0].newText, oldText: args.edits[0].oldText }], path: args.path,
  }])).digest('hex')

function fixture(options = {}) {
  const hooks = new Map(), tools = new Map(), observed = [], effects = [], sightings = []
  const pi = {
    cwd: options.cwd ?? directory,
    sessionKind: options.worker ? 'worker' : 'interactive',
    placement: options.placement ?? 'fused',
    on(name, handler) { hooks.set(name, handler) },
    registerTool(tool) { tools.set(tool.name, tool) },
  }
  function trusted(identity) {
    sightings.push(identity)
    const { phase, session, call, parent, tool } = identity
    const resolverReturn = options.resolverReturn?.(phase)
    if (resolverReturn !== undefined) return resolverReturn
    if (!/^session-[12]$/.test(session) || tool !== 'edit') return
    const capability = options.worker ? 'delegated' : parent ? 'nested' : options.parallel ? 'parallel' : 'direct'
    return {
      session, call, parent, directory,
      assignment: 'assignment-1', change: 'portable-bridge', scope: 'local', snapshot: 'snapshot-1',
      composition: { ...row, capability }, paths: ['allowed/a', 'allowed/b'],
      ...options.override?.(phase),
    }
  }
  const extension = options.unbound ? adapter.default : adapter.createSenpiExtension({
    query: options.query,
    observe: options.noObserver ? undefined : trusted,
    record(message) {
      if (options.dropChecked) throw Error('PRIVATE_OBSERVER_FAILURE')
      const sinkReturn = options.sinkReturn?.(message.message.phase ?? 'gate-result')
      if (sinkReturn !== undefined) return sinkReturn
      observed.push(structuredClone(message))
    },
  })
  extension(pi)
  async function emit(phase, e, ctx = context()) {
    return hooks.get(phase)?.({ type: phase, ...e }, ctx)
  }
  async function result(e, ctx = context(), isError = false) {
    return emit('tool_result', {
      ...e, content: [{ type: 'text', text: 'PRIVATE_RESULT' }],
      details: { body: 'PRIVATE_DETAIL' }, isError,
    }, ctx)
  }
  async function invoke(e, ctx = context(), options = {}) {
    const decision = await emit('tool_call', e, ctx)
    if (decision?.block || options.nativeRefusal) return decision
    const final = { ...e, input: structuredClone(options.finalArgs ?? e.input) }
    const readyReply = await emit('tool_call_ready', final, ctx)
    effects.push(final)
    const resultReply = await result(final, ctx)
    assert.equal(readyReply, undefined, 'ready is observation-only')
    assert.equal(resultReply, undefined, 'result is not rewritten')
    return decision
  }
  const events = () => observed.map(record => record.message)
  const phases = () => events().filter(e => e.kind === 'native-event').map(e => e.phase)
  return { emit, result, invoke, events, phases, observed, effects, sightings, tools }
}

async function exerciseCallback(options) {
  const h = fixture(options)
  let unhandled = 0
  const onUnhandled = () => { ++unhandled }
  process.on('unhandledRejection', onUnhandled)
  try {
    const decision = await h.invoke(event('callback-contrast'))
    await new Promise(resolve => setImmediate(resolve))
    return { decision, effects: h.effects.length, phases: h.phases(), unhandled }
  } finally {
    process.off('unhandledRejection', onUnhandled)
  }
}

const privateRejection = () => Promise.reject(Error('PRIVATE_CALLBACK_FAILURE'))
const unavailable = { block: true, reason: 'BRIDGE_SENPI_HELD:gate-unavailable' }

const cases = {
  async scoped_veto() {
    const h = fixture()
    const reply = await h.invoke(event('blocked', input('excluded/a')))
    assert.equal(h.effects.length, 0, 'excluded edit entered the executor')
    assert.deepEqual(reply, { block: true, reason: 'BRIDGE_SENPI_HELD:policy-blocked' })
    const [checked, gate] = h.events()
    assert.equal(checked.phase, 'checked')
    assert.equal(checked.binding.call, callID('blocked'))
    assert.deepEqual(gate, {
      version: 1, kind: 'gate-result', composition: checked.composition,
      binding: checked.binding, decision: 'refuse', reason: 'policy-blocked',
    })
    assert(!h.phases().includes('final'), 'no ready evidence for a blocked call')
  },
  async final_drift() {
    const h = fixture()
    const changed = input('excluded/a', 'PRIVATE_FINAL')
    assert.equal(await h.invoke(event('changed'), context(), { finalArgs: changed }), undefined)
    assert.equal(h.effects.length, 1, 'observation did not claim a veto')
    assert.deepEqual(h.phases(), ['checked', 'final', 'result'], 'checked/final/result correlation is missing')
    const [checked, gate, final, result] = h.events()
    assert.equal(gate.decision, 'abstain')
    assert.equal(checked.binding.request_sha256, expectedDigest(input()))
    assert.equal(final.binding.request_sha256, expectedDigest(changed))
    assert.notEqual(checked.binding.request_sha256, final.binding.request_sha256)
    assert.deepEqual(result.binding, final.binding)
    assert.deepEqual(result.composition, final.composition)
    assert.equal(h.observed.find(record => record.message.phase === 'final').status, 'argument-drift')
    assert.equal(h.observed.find(record => record.message.phase === 'result').status, 'argument-drift')
    assert.doesNotMatch(JSON.stringify(h.observed), /PRIVATE|excluded\/a|allowed\/a|\/scratch|"L4"/)
  },
  async direct() {
    const h = fixture()
    assert.equal(await h.invoke(event('a')), undefined)
    assert.equal(h.effects.length, 1)
    assert.deepEqual(h.phases(), ['checked', 'final', 'result'])
    assert(h.events().every(item => item.composition.capability === 'direct'))
    assert.equal(h.observed.find(record => record.message.phase === 'final').status, 'observed')
    const refused = fixture()
    assert.equal(await refused.invoke(event('b'), context(), { nativeRefusal: true }), undefined)
    assert.equal(refused.effects.length, 0)
    assert.equal(refused.events().find(item => item.kind === 'gate-result').decision, 'abstain')
    assert(!refused.phases().includes('final'))
  },
  async nested() {
    const h = fixture()
    const child = event('tool/1', input(), 'tool')
    assert.equal(await h.invoke(child), undefined)
    assert.deepEqual(h.phases(), ['checked', 'final', 'result'])
    assert(h.events().every(item => item.composition.capability === 'nested'))
    assert(h.events().every(item => item.binding.call === callID('tool/1')))
    const count = h.observed.length
    await h.result(event('tool/reported-1', input(), 'tool'))
    assert.equal(h.observed.length, count)
    const bad = fixture({ override: () => ({ composition: row }) })
    assert((await bad.invoke(child)).block, 'direct evidence was borrowed by a nested call')
  },
  async parallel() {
    const h = fixture({ parallel: true })
    const blocked = event('blocked', input('excluded/a'))
    const permitted = event('allowed')
    const concurrentlyPermitted = event('allowed-2', input('allowed/b'))
    assert((await h.emit('tool_call', blocked)).block)
    assert.equal(await h.emit('tool_call', permitted), undefined)
    assert.equal(await h.emit('tool_call', concurrentlyPermitted), undefined)
    await h.emit('tool_call_ready', permitted)
    await h.emit('tool_call_ready', concurrentlyPermitted)
    await h.result(concurrentlyPermitted)
    await h.result(blocked, context(), true)
    await h.result(permitted)
    assert.deepEqual(h.events().filter(e => e.phase === 'result').map(e => e.binding.call),
      [callID('allowed-2'), callID('allowed')])
    for (const e of h.events().filter(e => e.binding.call === callID('blocked'))) {
      assert.notEqual(e.phase, 'final')
      assert.notEqual(e.decision, 'abstain')
    }
    assert(h.events().every(item => item.composition.capability === 'parallel'))
  },
  async delegated() {
    const h = fixture({ worker: true, override: phase => phase === 'checked' ? { session: 'session-1' } : {} })
    assert((await h.invoke(event('same'), context('session-2'))).block)
    assert.equal(h.effects.length, 0)
    const independent = fixture({ worker: true })
    assert.equal(await independent.invoke(event('same'), context('session-2')), undefined)
    assert(independent.events().every(item => item.binding.session === 'session-2' &&
      item.composition.capability === 'delegated'))
  },
  async gaps_and_replays() {
    for (const options of [
      { unbound: true }, { noObserver: true }, { placement: 'hand' }, { dropChecked: true },
      { override: () => ({ composition: { ...row, plugin_sha256s: null } }) },
    ]) {
      const h = fixture(options)
      assert((await h.invoke(event('held'))).block)
      assert.equal(h.effects.length, 0)
    }
    const h = fixture()
    assert((await h.invoke(event('codemode-45bdf369-3e40-4a88-a6c5-8d133cae6463'))).block)
    assert((await h.invoke(event('ephemeral'), { ...context(), issuedByModel: false })).block)
    assert.equal(h.sightings.length, 0)
    const e = event('one')
    assert.equal(await h.emit('tool_call', e), undefined)
    assert.equal(await h.emit('tool_call_ready', e), undefined)
    await h.result(e, context('session-2'))
    assert(!h.phases().includes('result'))
    await h.result(e)
    await h.result(e)
    assert.deepEqual(h.phases(), ['checked', 'final', 'result'])
    assert((await h.emit('tool_call', e)).block)
    for (const toolName of ['apply_patch', 'write', 'bash', 'eval', 'task']) {
      assert.equal(await h.emit('tool_call', { ...e, toolName }), undefined)
    }
    assert.equal(h.events().filter(item => item.kind === 'gate-result').length, 1)
    const stale = fixture({ override: phase => phase === 'checked' ? {} : ({
      composition: { ...row, plugin_sha256s: [...row.plugin_sha256s].reverse() },
    }) })
    assert.equal(await stale.invoke(e), undefined)
    assert.deepEqual(stale.phases(), ['checked'])
  },
  async unavailable_ready_cannot_be_replaced() {
    const h = fixture()
    const call = event('first-ready-only')
    assert.equal(await h.emit('tool_call', call), undefined)
    const malformed = { ...call.input }
    malformed.cycle = malformed
    await h.emit('tool_call_ready', { ...call, input: malformed })
    await h.emit('tool_call_ready', call)
    await h.result(call)
    assert.deepEqual(h.phases(), ['checked'], 'a replay repaired missing authoritative ready evidence')
  },
  async async_pre_call_sink() {
    for (const [phase, phases] of [['checked', []], ['gate-result', ['checked']]]) {
      for (const returned of [privateRejection, () => Promise.resolve()]) {
        assert.deepEqual(await exerciseCallback({ sinkReturn: current => {
          if (current === phase) return returned()
        } }), { decision: unavailable, effects: 0, phases, unhandled: 0 },
        `async sink at ${phase} must hold the edit without leaking a rejection`)
      }
    }
    let thenInvoked = false
    assert.deepEqual(await exerciseCallback({ sinkReturn: () => ({
      then() { thenInvoked = true },
    }) }), { decision: unavailable, effects: 0, phases: [], unhandled: 0 })
    assert.equal(thenInvoked, false, 'an unsupported thenable must not be used')
  },
  async async_observation_sink() {
    for (const [phase, phases] of [['final', ['checked']], ['result', ['checked', 'final']]]) {
      assert.deepEqual(await exerciseCallback({ sinkReturn: current => {
        if (current === phase) return privateRejection()
      } }), { decision: undefined, effects: 1, phases, unhandled: 0 },
      `async sink at ${phase} cannot veto or complete final evidence`)
    }
  },
  async async_pre_call_resolver() {
    assert.deepEqual(await exerciseCallback({ resolverReturn: privateRejection }),
      { decision: unavailable, effects: 0, phases: [], unhandled: 0 },
      'async resolver at checked must hold the edit without leaking a rejection')
  },
  async async_observation_resolver() {
    for (const [phase, phases] of [['final', ['checked']], ['result', ['checked', 'final']]]) {
      assert.deepEqual(await exerciseCallback({ resolverReturn: current => {
        if (current === phase) return privateRejection()
      } }), { decision: undefined, effects: 1, phases, unhandled: 0 },
      `async resolver at ${phase} cannot veto or complete final evidence`)
    }
  },
  async target_aliases() {
    symlinkSync('a', `${directory}/allowed/link`)
    linkSync(`${directory}/allowed/b`, `${directory}/allowed/hard`)
    const h = fixture({ override: () => ({ paths: ['allowed/a', 'allowed/b', 'allowed/link'] }) })
    for (const path of ['@allowed/a', '~/allowed/a', 'allowed/../allowed/a', '/outside',
      'allowed/link', 'allowed/b', 'allowed/missing']) {
      assert((await h.invoke(event(`call-${h.sightings.length}-${path.length}`, input(path)))).block)
    }
    assert.equal(h.effects.length, 0)
  },
  async real_envelope() {
    const cwd = process.cwd()
    const h = fixture({ cwd, query: { directory: cwd, executable: resolve('bin/bridge') } })
    const tool = h.tools.get('bridge')
    assert(tool && tool.workspaceEffect === 'read', 'missing native read-only Bridge tool')
    const send = args => tool.execute('read', args, new AbortController().signal, undefined, context('session-1', cwd))
    const request_json = '{"version":1,"operation":"classify","change":"portable-bridge",' +
      '"scope":"local","snapshot":null,"inputs":{"kind":"change"}}'
    const good = await send({ request_json })
    const envelope = JSON.parse(good.content[0].text)
    assert.equal(envelope.decision, 'ok')
    assert.equal(envelope.operation, 'classify')
    assert.equal(envelope.execution_authorized, false)
    assert.equal(envelope.change, 'portable-bridge')
    for (const request of [request_json.replace('"version":1', '"version":1.0'),
      request_json.replace('"version":1', '"version":1,"version":1')]) {
      const result = await send({ request_json: request })
      assert.equal(result.isError, true)
      assert.equal(JSON.parse(result.content[0].text).decision, 'error')
    }
    await assert.rejects(send({ request_json, executable: '/bin/echo' }), /BRIDGE_SENPI_QUERY/)
    const unavailable = fixture({ unbound: true }).tools.get('bridge')
    await assert.rejects(unavailable.execute('read', { request_json }, undefined, undefined, context()),
      /BRIDGE_SENPI_QUERY:identity-unbound/)
  },
}

assert(Object.hasOwn(cases, process.argv[1]), 'unknown fixture case')
cases[process.argv[1]]().catch(error => { console.error(error); process.exitCode = 1 })
"""


class SenpiAdapterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        completed = subprocess.run(
            [*NODE, "-e", TRANSPILE], cwd=ROOT, capture_output=True, text=True,
            check=False, timeout=15,
        )
        if completed.returncode:
            raise AssertionError(completed.stderr)
        cls.compiled = completed.stdout

    def exercise(self, case: str) -> None:
        completed = subprocess.run(
            [*NODE, "-e", FIXTURE, case, self.compiled],
            cwd=ROOT, capture_output=True, text=True, check=False, timeout=12,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertNotIn("PRIVATE_CALLBACK_FAILURE", completed.stdout + completed.stderr)

    def test_ac_senpi_veto_out_of_scope_before_effect(self) -> None:
        self.exercise("scoped_veto")

    def test_ac_senpi_observe_final_argument_drift_without_veto(self) -> None:
        self.exercise("final_drift")

    def test_direct_control_preserves_native_refusal(self) -> None:
        self.exercise("direct")

    def test_nested_call_requires_its_own_composition(self) -> None:
        self.exercise("nested")

    def test_ac_senpi_veto_parallel_sibling_cannot_use_denial_as_success(self) -> None:
        self.exercise("parallel")

    def test_delegated_call_requires_its_own_session_binding(self) -> None:
        self.exercise("delegated")

    def test_unknown_routes_changed_compositions_and_replay_are_not_evidence(self) -> None:
        self.exercise("gaps_and_replays")

    def test_unavailable_first_ready_cannot_be_replaced_by_replay(self) -> None:
        self.exercise("unavailable_ready_cannot_be_replaced")

    def test_async_pre_call_sink_holds_without_unhandled_rejection(self) -> None:
        self.exercise("async_pre_call_sink")

    def test_async_observation_sink_cannot_veto_or_complete_evidence(self) -> None:
        self.exercise("async_observation_sink")

    def test_async_pre_call_resolver_holds_without_unhandled_rejection(self) -> None:
        self.exercise("async_pre_call_resolver")

    def test_async_observation_resolver_cannot_veto_or_complete_evidence(self) -> None:
        self.exercise("async_observation_resolver")

    def test_ambiguous_and_linked_edit_targets_have_no_effect(self) -> None:
        self.exercise("target_aliases")

    def test_bridge_tool_runs_real_read_only_envelope_transport(self) -> None:
        self.exercise("real_envelope")
