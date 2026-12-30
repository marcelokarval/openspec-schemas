# AGY callback qualification

[繁體中文](#agy-回呼資格) · [Common contract](compatibility.md) · [Recovery boundary](recovery.md)

Task 4.6 implements the portable boundary for
[BR-TRANSPORT / AC-AGY-CALLBACK](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#scenario-agy-lacks-a-qualified-pre-effect-callback).
**No live AGY operation is qualified.** AGY 1.6.3 manifest validation only
shows structural recognition (L1); it does not prove loading, callback
invocation, effective operands, result delivery, a veto, or failure behavior.
Read-only Bridge projection has offline L2 contract evidence separately; it
has no observed AGY delivery. A missing callback makes controlled writes
unavailable, not permitted. This says the route is unqualified, not that AGY
has no hook implementation anywhere.

## Normative boundary

Use [`query`](../../adapters/agy/binding.py) for the unchanged
[Bridge v1 read-only envelope](../../bridge/envelope.schema.json), with
the approved projection handler bound by trusted code. A packet remains
structural only and does not grant execution. No AGY hook, registration,
launcher, installation or active configuration is included.

`check_write(row, call, checked=..., gate_result=...)` compares already
normalized [adapter v1](../../adapters/contract.json) records with an
independently bound `Composition` and `CallBinding`. The separate
composition keys the exact AGY version, backend, binary, plugin order,
adapter revision, operation, route, effective policy, root and target.
`local-pretool` is a **portable fixture label** for the tested local
`edit_file` / `write_file` shape, not an AGY route to register or a claim of
versioned callback coverage. Source and provenance must be established
outside this API. A serialized callback or agent-supplied identity cannot
establish the expected tuple. At a wire boundary reject duplicate keys and
non-integer version tokens before normalization.

| Identity | Mapping and current limit |
| --- | --- |
| Session | The historical 1.5.30 harness candidate used the effective `conversationId`; a parent or root-conversation ID was not the acting session. The portable seam requires an independently mapped, opaque session ID. |
| Execution root and target | The historical file candidate required a single `workspacePaths` entry matching `cwd`. That is not proof of the final executor or target. Supply trusted logical root and target identities for the actual route; no fallback to the process directory or to another local or remote target. |
| Tool and call | The 1.5.30 `PreToolUse` fixture identified `toolCall.name` and `toolCall.id`. Verify the actual 1.6.3 callback shape before using either. `composition.operation` and `binding.call` are independent of the Bridge query operation. |
| Request | `binding.request_sha256` must cover the bound assignment, change, scope, snapshot, native operation and effective arguments under the common contract. The embedding computes it at the trusted boundary, not from a copied transcript or a predicted path. No command text, file body, credentials, or raw arguments cross this seam. |
| Result | `correlate_result(...)` matches `checked`, `final` and `result` on that exact tuple and request; absent or mismatched observations do not correlate. No native result callback name, payload, result, or observed ordering is assumed. |

The historical 1.5.30 implementation at `fb6b83b` is a comparison source,
not an audited 1.6.3 hook, runtime dependency or effect guarantee. Porting
its launcher and manifest would import fixed private bindings and assume
old callback semantics. Supplying a broader event broker would introduce
another protocol with no proven producer. A pure comparison against the
frozen common records keeps the existing envelope and exposes the limit
without pretending to deploy anything.

## Operator disposition

An exact synthetic `abstain` leaves a native decision intact; it is not
`allow`, auto-approval, or proof that any native operation ran. A scoped
gate refusal stays a refusal. An unbound identity, absent/unobserved route,
unavailable gate or stale binding refuses the governed path locally; this
does not assert that AGY blocked an effect. Every `WriteCheck` reports
`controlled_write_ready: false`, `execution_authorized: false` and no live
level, even on matching fixtures. Never turn on permissive flags as a
fallback.

Closing the live gap would require separate authorized, version-specific
proof of loading and event source on the actual composition, normalized
checked/final/result correlation and, for a pre-effect veto, independent
positive, negative no-effect and native-refusal controls. Where the gate or
handler cannot return, failure behavior needs its own observation. Coverage
does not extend to shell, remote, delegated, MCP, or any unobserved route.
The [offline contrasts](../../tests/test_agy_adapter.py) test only the
portable seam; they do not activate or exercise AGY.

## AGY 回呼資格

4.6 實作 BR-TRANSPORT / AC-AGY-CALLBACK 的可攜界線。**沒有任何實際 AGY
作業通過資格驗證。** AGY 1.6.3 的資訊清單驗證僅證明結構可辨識（L1），
未證明載入、回呼呼叫、最終參數、結果傳遞、否決或失敗行為。唯讀 Bridge
投影另有離線 L2 合約證據，但沒有觀測到實際 AGY 交付。回呼缺失時不提供
受控寫入就緒；這表示路徑未經驗證，不表示所有 AGY 環境都沒有掛鉤。

`query` 沿用共用 Bridge v1 唯讀封套，由可信程式綁定已核准的投影處理器。
封包只有結構層級，不授予執行權限。本交付不註冊、安裝或啟用任何 AGY
回呼、啟動器或設定。

`check_write` 比對正規化的 v1 轉接器紀錄以及獨立取得的組合和呼叫綁定。
組合包括確切版本、後端、執行檔、外掛順序、轉接器修訂、工具作業、路徑能力、
有效政策、根目錄與目標。`local-pretool` 只是本機 `edit_file` / `write_file`
離線測試的可攜標籤，不是原生註冊名稱。呼叫端必須查證資料來源，不可從回呼
資料、代理文字或工作階段匯出資料反推可信綁定。正規化前拒絕重複鍵及非整數的
版本值。

| 身分 | 映射和目前限制 |
| --- | --- |
| 工作階段 | 歷史 1.5.30 候選以有效的 `conversationId` 識別執行者；不能用父層或根對話代替。介面要求獨立映射的不透明識別碼。 |
| 根目錄與目標 | 歷史版本要求唯一的 `workspacePaths` 項目與 `cwd` 相同；這不證明最終執行器或目標。須使用對應實際路徑的可信邏輯識別碼，不繼承其他目標。 |
| 工具與呼叫 | 歷史 `PreToolUse` 測試使用 `toolCall.name`、`toolCall.id`。須獨立確認 1.6.3 的實際格式；原生作業名稱不是 Bridge 查詢名稱。 |
| 請求 | 呼叫端在可信界線依共用合約計算 `request_sha256`，涵蓋指派、變更、範圍、快照、原生作業與有效參數；不傳送指令文字、檔案內容、憑證或原始參數。 |
| 結果 | `correlate_result` 僅核對同一組合與同一請求的 `checked`、`final`、`result` 紀錄。缺少或不符就不建立關聯，不推定原生結果回呼名稱、格式、內容或順序。 |

歷史候選 `fb6b83b` 只供比對，不匯入其私人綁定、依賴或舊版回呼假設。
維持共用紀錄的純比對，不建立沒有原生來源可證明的新協定。`abstain` 不變更
原生決定，不等同放行或自動核准；閘門對越界作業的拒絕保持不變。身分未綁定、
路徑未觀測、閘門不可用或綁定過期時，在本機拒絕受控路徑，不聲稱 AGY
真的在效果發生前阻擋。所有 `WriteCheck` 結果均不提供受控寫入就緒、執行
授權或實際等級。不得改開寬鬆旗標。

日後須以另行授權的實測確認當前組合確實載入回呼、事件來源、階段與結果關聯，
並獨立完成正向、否決無效果、原生拒絕三種對照。閘門或處理器未能回應時，也
須實測失敗行為。不把資格延伸到 shell、遠端、委派、MCP 或未觀測路徑。
本任務的離線測試沒有啟用或呼叫 AGY。
