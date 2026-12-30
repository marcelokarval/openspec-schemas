import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { lstatSync } from 'node:fs'
import { isDeepStrictEqual, types } from 'node:util'

type Capability = 'direct' | 'nested' | 'parallel' | 'delegated'
type Phase = 'checked' | 'final' | 'result'
type Reason = 'identity-unbound' | 'route-unqualified' | 'policy-blocked' | 'binding-drift' | 'gate-unavailable'
type Composition = {
  harness: 'omo'
  version: string
  backend_sha256: string
  binary_sha256: string
  plugin_sha256s: readonly string[]
  adapter_revision: string
  operation: 'edit'
  capability: Capability
  policy_sha256: string
  root: string
  target: string
}
type Binding = { session: string; call: string; root: string; target: string; request_sha256: string }
type Message = { version: 1; composition: Composition; binding: Binding } & (
  | { kind: 'native-event'; phase: Phase }
  | { kind: 'gate-result'; decision: 'abstain'; reason: 'no-objection' }
  | { kind: 'gate-result'; decision: 'refuse'; reason: Reason }
)
type Status = 'observed' | 'argument-drift'

export type ObservationRequest = Readonly<{
  phase: Phase
  tool: 'edit'
  session: string
  call: string
  parent?: string
  directory: string
  placement: 'fused'
  sessionKind: 'interactive' | 'worker'
}>
export type EditBinding = Readonly<{
  session: string
  call: string
  parent?: string
  directory: string
  assignment: string
  change: string
  scope: string
  snapshot: string
  composition: Composition
  paths: readonly string[]
}>
type QueryBinding = Readonly<{ directory: string; executable: string }>
export type SenpiBinding = Readonly<{
  query?: QueryBinding
  observe?: (request: ObservationRequest) => EditBinding | undefined
  record?: (record: Readonly<{ message: Message; status: Status }>) => undefined
}>

// Only the native extension capabilities used here; no SDK or runtime dependency
// is imported by the repository candidate.
type Context = {
  cwd: string
  issuedByModel?: boolean
  sessionManager: { getSessionId(): string }
}
type ToolEvent = { toolName: string; toolCallId: string; parentToolCallId?: string; input: unknown }
type Block = { block: true; reason: string }
type BridgeTool = {
  name: 'bridge'
  label: string
  description: string
  workspaceEffect: 'read'
  parameters: {
    type: 'object'
    properties: { request_json: { type: 'string'; description: string } }
    required: ['request_json']
    additionalProperties: false
  }
  execute: (
    id: string, args: unknown, signal: AbortSignal | undefined, update: unknown, ctx: Context,
  ) => Promise<{ content: [{ type: 'text'; text: string }]; isError: boolean }>
}
type SenpiAPI = {
  cwd: string
  sessionKind: 'interactive' | 'worker'
  placement: 'fused' | 'hand' | 'hosted-hand'
  on(name: 'tool_call', handler: (event: ToolEvent, ctx: Context) => Block | undefined): unknown
  on(name: 'tool_call_ready' | 'tool_result', handler: (event: ToolEvent, ctx: Context) => void): unknown
  on(name: 'session_shutdown', handler: () => void): unknown
  registerTool(tool: BridgeTool): unknown
}

const identifier = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$(?![\s\S])/u
const revision = /^(?:[0-9a-f]{40}|[0-9a-f]{64})$(?![\s\S])/u
const digest = /^[0-9a-f]{64}$(?![\s\S])/u
const nativeId = /^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,255}$(?![\s\S])/u
const maxBytes = 1024 * 1024
const maxCalls = 4096

function matches(pattern: RegExp, value: unknown): value is string {
  return typeof value === 'string' && pattern.test(value)
}

function relativePath(path: unknown): path is string {
  return typeof path === 'string' && path.length <= 4096 && path.split('/').every(
    part => !/[^A-Za-z0-9_.-]/u.test(part) && part !== '' && part !== '.' && part !== '..',
  )
}

function absolutePath(path: unknown): path is string {
  return typeof path === 'string' && path.startsWith('/') && relativePath(path.slice(1))
}

function plain(value: unknown): value is Record<string, unknown> {
  return !!value && typeof value === 'object' &&
    [Object.prototype, null].includes(Object.getPrototypeOf(value))
}

// An exact existing local regular file; aliases and link traversal are not
// part of the covered operand grammar. This is not an atomic filesystem guard.
function regularLocalFile(path: string): boolean {
  let cursor = ''
  const parts = path.slice(1).split('/')
  try {
    return parts.every((part, index) => {
      cursor += `/${part}`
      const entry = lstatSync(cursor)
      return index === parts.length - 1 ? entry.isFile() && entry.nlink === 1 : entry.isDirectory()
    })
  } catch {
    return false
  }
}

function nativeIdentity(
  pi: SenpiAPI, event: ToolEvent, ctx: Context, phase: Phase,
): ObservationRequest | undefined {
  const session = ctx.sessionManager.getSessionId()
  const call = event.toolCallId
  const parent = event.parentToolCallId
  if (pi.placement !== 'fused' || !absolutePath(ctx.cwd) || ctx.cwd !== pi.cwd ||
      !matches(identifier, session) || !matches(nativeId, call) ||
      !['interactive', 'worker'].includes(pi.sessionKind)) return
  if (parent !== undefined) {
    if (!matches(nativeId, parent) || !call.startsWith(`${parent}/`) ||
        !/^[1-9][0-9]*$/u.test(call.slice(parent.length + 1))) return
  } else if (ctx.issuedByModel === false || call.includes('/') || call.startsWith('codemode-')) {
    return
  }
  return { phase, tool: 'edit', session, call, parent, directory: ctx.cwd, placement: 'fused',
    sessionKind: pi.sessionKind }
}

function rejectAsync(value: unknown): void {
  if (types.isPromise(value)) {
    // Consume a native rejection without awaiting it or exposing its reason.
    void Promise.prototype.then.call(value, undefined, () => {})
    throw Error('async-callback')
  }
  if (((value !== null && typeof value === 'object') || typeof value === 'function') &&
      'then' in value) throw Error('async-callback')
}

function trustedEdit(
  observed: EditBinding | undefined, identity: ObservationRequest,
): EditBinding | undefined {
  rejectAsync(observed)
  if (!observed || observed.session !== identity.session || observed.call !== identity.call ||
      observed.parent !== identity.parent || observed.directory !== identity.directory ||
      ![observed.assignment, observed.change, observed.scope, observed.snapshot].every(
        value => matches(identifier, value),
      ) || !Array.isArray(observed.paths) || observed.paths.length > maxCalls ||
      !Array.from(observed.paths).every(relativePath)) return
  const row = observed.composition
  if (!row || row.harness !== 'omo' || row.operation !== 'edit' ||
      ![row.version, row.root, row.target].every(value => matches(identifier, value)) ||
      ![row.backend_sha256, row.binary_sha256, row.policy_sha256].every(value => matches(digest, value)) ||
      !matches(revision, row.adapter_revision) || !Array.isArray(row.plugin_sha256s) ||
      row.plugin_sha256s.length > 128 ||
      !Array.from(row.plugin_sha256s).every(value => matches(digest, value))) return
  const capabilities: Capability[] = identity.sessionKind === 'worker'
    ? identity.parent === undefined ? ['delegated'] : []
    : identity.parent === undefined ? ['direct', 'parallel'] : ['nested']
  if (!capabilities.includes(row.capability)) return
  return {
    session: identity.session, call: identity.call, parent: identity.parent, directory: identity.directory,
    assignment: observed.assignment, change: observed.change, scope: observed.scope, snapshot: observed.snapshot,
    composition: {
      harness: row.harness, version: row.version, backend_sha256: row.backend_sha256,
      binary_sha256: row.binary_sha256, plugin_sha256s: [...row.plugin_sha256s],
      adapter_revision: row.adapter_revision, operation: row.operation, capability: row.capability,
      policy_sha256: row.policy_sha256, root: row.root, target: row.target,
    },
    paths: [...observed.paths].sort(),
  }
}

function canonical(input: unknown): unknown {
  let budget = maxBytes
  function visit(value: unknown, depth: number): unknown {
    if ((budget -= 8) < 0 || depth > 32) throw Error('invalid-input')
    if (typeof value === 'string') {
      if ((budget -= Buffer.byteLength(value)) < 0) throw Error('invalid-input')
      return value
    }
    if (value === null || typeof value === 'boolean' ||
        (typeof value === 'number' && Number.isFinite(value))) return value
    if (Array.isArray(value) && value.length <= budget) {
      return Array.from(value, item => visit(item, depth + 1))
    }
    if (!plain(value)) throw Error('invalid-input')
    return Object.fromEntries(Object.keys(value).sort().map(key => {
      const descriptor = Object.getOwnPropertyDescriptor(value, key)
      if (!descriptor || !Object.hasOwn(descriptor, 'value') ||
          (budget -= Buffer.byteLength(key)) < 0) throw Error('invalid-input')
      return [key, visit(descriptor.value, depth + 1)]
    }))
  }
  return visit(input, 0)
}

function requestDigest(edit: EditBinding, input: unknown): string {
  return createHash('sha256').update('bridge.senpi.request.v1\0').update(JSON.stringify([
    edit.assignment, edit.change, edit.scope, edit.snapshot, 'edit', input,
  ])).digest('hex')
}

function normalize(edit: EditBinding, input: unknown): Binding {
  return {
    session: edit.session, root: edit.composition.root, target: edit.composition.target,
    call: `call-${createHash('sha256').update(edit.call).digest('hex')}`,
    request_sha256: requestDigest(edit, input),
  }
}

function pathDecision(edit: EditBinding, input: unknown): Reason | undefined {
  if (!plain(input) || Object.keys(input).length !== 2 || !relativePath(input.path) ||
      !Array.isArray(input.edits) || !input.edits.length || !input.edits.every(
        item => plain(item) && Object.keys(item).length === 2 &&
          typeof item.oldText === 'string' && typeof item.newText === 'string',
      )) return 'route-unqualified'
  if (!edit.paths.includes(input.path)) return 'policy-blocked'
  if (!regularLocalFile(`${edit.directory}/${input.path}`)) return 'route-unqualified'
}

async function runQuery(query: QueryBinding, request: string, signal?: AbortSignal): Promise<string> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) return reject()
    const child = spawn(query.executable, ['--format', 'json'], {
      cwd: query.directory, shell: false, signal,
      env: { PATH: '/usr/bin:/bin', LANG: 'C.UTF-8' },
      stdio: ['pipe', 'pipe', 'ignore'],
    })
    const chunks: Buffer[] = []
    let size = 0
    const deadline = setTimeout(() => stop(), 5000)
    function stop() {
      child.kill('SIGKILL')
      reject()
    }
    child.once('error', stop)
    child.stdin.once('error', stop)
    child.stdout.on('data', (chunk: Buffer) => {
      size += chunk.length
      if (size > maxBytes) stop()
      else chunks.push(chunk)
    })
    child.once('close', (status, exitSignal) => {
      clearTimeout(deadline)
      if ((status === 0 || status === 1) && !exitSignal && size <= maxBytes)
        resolve(Buffer.concat(chunks).toString('utf8'))
      else reject()
    })
    child.stdin.end(request, 'utf8')
  })
}

function registerQuery(pi: SenpiAPI, query: QueryBinding | undefined, active: () => boolean): void {
  pi.registerTool({
    name: 'bridge',
    label: 'Portable Bridge',
    description: 'Run one read-only v1 Bridge query. No query grants permission to execute.',
    workspaceEffect: 'read',
    parameters: {
      type: 'object',
      properties: { request_json: { type: 'string', description: 'One raw Bridge v1 JSON request envelope.' } },
      required: ['request_json'],
      additionalProperties: false,
    },
    async execute(_id, args, signal, _update, ctx) {
      if (!active() || pi.placement !== 'fused' || !query ||
          ctx.cwd !== pi.cwd || ctx.cwd !== query.directory || !absolutePath(query.directory) ||
          !absolutePath(query.executable) || !regularLocalFile(query.executable)) {
        throw Error('BRIDGE_SENPI_QUERY:identity-unbound')
      }
      if (!plain(args) || Object.keys(args).length !== 1 || typeof args.request_json !== 'string' ||
          Buffer.byteLength(args.request_json) > maxBytes) throw Error('BRIDGE_SENPI_QUERY:invalid-input')
      try {
        const text = await runQuery(query, args.request_json, signal)
        const envelope: unknown = JSON.parse(text)
        if (!active() || signal?.aborted || !plain(envelope) || envelope.version !== 1 ||
            envelope.execution_authorized !== false ||
            !['ok', 'error', 'unavailable'].some(decision => decision === envelope.decision)) throw Error()
        return { content: [{ type: 'text', text }], isError: envelope.decision !== 'ok' }
      } catch {
        throw Error('BRIDGE_SENPI_QUERY:gate-unavailable')
      }
    },
  })
}

type Pending = { edit: EditBinding; checked: Binding; ready: boolean; final?: Binding; status?: Status }
const hold = (reason: Reason): Block => ({ block: true, reason: `BRIDGE_SENPI_HELD:${reason}` })

/** The binding is out-of-band host code, never project files or model parameters. */
export function createSenpiExtension(options: SenpiBinding = {}): (pi: SenpiAPI) => void {
  const { observe, record } = options
  const query = options.query && { ...options.query }
  return pi => {
    let active = true
    const seen = new Set<string>()
    const pending = new Map<string, Pending>()
    const emit = (message: Message, status: Status = 'observed') => {
      if (!record) throw Error('unbound-observer')
      const returned: unknown = record({ message: structuredClone(message), status })
      rejectAsync(returned)
      if (returned !== undefined) throw Error('invalid-callback-return')
    }
    const keyFor = (identity: ObservationRequest) => `${identity.session}\0${identity.call}`

    registerQuery(pi, query, () => active)
    pi.on('session_shutdown', () => {
      active = false
      seen.clear()
      pending.clear()
    })

    pi.on('tool_call', (event, ctx) => {
      if (event.toolName !== 'edit') return
      if (!active || !observe || !record) return hold('identity-unbound')
      try {
        const identity = nativeIdentity(pi, event, ctx, 'checked')
        if (!identity) return hold('route-unqualified')
        const key = keyFor(identity)
        if (seen.has(key) || seen.size >= maxCalls) return hold('binding-drift')
        seen.add(key)
        const edit = trustedEdit(observe(Object.freeze(identity)), identity)
        if (!edit) return hold('identity-unbound')
        let input: unknown
        try {
          input = canonical(event.input)
        } catch {
          return hold('route-unqualified')
        }
        const binding = normalize(edit, input)
        const base = { version: 1 as const, composition: edit.composition, binding }
        emit({ ...base, kind: 'native-event', phase: 'checked' })
        const refusal = pathDecision(edit, input)
        if (refusal) {
          emit({ ...base, kind: 'gate-result', decision: 'refuse', reason: refusal })
          return hold(refusal)
        }
        emit({ ...base, kind: 'gate-result', decision: 'abstain', reason: 'no-objection' })
        if (!active) return hold('identity-unbound')
        pending.set(key, { edit, checked: binding, ready: false })
      } catch {
        return hold('gate-unavailable')
      }
    })

    function observeEvent(phase: 'final' | 'result', event: ToolEvent, ctx: Context): void {
      if (!active || !observe || event.toolName !== 'edit') return
      try {
        const identity = nativeIdentity(pi, event, ctx, phase)
        if (!identity) return
        const key = keyFor(identity)
        const state = pending.get(key)
        if (!state || state.edit.parent !== identity.parent || state.edit.directory !== identity.directory ||
            (phase === 'final' && state.ready)) return
        if (phase === 'result') pending.delete(key)
        else state.ready = true
        const edit = trustedEdit(observe(Object.freeze(identity)), identity)
        if (!edit || !isDeepStrictEqual(edit, state.edit)) {
          pending.delete(key)
          return
        }
        const binding = normalize(edit, canonical(event.input))
        if (phase === 'final') {
          const status = binding.request_sha256 === state.checked.request_sha256 ? 'observed' : 'argument-drift'
          emit({ version: 1, kind: 'native-event', phase, composition: edit.composition, binding }, status)
          state.final = binding
          state.status = status
        } else if (state.final && isDeepStrictEqual(binding, state.final)) {
          emit({ version: 1, kind: 'native-event', phase, composition: edit.composition, binding }, state.status)
        }
      } catch {
        // Observation or its sink is unavailable. No synthetic veto or evidence.
      }
    }
    pi.on('tool_call_ready', (event, ctx) => observeEvent('final', event, ctx))
    pi.on('tool_result', (event, ctx) => observeEvent('result', event, ctx))
  }
}

export default createSenpiExtension()
