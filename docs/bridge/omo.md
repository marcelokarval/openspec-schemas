# OmO via Senpi: offline adapter candidate

[繁體中文](#omo-經由-senpi離線轉接器候選) · [Operation qualification](compatibility.md)

Task 4.2 implements the offline contract for
[BR-SENPI](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#requirement-integrate-omo-through-senpi-without-conflating-observation-and-control).
The [profile](../../adapters/omo/profile.json) describes this source candidate.
It is not OmO configuration, an installation recipe, a binding, or a
qualification receipt. No live composition is qualified.

The [4.2 successor decision](../../openspec/changes/portable-bridge/plan.md#task-42-bind-omo-through-senpi)
supersedes the historical specialist hold in 4.1 and 4.3. The active
`global:omo` source hash is
`8b42f46553937786bb65c1a1e8533f9aa41727c380be3ade740e7af39632a9b2`.
That pin admits the offline specialist work; it does not establish runtime
loading, edit coverage, qualification, or cutover.

## Native boundaries

The source review used the OmO 5.1.201 distribution's `docs/extensions.md`
**Tool Events**, **Custom Tools**, and **Dynamic Tool Loading** sections, with
Senpi API 2026.12.27-15 and the
[upstream Senpi extension reference](https://github.com/code-yeongyu/senpi/blob/main/packages/coding-agent/docs/extensions.md)
as a cross-reference. An observed or documented API is not proof of the
plugin order, executor, or policy of another running session.

- `tool_call` can veto. Only the independently bound local native `edit`
  operation is covered. A matching path is abstention, leaving native
  permission and dispatch intact; missing or invalid trust holds the edit.
- Later `tool_call` handlers can mutate input. `tool_call_ready` sees the
  final arguments, after those handlers and before execution, but cannot
  veto or change them; it does not run for a blocked call. A changed digest
  is `argument-drift`, not a denial. The affected composition cannot claim L4.
- `tool_result` can rewrite native results, but this binding does not. It
  records only a result matching the session, call, parent, composition,
  assignment, and final request digest. No corresponding ready evidence
  means no correlated terminal evidence; the adapter does not synthesize
  final or result events for vetoed or natively refused calls.

| Route | Offline treatment |
| --- | --- |
| Direct model-issued `edit` | Exact path check and phase correlation for the trusted direct row. Tool names or ID shapes alone do not authenticate a model call or identify the producer. |
| Nested native `edit` | Own row and native `parentToolCallId` plus `<parent>/<n>` identity; a `reportToolResult`-only notice cannot complete a checked call. If ready cannot identify the same nested call, no final evidence is claimed. |
| Parallel sibling `edit` | Independent row and request per call; out-of-order results correlate by identity. No sibling receives or inherits another call's decision, result, or dependency proof. |
| Delegated worker `edit` | Separate worker session, assignment, and row. Parent approval and a matching call ID in another session do not transfer. Mixed worker/nested or worker/parallel compositions are not covered by these fixtures. |
| `apply_patch`, `write`, shell, `eval` writes, dispatch, MCP/custom tools and other effect channels | Unqualified. In particular, this session's `apply_patch` is not native `edit`; an `edit` hook does not see or mediate those patch effects. A route requiring protected writes must remain held unless independently qualified. Returning nothing for an unsupported hook event is not admission or a host-wide barrier. |
| Split placements or root-level ephemeral `pi.executeTool` | No inherited direct evidence. `codemode-*` root IDs and known non-model root calls cannot enter the guarded `edit` route, and a worker label is not a trusted assignment. |

## Trusted embedding

[`createSenpiExtension(options)`](../../adapters/senpi/index.ts) returns a
standard Senpi extension factory. Only trusted host code supplies options;
the default export has no trust binding. It still registers `bridge` and
the hooks, but the query is unavailable and covered `edit` calls are held.
No executable or policy is selected from the model, project, profile, `PATH`,
or an agent session export.

- `query: { directory, executable }` binds the canonical local session cwd
  and absolute trusted `bin/bridge` from an owner-verified distribution.
  Trust includes the imported CLI code, not just the launcher file. The
  `bridge` tool accepts one `request_json` string, passes its raw UTF-8 JSON
  to the CLI on stdin with `--format json`, and returns the CLI envelope
  unchanged. Keeping the string intact lets the CLI reject duplicate keys
  and non-integer version tokens. No shell or model-selected flags are used.
  Time, input, and output are bounded; transport failures carry only a
  bounded error code. The query never authorizes execution.
- `observe({ phase, tool, session, call, parent, directory, placement,
  sessionKind })` synchronously resolves the **actual** native route and
  returns an independently trusted `EditBinding` or `undefined` for each
  phase. A binding names the same native IDs and directory, the assignment,
  change, scope, snapshot, complete v1 composition and exact assigned relative
  paths. It must distinguish the native executor and parallel grouping, and verify the
  actual backend, binary, ordered plugins, adapter revision and resolved policy.
  Echoing the request, treating unknown plugin order as `[]`, or identifying
  the producer solely by the tool name is not observation. Only fused local
  placements are supported here. No live resolver or installer ships here.
- `record({ message, status })` synchronously consumes in-process v1
  [`native-event` or `gate-result`](../../adapters/contract.json) objects.
  Return `undefined` only after recording; do not enqueue deferred recording
  or return an asynchronous acknowledgment. Status is `observed` or
  `argument-drift`. Neither callback may return a promise or thenable, even
  if it would resolve successfully. Native promise rejections are contained
  without logging the reason. An unavailable callback at the pre-call
  boundary holds the edit. At the observation boundary it leaves an evidence
  gap, not a veto; an unrecorded final observation cannot establish a
  correlated terminal result. These adapter observations are not independent
  effect counts or native permission receipts. Preserve their order.
  A byte transport, if added by an owner, must reject duplicate keys and
  non-integer version tokens before normalization.

The local gate accepts one exact, relative, ASCII file path from the assigned
set and the native `{path, edits: [{oldText, newText}]}` shape. The target
must already be a single-link regular file with real directory ancestors.
No `@`, `~`, absolute path, parent segment, symlink, special file, filesystem
virtualization, or path remapping is inferred. This is not an atomic
filesystem guard: later native changes, mounts, aliases introduced after
checking, and concurrent replacement still require independent controls.

The request digest is SHA-256 over UTF-8 `bridge.senpi.request.v1`, NUL, and
compact JSON `[assignment, change, scope, snapshot, "edit", arguments]`
with canonical object keys and array order retained. Native call IDs are
normalized as `call-` plus the SHA-256 of the ID (nested IDs can contain `/`).
Events carry only opaque IDs and digests, not edit bodies, paths, result
content or details. The in-process trusted resolver receives native IDs and
the cwd, not argument bodies. A digest does not hide predictable inputs from
someone who can guess them; native logs remain outside this adapter.

The first matching ready event is the only eligible final observation.
Missing, unbound, or changed composition and post-terminal replay cannot
complete an earlier call. The extension retains bounded replay state for its
instance (4,096 consumed call IDs; then hold) and retires it on shutdown.
An instance reload or another process is not a durable replay ledger or a
source of inherited qualification.

Using native hooks retains permission handling and avoids a second edit
executor. Wrapping or replacing `edit` could enforce at a different
boundary only if that production executor were independently identified;
this candidate does not make that claim. An observer-only binding would be
smaller, but could not refuse a scoped edit before effects. The chosen
split reports what each native hook can actually do.

## Offline proof and next gates

[`test_senpi_adapter.py`](../../tests/test_senpi_adapter.py) runs the adapter
with a fixture for the native event lifecycle under the repository sandbox.
It uses the real checkout CLI for the read-only transport test.

| Scenario | `policy_test` contrasts |
| --- | --- |
| `AC-SENPI-VETO` | `test_ac_senpi_veto_out_of_scope_before_effect`; `test_ac_senpi_veto_parallel_sibling_cannot_use_denial_as_success` |
| `AC-SENPI-OBSERVE` | `test_ac_senpi_observe_final_argument_drift_without_veto` |

Direct, nested, delegated, replay, unknown-route, target-alias, and async
callback failure fixtures are separate controls. Offline proof does not show
live activation or effect counts. Any later promotion needs the matching
[composition-specific controls](compatibility.md#drift-and-current-limits)
and independent native observations, including an actual no-executor,
zero-effect negative control and preservation of native refusal.

## OmO 經由 Senpi：離線轉接器候選

4.2 實作 BR-SENPI 的離線合約，**沒有任何實際組合通過資格驗證**。
上方描述檔不是 OmO 設定、安裝程序、權限授予或驗證收據。
4.2 的後續決策取代 4.1 與 4.3 留下的專家文件暫停，僅允許離線工作。

- 唯讀 `bridge` 工具只使用可信宿主綁定的絕對 CLI 路徑和工作目錄。
  以原始 JSON 請求保留 CLI 對重複鍵及版本的檢查；成功不授予執行權。
- `tool_call` 只檢查已獨立綁定的本機原生 `edit`。路徑須精確列入
  分配清單，且為既有的單連結一般檔案。無信任或超出範圍即拒絕；
  合規只表示不介入，原生權限照常生效。
- `tool_call_ready` 只能觀測引數摘要。在此發現變更不得聲稱已否決，
  該組合不能宣稱 L4。`tool_result` 不改寫結果，只記錄同一工作階段、
  呼叫、父呼叫、組合及最終摘要的結果；不補造缺失事件。
- `observe` 必須同步回傳可信的 `EditBinding` 或 `undefined`；
  `record` 必須同步完成記錄後回傳 `undefined`。兩者都不得回傳
  Promise 或 thenable。原生 Promise 的拒絕不公開原因。事前回呼
  不可用則阻擋編輯；觀測回呼不可用只留下證據缺口，不構成否決。
  未記錄的最終觀測不能用來關聯終止結果。
- 直接、巢狀、平行及委派各用獨立綁定。平行或委派呼叫不能借用其他
  呼叫的結果。`apply_patch` 不是原生 `edit`；`write`、shell、`eval`
  寫入、其他未知路徑及拆分執行位置不在此保障範圍。

測試涵蓋事前否決、零模擬效果、平行呼叫隔離和最終引數偏移。
離線成功不代表啟用、實際效果或作業授權；升級須重新驗證同一實際組合，
並獨立證明原生拒絕及零效果等對照。
