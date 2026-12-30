# DSH direct local write binding

[繁體中文](#dsh-本機直接寫入綁定) · [Shared adapter contract](compatibility.md)

Task 4.7 covers [BR-TRANSPORT / AC-DSH-ROOT](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#scenario-dsh-changes-execution-root).
This is a **local, offline contract candidate**, not a loaded Cordis plugin.
There is no live qualified row, write authority, or host-wide rating.

## Native boundary reviewed

The source reference is DSH **0.2.2-rc.4**, Cordis **4.1.0**, at DSH
revision `ef5fc47fa4cccc9e25cb69bf8547207d1e0b14d4`. The portable binding
models one direct `write` by the native executor with the native `tool-fs`
definition and POSIX `fs-local` provider. `direct-local-fs` is a Bridge
capability ID, not a field or a value emitted by DSH.

| Input | Where a trusted embedding must obtain it |
| --- | --- |
| Session and call | `exec.agent.session.id`, `exec.callId`, and the runtime `exec.token` from the same execution. The session and call must have opaque envelope-compatible IDs; a token is represented by a unique in-process object scoped to the call. |
| Effective local root | The actual directory returned by the call's `workingDirectory.ensure(agent, signal)`. DSH can recover to another directory. `workingDirectory.get()`, the session header's original `cwd`, launch CWD, and model inputs do not establish the effective root. |
| Backend execution target | Independently identified effective local provider instance and host composition. The embedding maps this to `Composition.target`, separately from `Composition.root`. The reviewed directory service not having a remote-host field is **not** proof that the execution target is local. |
| Effective operation and request | Establish the selected native executor, non-nested route, actual native `write` definition and provider, not just tool name. In `tool-fs/src/write.ts`, `fs.resolve` consumes the post-`ensure` directory; `fs/write-intent(target, exec)` receives its resolved `targetKey` and `displayPath` before `fs.writeText`. Supply those two paths and a digest of the effective, decoded arguments from this call; do not pass the arguments themselves. Local aliases with unequal paths are not admitted. |
| Result | `tools/result(exec, result)` carries the terminal native result with the execution token. The embedding extracts only matching identity and freshly resolved composition; it does not forward the result body, tell Bridge to override the result, or infer the actual effect from result delivery. |

The early `tools.guard` and `tools/execute` stages do not establish the
directory returned by the later `ensure` or the filesystem provider's
resolved operand. An updated header alone is not a substitute. The
historical `engineering-stack/adapters/dsh` reference informed the mapping;
this candidate deliberately does not import its policy, gate transport,
paths, or hooks.

## Portable API and decision

- Create `Assignment` from the trusted current assignment, change, scope,
  snapshot, session, exact canonical local root and exact canonical write
  path set, plus the complete assigned `Composition`. Resolve the actual
  row independently for `WriteIntent`. The same directory text on another
  backend is not the same target. Do not supply `local_fs=True` unless the
  effective native provider, executor and route were verified in the
  reviewed DSH/Cordis composition. No event means `intent=None`, never a
  guessed event or an implicit local default.
- `check_write(assignment, intent, gate=...)` returns `WriteDecision`.
  The path must be a strict descendant of the bound root and present in
  the exact write set. The optional trusted gate callback sees only the
  `Composition` and `CallBinding`. `True` means `defer`/`abstain`:
  leave native permission, refusal and the filesystem's original intent
  unchanged. `False` means policy refusal. Missing, failed or malformed
  gate results hold the governed route. This module cannot enforce the
  hold in a native process.
- `checked_event` and `gate_result` are fresh v1 envelope dictionaries when
  the call is bound. An unobserved/unsupported route, missing identity or
  stale session, root, backend target or composition holds locally, without
  fabricating a receipt. `request_sha256` covers the assignment, change,
  scope, snapshot, native operation, both opaque location IDs, the
  effective root and operand, and the digest of the effective arguments.
  It uses compact ASCII JSON for this ordered list prefixed by
  `bridge.dsh.write.v1` and a NUL. No raw path, argument, result body, native
  token, gate exception or grant is emitted.
- `decision.result_event(NativeResult(...))` emits only a terminal
  correlation for the same token, session, call and current composition.
  This maps the notification to the earlier checked request; it does not
  establish the final provider operand, classify a native success as an
  actual effect, or replay a decision. Do not reuse decision objects across
  calls. Discard them on terminal notification or cancellation.

## Capability ceiling

Only **L1 offline contract behavior** is established. No `final` event,
live L3 observation, pre-effect veto (L4), or end-to-end proof (L5) is
claimed. An embedding would need to honor the hold before the effect,
prove actual effective identity and ordering around asynchronous native
listeners and provider I/O, and preserve the original native refusal
and write intent. A guard return value, an intent listener declaration or
a terminal result alone cannot establish this. Requalify on any tuple
change through [4.1](compatibility.md), with independent observations;
do not transfer local evidence to another backend.

Remote/unknown providers, other versions and operations, nested and parallel
dispatch, delegated calls, shell, patches and eventless routes are unqualified
here. The fixture tests do not run DSH, call an authority service, enable a
profile, load a plugin, or verify native effects. Read-only Bridge queries
continue to use the common envelope unchanged.

## DSH 本機直接寫入綁定

[規格 BR-TRANSPORT / AC-DSH-ROOT](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#scenario-dsh-changes-execution-root)
的 4.7 交付只是**本機離線合約候選**，不是已載入的 Cordis 外掛；沒有任何實際
組合通過資格驗證、不提供寫入權限，也不對整個主機評級。

來源為 DSH **0.2.2-rc.4**、Cordis **4.1.0**，DSH 修訂
`ef5fc47fa4cccc9e25cb69bf8547207d1e0b14d4`。僅建模原生執行器、原生
`tool-fs` 定義與 POSIX `fs-local` 的單次直接 `write`；`direct-local-fs`
是 Bridge 能力識別碼，不是 DSH 發出的欄位或值。可信的整合端須分開確認：

- 工作階段及呼叫來自同次執行的 `exec.agent.session.id`、`exec.callId`、
  `exec.token`。封套僅用不透明識別碼；程序內用唯一物件表示該次執行的 token。
- 有效本機根目錄來自該呼叫的 `workingDirectory.ensure(agent, signal)` 回傳。
  DSH 可能復原至不同目錄。`get()`、工作階段標頭的原始 `cwd`、啟動目錄和
  模型輸入都不能證明有效根目錄。
- 後端執行目標另從實際本機供應器及主機組合取得，映射至 `Composition.target`，
  與 `Composition.root` 分開。即使目錄字串相同，後端也可能不同；目錄服務
  沒有遠端欄位不代表目標必為本機。
- 確認實際選用的執行器、非巢狀路徑、`write` 定義及供應器，不只比對工具名稱。
  `fs.resolve` 使用 `ensure` 回傳的根目錄，`fs/write-intent(target, exec)`
  在 `fs.writeText` 前提供實際 `targetKey` 及 `displayPath`，兩者不符即不准入。
  只提供同次呼叫解碼後有效參數的摘要，不提供參數本體。早期的 `tools.guard`
  和 `tools/execute` 不能證明稍後解析的根目錄及檔案目標。
- `tools/result` 以執行 token 關聯終止通知。整合端只提取身分和重新確認的組合，
  不轉送結果內容、不取代原生結果，也不以收到通知推定實際效果。

`Assignment` 綁定可信任務、變更、範圍、快照、工作階段、確切根目錄和寫入路徑
集合，以及已分派的完整組合；`WriteIntent` 另提供獨立核對的實際組合。
只有已確認上述原生供應器、執行器與路徑時才能標明 `local_fs=True`。沒有觀測
就提供 `intent=None`，不得猜測或預設為本機。

`check_write` 要求目標為根目錄內的子路徑，且精確列在寫入集合。閘門只收到
`Composition` 與 `CallBinding`：對 `True` 回報 `defer`／`abstain`，
保留原生權限、拒絕及原來的檔案寫入 intent，不提供新授權。`False` 為政策
拒絕；閘門缺少、故障或回覆無效時停止受控路徑。沒有觀測、版本或路徑不支援、
身分缺漏、工作階段／根目錄／目標／組合偏移時，同樣停止，且不假造收據。

已綁定呼叫才有 v1 `checked_event` 和 `gate_result`。`request_sha256`
按上方算法涵蓋任務、變更、範圍、快照、原生作業、兩個位置識別碼、有效根目錄、
檔案目標和有效參數摘要。封套不包含原始路徑、參數、結果本體、原生 token、
閘門例外或操作授權。`decision.result_event` 只在 token、工作階段、呼叫及
實際組合都相同時關聯終止通知；不證明供應器最終使用的目標或實際效果，也不
重用決定。通知終止或取消後即捨棄決定。

僅建立 **L1 離線合約行為**，不產生 `final` 事件，不宣稱 L3 實際觀測、
L4 事前否決或 L5 端到端證明。整合端須另證明在效果前確實停止，觀察非同步
原生監聽和供應器 I/O 前後的實際身分和順序，並保留原生拒絕及寫入 intent；
本模組不能替原生程序強制執行。組合改變須按 [4.1](compatibility.md) 重新獨立
驗證，不可將本機證據轉移到其他後端。遠端或未知供應器、其他版本及作業、巢狀、
平行或委派、Shell、修補和未發出事件的路徑均未驗證。離線測試不執行 DSH、
不連接授權服務、不啟用設定或外掛，也不驗證實際效果；Bridge 唯讀查詢仍使用
原共用封套。
