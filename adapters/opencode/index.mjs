import { createHash } from 'node:crypto'
import { lstatSync } from 'node:fs'
import { isDeepStrictEqual } from 'node:util'

const id = 'openspec.bridge.opencode'
const direct = ['edit', 'write', 'patch', 'read']
const identifiers = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$(?![\s\S])/
const digest = /^[0-9a-f]{64}$(?![\s\S])/
const revision = /^(?:[0-9a-f]{40}|[0-9a-f]{64})$(?![\s\S])/
const decisionReasons = new Set(['policy-blocked', 'identity-unbound', 'gate-unavailable',
  'route-unqualified', 'binding-drift'])
const maxPending = 128

function held(reason) {
  throw new Error(`BRIDGE_OPENCODE_HELD:${reason}`)
}

function opaque() {
  throw new Error('BRIDGE_OPENCODE_OPAQUE:route-unqualified')
}

function identifier(value) {
  return typeof value === 'string' && identifiers.test(value)
}

function matches(pattern, value) {
  return typeof value === 'string' && pattern.test(value)
}

function native(info, name) {
  return info?.id === name && info.name === name && info.options?.namespace === undefined
}

// Narrow lexical classification only. No shell hook consumes this as permission.
export function isStackCheckDiagnostic(command, executable) {
  if (typeof command !== 'string' || typeof executable !== 'string' ||
      !/^\/(?:[A-Za-z0-9_.-]+\/)*stack-check$(?![\s\S])/.test(executable) ||
      !absolutePath(executable) || !command.startsWith(`${executable} `)) return false
  return /^[a-z0-9][a-z0-9-]{0,127} (?:--dag|--json(?: --dag)?)$(?![\s\S])/
    .test(command.slice(executable.length + 1))
}

function relativePath(value) {
  return typeof value === 'string' && value.length <= 4096 && value === value.trim() &&
    !/^~(?:\/|$)|^[^/]*:|[\\\p{Cc}\p{Cs}]/u.test(value) &&
    value.split('/').every(part => part && part !== '.' && part !== '..' && part === part.trim())
}

function absolutePath(value) {
  return typeof value === 'string' && value.startsWith('/') && relativePath(value.slice(1))
}

function localTarget(directory, operand) {
  if (typeof operand !== 'string') opaque()
  // Absolute native file operands may name only a file under the bound root.
  const prefix = `${directory}/`
  const target = operand.startsWith(prefix) ? operand.slice(prefix.length) : operand
  if (!relativePath(target)) opaque()
  return target
}

function checkFilesystem(directory, target, name) {
  // Inspect every component, including the root's ancestors. Missing parents,
  // filesystem errors, links and special files lack a proved local target.
  const parts = `${directory}/${target}`.slice(1).split('/')
  let path = ''
  for (const [index, part] of parts.entries()) {
    path += `/${part}`
    const leaf = index === parts.length - 1
    let entry
    try {
      entry = lstatSync(path)
    } catch (error) {
      if (leaf && name !== 'read' && error?.code === 'ENOENT') return
      opaque()
    }
    if (leaf ? !entry.isFile() || entry.nlink !== 1 : !entry.isDirectory()) opaque()
  }
}

// Parse an unambiguous subset of native patch file operations, never a prefix
// of an unsupported patch. Treat a move as two endpoints of the same call.
function patchTargets(text) {
  if (typeof text !== 'string' || text.length > 1024 * 1024) opaque()
  const normalized = text.replace(/\r\n/g, '\n')
  if (normalized.includes('\r')) opaque()
  const lines = normalized.replace(/\n$/, '').split('\n')
  if (lines.shift() !== '*** Begin Patch' || lines.pop() !== '*** End Patch') opaque()
  const paths = []
  let mode
  for (const line of lines) {
    const header = /^\*\*\* (Add File|Update File|Delete File|Move to): (.+)$/.exec(line)
    if (header) {
      const [, next, path] = header
      if (next === 'Move to' && mode !== 'Update File') opaque()
      paths.push(path)
      if (paths.length > 128) opaque()
      mode = next
    } else if (mode === 'Add File' && line.startsWith('+')) {
      continue
    } else if (['Update File', 'Move to', 'hunk'].includes(mode) &&
        (line === '' || line === '*** End of File' || /^(?:@@(?: |$)|[ +\-])/.test(line)) &&
        !/^\s+\*\*\*/u.test(line)) {
      mode = 'hunk'
    } else {
      opaque()
    }
  }
  if (!paths.length) opaque()
  return paths
}

function checkedTargets(name, root, route, input) {
  const operands = name === 'patch' ? patchTargets(input.patchText) : [input.path]
  const targets = operands.map(operand => localTarget(root, operand))
  if (!targets.every(target => route.paths.includes(target))) held('policy-blocked')
  for (const target of targets) checkFilesystem(root, target, name)
}

function canonical(value, depth = 0) {
  if (depth > 32) opaque()
  if (value === null || typeof value === 'boolean' || typeof value === 'string' ||
      (typeof value === 'number' && Number.isFinite(value))) return value
  if (Array.isArray(value)) return value.map(item => canonical(item, depth + 1))
  if (value === null || typeof value !== 'object' ||
      ![Object.prototype, null].includes(Object.getPrototypeOf(value))) opaque()
  const result = Object.create(null)
  for (const key of Object.keys(value).sort()) {
    const entry = Object.getOwnPropertyDescriptor(value, key)
    if (!Object.hasOwn(entry, 'value')) opaque()
    result[key] = canonical(entry.value, depth + 1)
  }
  return result
}

function requestDigest(expected, name, input) {
  const normalized = canonical(input)
  if (normalized === null || typeof normalized !== 'object' || Array.isArray(normalized)) opaque()
  const data = JSON.stringify([
    expected.assignment, expected.change, expected.scope, expected.snapshot, name, normalized,
  ])
  if (Buffer.byteLength(data) > 4 * 1024 * 1024) opaque()
  return [createHash('sha256').update('bridge.opencode.request.v1\0').update(data).digest('hex'), normalized]
}

function lock(expected) {
  const row = expected?.composition
  if (!absolutePath(expected?.directory) || !['server', 'workspace', 'snapshot', 'assignment', 'change', 'scope']
    .every(key => identifier(expected[key])) || row?.harness !== 'opencode' ||
    !['version', 'capability', 'root', 'target'].every(key => identifier(row[key])) ||
    row.capability !== 'direct-local-file' ||
    !['backend_sha256', 'binary_sha256', 'policy_sha256'].every(key => matches(digest, row[key])) ||
    !matches(revision, row.adapter_revision) || !Array.isArray(row.plugin_sha256s) ||
    !Array.from(row.plugin_sha256s).every(value => matches(digest, value))) held('identity-unbound')

  const routes = Object.create(null)
  for (const name of Object.keys(expected.routes ?? {})) {
    const route = expected.routes[name]
    if (!direct.includes(name) || !identifier(route?.producer) || !Array.isArray(route.paths) ||
        !Array.from(route.paths).every(relativePath)) held('identity-unbound')
    routes[name] = { producer: route.producer, paths: [...route.paths] }
  }
  return {
    directory: expected.directory, server: expected.server, workspace: expected.workspace,
    snapshot: expected.snapshot, assignment: expected.assignment, change: expected.change, scope: expected.scope,
    composition: {
      harness: row.harness, version: row.version, backend_sha256: row.backend_sha256,
      binary_sha256: row.binary_sha256, plugin_sha256s: [...row.plugin_sha256s],
      adapter_revision: row.adapter_revision, capability: row.capability, policy_sha256: row.policy_sha256,
      root: row.root, target: row.target,
    },
    routes,
  }
}

function identity(context) {
  if (!identifier(context?.sessionID) || !identifier(context.id) || !identifier(context.messageID))
    held('identity-unbound')
  return { sessionID: context.sessionID, id: context.id, messageID: context.messageID }
}

function callKey({ sessionID, id }) {
  return `${sessionID}\0${id}`
}

// Host-owned observation and gate are deliberately explicit dependencies.
// The OpenCode Promise plugin context supplies neither contract.
export function createOpenCodePlugin({ expected, observe, gate }) {
  const pinned = lock(expected)
  return {
    id,
    async setup({ tool, location }) {
      const pending = new Map()
      const registrations = []
      let active = true
      const local = () => location?.directory === pinned.directory && location.workspaceID === undefined &&
        location.workspace === undefined

      async function verify(phase, name, call) {
        if (!local() || typeof observe !== 'function') opaque()
        let proof
        try {
          proof = await observe({ phase, tool: name, ...call })
        } catch {
          opaque()
        }
        if (!proof || proof.server !== pinned.server || proof.clientServer !== pinned.server ||
            proof.workspace !== pinned.workspace || proof.directory !== pinned.directory ||
            proof.clientSnapshot !== pinned.snapshot || proof.producer !== pinned.routes[name].producer ||
            proof.composition?.backend_sha256 !== pinned.composition.backend_sha256) opaque()
        const composition = { ...pinned.composition, operation: name }
        if (!isDeepStrictEqual(proof.composition, composition) ||
            ['assignment', 'change', 'scope', 'snapshot'].some(key => proof[key] !== pinned[key]) ||
            proof.session !== call.sessionID || proof.call !== call.id || proof.message !== call.messageID)
          held('binding-drift')
        return composition
      }

      async function dispatch(name, execute, input, context) {
        const call = identity(context)
        const key = callKey(call)
        const record = pending.get(key)
        if (!active || record?.name !== name || record.message !== call.messageID || record.stage !== 'ready')
          held('binding-drift')
        record.stage = 'consumed'
        const composition = await verify('final', name, call)
        const [request_sha256, normalized] = requestDigest(pinned, name, input)
        checkedTargets(name, pinned.directory, pinned.routes[name], normalized)
        const binding = {
          session: call.sessionID, root: composition.root, target: composition.target,
          call: call.id, request_sha256,
        }
        if (typeof gate !== 'function') held('gate-unavailable')
        let answer
        try {
          answer = await gate(structuredClone({
            version: 1, kind: 'native-event', phase: 'final', composition, binding,
          }))
        } catch {
          held('gate-unavailable')
        }
        const { decision, reason } = answer ?? {}
        if (!(decision === 'abstain' && reason === 'no-objection') &&
            !(decision === 'refuse' && decisionReasons.has(reason))) held('gate-unavailable')
        if (!isDeepStrictEqual(answer, { version: 1, kind: 'gate-result', composition, binding, decision, reason }))
          held('binding-drift')
        if (decision === 'refuse') held(reason)

        // No cached decision survives an awaited gate or an observation gap.
        await verify('final', name, call)
        if (!active || pending.get(key) !== record || !isDeepStrictEqual(identity(context), call))
          held('binding-drift')
        const [current, rechecked] = requestDigest(pinned, name, input)
        if (current !== request_sha256) held('binding-drift')
        checkedTargets(name, pinned.directory, pinned.routes[name], rechecked)
        return execute(input, context)
      }

      async function cleanup() {
        active = false
        pending.clear()
        let failed = false
        while (registrations.length) {
          try {
            await registrations.pop().dispose()
          } catch {
            failed = true
          }
        }
        if (failed) held('route-unqualified')
      }

      try {
        registrations.push(await tool.hook('execute.before', async event => {
          const name = event.tool
          if (!active || !pinned.routes[name] || !native(event.info, name) || event.codemode === true) opaque()
          const call = identity(event)
          const key = callKey(call)
          if (pending.has(key) || pending.size >= maxPending) held('binding-drift')
          const record = { name, message: call.messageID, stage: 'checking' }
          pending.set(key, record)
          try {
            await verify('before', name, call)
            if (!active || pending.get(key) !== record || !isDeepStrictEqual(identity(event), call))
              held('binding-drift')
            record.stage = 'ready'
          } catch (error) {
            pending.delete(key)
            throw error
          }
        }))
        registrations.push(await tool.hook('execute.after', event => {
          const key = callKey(event)
          const record = pending.get(key)
          if (record && record.name === event.tool && record.message === event.messageID) pending.delete(key)
        }))
        registrations.push(await tool.transform(editor => {
          for (const name of Object.keys(pinned.routes)) {
            if (!native(editor.get(name), name)) continue
            editor.update(name, mutable => {
              const execute = mutable.execute
              if (typeof execute !== 'function') return
              mutable.execute = (input, context) => dispatch(name, execute, input, context)
            })
          }
        }))
      } catch {
        await cleanup().catch(() => {})
        held('route-unqualified')
      }
      return cleanup
    },
  }
}

// A directly loaded module has no independently bound observer, policy or gate.
export default {
  id,
  async setup({ tool }) {
    const before = await tool.hook('execute.before', () => held('identity-unbound'))
    return async () => before.dispose()
  },
}
