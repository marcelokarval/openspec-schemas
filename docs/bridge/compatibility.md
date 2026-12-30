# Adapter operation qualification

[繁體中文](#轉接器作業資格)

Task 4.1 implements [BR-MATRIX](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#requirement-qualify-each-operation-on-a-specific-host-composition).
The [v1 adapter contract](../../adapters/contract.json) and
[`bridge.qualification`](../../bridge/qualification.py) establish a common
transport shape and a pure evidence check. **No live composition is qualified
by this delivery.** A row is not a host rating, deployment, or permission.

| Level | What the evidence establishes |
| --- | --- |
| L0 | Instructions exist for the declared operation. |
| L1 | The contract or input passes structural validation. Parsing is not invocation. |
| L2 | Role projection is demonstrated; live L2 separately requires independently confirmed delivery to the bound recipient. Delivery is not a tool event. |
| L3 | A live event identifies the checked request and the final operand and correlates the result to the same native call. Observation alone cannot stop anything. |
| L4 | For that live row, observed controls prove a positive operation, a Bridge refusal before effects, and preservation of a native refusal. |
| L5 | L4 plus a separate, authorized end-to-end success with independently verified handoff and readback for the declared scope. |

`qualify(current, contract_level=None, observed=None)` checks one freshly resolved
`Composition`. `contract_level` is an independently established local L0–L2
ceiling, or `None` without local evidence, not a claim imported from the adapter.
`live_level` is separate: `None` means unqualified, even after successful offline fixtures. An observation
marked `fixture` never raises it. `reason` is a bounded code; the report contains
no binding identities, command bodies, paths, raw events or effect details, and
`execution_authorized` is always `false`.

## Transport and observation

- Send Bridge queries and results unchanged using the
  [read-only envelope](../../bridge/envelope.schema.json). Its `operation` is
  a Bridge query; a native event's `composition.operation` identifies the
  native operation under test. Neither an `ok` query nor a role packet gives
  permission to invoke that operation.
- Native adapters map actual session, execution root, target and call to opaque
  identifiers from trusted mappings. Bind the normalized request to the exact
  assignment, change, scope, snapshot, operation and effective arguments via
  `request_sha256`; resolve those arguments at the native boundary, including
  decoded paths and all endpoints. Never carry raw arguments, paths, addresses
  or credentials in the normalized messages or report. Reject duplicate keys
  and require the integer version token `1` before normalization.
- `native-event` carries the row, binding and phase (`delivery`, `checked`,
  `final` or `result`). Verify source, phase order and exact correlation outside
  the JSON schema; a matching ID from an agent or session export is not proof.
  Where the host exposes only observation, retain the final argument identity
  and do not claim control. A changed session, root, target or call is not that
  correlated event. A projection alone must not stand in for one.
- A `gate-result` binds the same row and exact request; `abstain` passes the
  decision back to the native host **without** authorizing execution. `refuse`
  stops a covered operation before effects. A required gate that cannot run, an
  unresolved identity, unobserved route, stale tuple, or guarantee below the
  policy minimum is a hold for that governed route, not a permissive fallback.
  Without a trusted binding, refuse locally rather than manufacture a result.
  A reply cannot authorize another call or satisfy a parallel sibling's dependency.

An independent observer constructs `Observation` and the bound `Delivery` or
`Trial` records after acquiring native evidence and independent expectations.
Do not construct them from adapter field claims, from the mere presence of a
`native-event`/`gate-result` message, or from implementation receipts in
[`bridge.evidence`](../../bridge/evidence.py). The pure checker does not access
a host, inspect the observer's credentials, validate acquisition, or store
receipts. The embedding owner checks the observation's native identity,
ordering, outstanding scope and freshness before use. Neither a revision
string nor equal hashes establish that provenance.

For L4, use three distinct calls under the same effective composition and
resolved root/target. Authorized *probes* do not imply that each tested
operation is permitted. The positive control verifies its expected effect
after Bridge abstention and native acceptance. The negative control checks a
policy-blocked operand and independently observes an actual pre-effect veto,
no executor entry, and zero effects. A separate native-refusal control verifies
Bridge abstention, native refusal, no executor entry and zero effects.
`effect_verified` means actual protected effects were compared to an independent
oracle, not that a result field asserted a count. For an observed refusal,
`final` is the last effective operand or request at the refusal boundary;
`result` is the matching terminal refusal. If the observer cannot distinguish
abstention from a veto, absence of effects does not raise the ceiling above L3.
For L5, the end-to-end trial must be distinct from those controls; its observer
checks the full authorized journey, not just tool completion.

Before promoting to L4 or L5, check all correlated trials on the current
composition, regardless of their assigned role or whether the end-to-end
trial has readback. Reconcile records by session and call. A request digest
that changes within a trial or disagrees across records for the same call
is `argument-drift` and caps the row at L3. So does observed executor entry
or a positive effect count despite a Bridge or native refusal. Compatible
records for the same call can establish that violation together; incompatible
accounts cannot be combined to invent one.

A disagreement about the Bridge or native decision, pre-effect veto, executor
entry or effect count disqualifies that call as a control. If it affects an L4
control, the ceiling is L3. If only the additional L5 control is disputed,
absent or inconclusive, otherwise proven L4 remains, unless there is argument
drift or a refusal violation. A matching event may also be a control. Use
`None` for unknown outcomes (including `pre_effect_veto`), not an invented
`False` or zero. Explicit boolean and integer facts are not interchangeable.
Proof flags such as `effect_verified` are not competing accounts of the outcome.
Uncorrelated trials and records from other compositions do not contribute
facts to this comparison.

## Drift and current limits

Resolve the actual harness and version, loaded binary, ordered plugin
fingerprints, backend instance, immutable adapter revision, native operation
and capability, effective root/target and resolved policy for each row.
Unknown plugin order is not an empty list. Read the composition before and
after the observed window as well as at reassessment. Changed inputs invalidate
only matching affected rows; other rows are checked against their own fresh
composition and existing observations. Fresh proof of a positive operation and
a negative no-effect control is required before restoring L4, together with
the separate native refusal control.

Use `policy_digest(effective, required_inputs=..., resolved_inputs=...)` with
the complete resolved, operation-specific decision slice (from
`EffectiveConfig.values` and the trusted policy owner), independent expected
names, and the actual digest of each applicable split input. Unknown effective
policy or a missing, extra or unresolved split input does not yield a usable
digest. An empty input set means observed absence, never unknown. The digest
is SHA-256 of the ASCII bytes `bridge.adapter.policy.v1` followed by a NUL and
compact JSON `[effective, resolved_inputs]` with sorted keys, ASCII escaping,
and no final newline. Order inside arrays is retained. Select applicable policy
inputs independently; a renderer or project file cannot choose which admission
constraints to omit. Do not substitute `configuration/defaults.yaml`, an old
installed stack, or a hash of one input for the effective policy.

| Later binding | Current evidence / hold |
| --- | --- |
| OmO via Senpi (4.2) | No live row. The specialist binding hold remains; direct, nested, parallel and delegated routes need distinct proof. |
| OpenCode / OpenChamber (4.3) | No live row. Resolve the actual server and final executor on the specific backend. An OpenChamber connection cannot borrow the proof of another server. |
| Codex (4.4) | No live row. Observe version-specific pre-use events and verify native refusal; an eventless shell continuation has no veto proof. |
| Hermes, AGY, DSH (4.5–4.7) | No live rows. Independently verify session, callback and root/target respectively; retain projection-only ceilings where control cannot be observed. |

The [offline suite](../../tests/test_conformance.py) exercises synthetic
delivery, event and veto contrasts and row invalidation, not live activation.
See the [recovery boundary](recovery.md) for historical references, not
fallbacks. Task 5.2 owns clean/upgrade, adoption and recovery rehearsal and
separately authorized end-to-end readback.

## 轉接器作業資格

4.1 提供共用 v1 傳輸結構及純證據檢查，**沒有任何實際組合通過資格驗證**。
每列分別評估一個作業及能力，不對整個主機評級，也不提供執行權限。

| 等級 | 所需證據 |
| --- | --- |
| L0 | 已有作業說明。 |
| L1 | 通過結構檢查；解析不是實際呼叫。 |
| L2 | 已證明角色投影；實際環境的 L2 另須獨立觀測到交付給綁定對象。交付不是工具事件。 |
| L3 | 已觀測受檢輸入、最終輸入及同一呼叫的結果。觀測本身不能阻擋。 |
| L4 | 同一實際組合的正向作業、Bridge 在產生效果前否決、以及保留原生拒絕均有觀測證據。 |
| L5 | 另有獨立、經授權的端到端成功驗證及回讀。 |

`qualify` 分開回報本機合約等級及實際等級；後者為 `None` 即未驗證，
沒有本機證據時前者也是 `None`。離線測試成功也不會提高實際等級。
`execution_authorized` 固定為 `false`。
報告不包含私人路徑、命令內容或原始參數。Bridge 查詢沿用唯讀封套；
原生事件與閘門結果使用可信來源的工作階段、根目錄、目標、呼叫識別碼與請求摘要，
不得直接採信代理文字、自填欄位或匯出紀錄。`abstain` 保持原生決定，
`refuse` 必須在產生效果前阻擋。必要身份、回呼或閘門不可用時，停止受控路徑，
不可假造綁定、放行或繼承其他呼叫的證據。

L4 須分別檢查原生允許且產生預期效果、Bridge 否決且未進入執行器並無效果，
以及 Bridge 不介入而原生拒絕且無效果。沒有獨立證據區分不介入與否決時，
不得宣稱 L4。L5 另須以不同呼叫完成端到端驗證。

升至 L4 或 L5 前，須檢查同一組合中所有已關聯的觀測，不論其用途或端到端
回讀是否完成，並依工作階段及呼叫核對紀錄。同一呼叫的請求摘要若在受檢與
最終輸入之間改變，或在紀錄之間不一致，即為參數偏移，最高為 L3。觀測到
Bridge 或原生拒絕後仍進入執行器或產生效果時，也以 L3 為上限。同一呼叫的
相容紀錄可共同證明此違反；不得拼接互斥的說法來推定違反。

Bridge 或原生決定、事前否決、是否進入執行器或效果次數若有明確矛盾，
該呼叫不得作為對照。若影響 L4 所需對照，最高為 L3；若只有額外的 L5
對照有爭議、缺失或無定論，且無參數偏移或違反拒絕，已證明的 L4 仍成立。
一致的事件觀測可同時用作對照。未知結果（包含 `pre_effect_veto`）應用
`None`，不得以 `False` 或零代替；布林值及整數不可互代。`effect_verified`
等證據標記不代表互斥的結果。未關聯或屬於其他組合的紀錄不參與比對。

實際二進位檔、外掛順序、後端、轉接器修訂、作業、能力、根目錄、目標及
完整有效政策均屬組合。政策摘要包含該作業實際命中的全部分離輸入，未知不能
當作空集合。資料改變只讓受影響的列失效；不替換歷史安裝堆疊或以預設值補足。
4.2–4.7 各自證明原生通道及限制，5.2 另行負責採用與復原演練。
