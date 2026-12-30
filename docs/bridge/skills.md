# Portable skill selection

[繁體中文](#可攜式技能選擇) · [External catalog / 外部技能目錄](catalog.md)

Task 2.3 qualifies the minimum declared skill set for
[BR-SELECTION](../../openspec/changes/portable-bridge/specs/bridge-capabilities/spec.md#requirement-select-the-minimum-sufficient-set-by-phase-and-role).
It is a local, fixture-tested handoff check, not a native loading mechanism,
an execution grant or qualification of the live catalog or a host.

## Declare a phase and each requested role

Use one of `discovery`, `brainstorm`, `architecture`, `specification`, `planning`,
`planning-review`, `implementation`, `review`, `qa` or `verification`. Phase
and role are independent: a review stage does not implicitly request every
role or make every specialist applicable.

Pass the requested roles explicitly, independently of the declarations, to
[`qualify_selection`](../../bridge/selection.py). Give each requested
`executor`, `reviewer` or `qa` a `RoleSkills` with a nonblank outcome and:

- `required`: exact canonical IDs used to satisfy the outcome. Every required
  skill and its dependencies must qualify.
- `optional`: exact canonical IDs for dispensable aids. An optional aid
  cannot substitute for a required skill. It need not appear in essential
  context, even when it qualifies.
- `none_reason`: an explicit explanation when neither list applies, if
  effective policy allows `none`. An empty list without a rationale is not an
  exemption. `none` waives specialist requirements, not the routed role,
  its outcome or the evidence of that outcome.

Each required or optional ID must match the catalog's `skillId` grammar:
`origin:relative-id`, at most 512 characters, with no surrounding whitespace
or trailing newline. Malformed IDs hold the task before lookup, even if
policy would skip that optional aid. A well-formed optional ID that is missing,
disabled or otherwise unresolvable remains nonblocking.

For example, require `global:payment-integration` only for the reviewer who
assesses the integration. QA can declare `none` because the fixture
supplies two already-normalized values; QA must still compare them and
provide the result. There is no payment specialist lookup for QA.

## Qualify before handing off

Use the same effective 1.2 `EffectiveConfig` for the selection, the 2.1
[`Catalog`](catalog.md) and the 1.4 `ProfileRouting` from `resolve_profiles`.
Routing binds the task ID and must qualify each requested role, including
independent review where applicable. Bind a `HostContext` to each requested
role's current destination. Supply its available, in-scope tools, qualified
host capability tags and remaining input-token budget after essential
non-skill context. Configuration preferences are not host observations.

For active, phase- and role-applicable metadata, selection checks every
required tool and host tag, then accounts for the estimated input-token
cost of the complete dependency closure. Included dependency references
are unique and dependency-first. Required roots are evaluated before
declared optional and emergent aids; shared dependencies count once per
role. A required closure that does not fit holds the task rather than
truncating it. An optional aid exceeding the remaining budget is dispensable
and remains visible as `unavailable`. These are catalog estimates, not
observed charges or the final serialized packet's full cost.

For each checked skill, including dependencies, independently supply a
`DestinationTrust`: the destination's observed `LibraryBinding`, the
deployed pair and the separately retained, reviewed `RegistryArtifacts`.
Selection uses 2.2 `validate_destination` to enforce the reviewed role,
revision and exact document/resource bytes. It also requires the catalog
revision and all declared pins to agree with that independent check. Never
use the deployed pair as its own trust source or manufacture reviewed
inputs from catalog records. The 2.2 verifier currently supports only
`global:`; metadata for another origin is not a substitute for its verifier.
The verifier reads bytes to check pins; selection does not load them into
context, invoke their instructions, run tools or modify the registry.

## Record unavailable skills and new discoveries

`Selection.ready` is false if `issues` is nonempty. Use role `decisions`
to distinguish `missing` (explicitly absent), `unavailable` (not presently
qualifiable, including unknown metadata), and `disallowed` (policy,
applicability or trust conflict). An optional rejection is not a role
exemption. A failed required skill holds the task, with the affected
dependency in `blocked_on` when applicable.

Submit an already classified `Discovery` for the affected role. The Bridge
does not infer scope from catalog text:

| Discovery | Outcome |
| --- | --- |
| Optional aid that does not change the contract | Require a well-formed skill ID before checking policy. Record the decision; only qualify it on demand if both emergent discovery and on-demand resolution are allowed. Keep the required closure unchanged. |
| Missing mandatory skill | Hold; supply an explicitly allowed, qualified equivalent or replan the affected contract and revalidate. There is no automatic substitution. |
| Required service, new write path or other material scope change | Hold; replan the affected IDs, obtain applicable authority and revalidate before resuming. |

The result retains the declared role outcome, any `none` rationale, the
qualified `required_closure`, and per-root decisions (including optional
closures that qualified). CLI and role-packet callers must reject held
results and use only the requested role's required closure for essential
hand-off context. `execution_authorized` is always false. Callers must
revalidate changed facts or a changed snapshot before reuse, and separately
establish native authority, actual context cost, loading, invocation and
outcome evidence. The fixture tests do not lift the
[live catalog qualification hold](catalog.md#live-qualification-remains-on-hold).

## 可攜式技能選擇

[English](#portable-skill-selection) · [外部技能目錄](catalog.md#可攜式外部技能目錄)

任務 2.3 依
[BR-SELECTION](../../openspec/changes/portable-bridge/specs/bridge-capabilities/spec.md#requirement-select-the-minimum-sufficient-set-by-phase-and-role)
驗證已宣告的最小技能集合。此為經本機離線測試的交接檢查，不負責原生
載入或授予執行權限，也不代表實際目錄或主機已通過驗證。

### 宣告階段與各個請求角色

階段須為 `discovery`、`brainstorm`、`architecture`、`specification`、
`planning`、`planning-review`、`implementation`、`review`、`qa` 或
`verification` 之一。階段與角色相互獨立；審查階段不會自動請求全部角色，
也不會讓所有專門技能都變得適用。

呼叫 [`qualify_selection`](../../bridge/selection.py) 時，須獨立於宣告傳入
明確的請求角色。每個請求的 `executor`、`reviewer` 或 `qa` 都要提供一筆
`RoleSkills`，包含非空白的成果要求，以及：

- `required`：達成成果必須使用的完整技能 ID。每個必要技能及其依賴都必須通過。
- `optional`：可省略的輔助技能完整 ID。選用技能不能取代必要技能，即使通過
  檢查也無須納入必要上下文。
- `none_reason`：兩份清單皆不適用、且有效政策允許 `none` 時，明確說明原因。
  空清單沒有理由，不算豁免。`none` 只免除專門技能，不免除角色路由、成果要求或
  成果證據。

必要與選用技能 ID 皆須符合目錄的 `skillId` 格式：`origin:relative-id`，
最長 512 字元，前後不得有空白，結尾不得有換行。即使政策會略過該選用技能，
格式不符也會在查詢前暫停任務。格式正確但缺少、停用或因其他原因無法解析的
選用技能，不會阻擋任務。

例如，只為評估付款整合的審查者要求 `global:payment-integration`。若測試資料
已提供兩個正規化後的值，QA 可宣告 `none`；仍須比對並提供結果。不為 QA
查詢付款專門技能。

### 交接前驗證

選擇、2.1 [`Catalog`](catalog.md#可攜式外部技能目錄) 與 1.4 `resolve_profiles`
產生的 `ProfileRouting` 應使用同一份有效的 1.2 `EffectiveConfig`。路由綁定
任務 ID，且每個請求角色都須符合路由資格，包括適用時的獨立審查。每個請求角色
都須綁定其目前目的地的 `HostContext`：提供可用且在範圍內的工具、已驗證的
主機能力標籤，以及扣除非技能必要上下文後的剩餘輸入 token 預算。設定偏好不是
主機觀測結果。

只接受啟用且符合階段與角色的中繼資料；檢查每項所需工具和主機標籤，以及
完整依賴閉包的估計輸入 token 成本。閉包內依賴去重並排在使用者之前。先評估
必要技能，再依序評估已宣告與新發現的選用技能。同一角色的共同依賴只計一次。
若必要閉包超出預算，暫停任務，不截斷；選用技能若超出餘額則可省略，仍會標為
`unavailable`。這些是目錄估計值，不代表實際用量或最終序列化交接包的完整成本。

每個受檢技能（含依賴）皆應有獨立提供的 `DestinationTrust`：實測目的地
`LibraryBinding`、部署的檔案組及另行保存並已審查的 `RegistryArtifacts`。
選擇器用 2.2 `validate_destination` 驗證已審角色、版本和技能文件／資源的
精確位元組；目錄版本與宣告的所有固定摘要也必須與獨立驗證一致。不得以部署
檔案組自身作為信任來源，也不得從目錄資料製造已審輸入。2.2 目前只驗證
`global:`；其他來源的中繼資料不能代替相應驗證器。驗證器會讀取位元組以核對
固定摘要，選擇器不會將其載入上下文、執行其中指示、呼叫工具或修改登錄檔。

### 記錄不可用技能與新發現

`issues` 非空時，`Selection.ready` 為 false。角色的 `decisions` 區分
`missing`（明確不存在）、`unavailable`（目前無法驗證，包含未知中繼資料）
及 `disallowed`（政策、適用性或信任衝突）。選用項目不通過不等於角色豁免。
必要技能不通過會暫停任務；適用時以 `blocked_on` 指出受影響的依賴。

為受影響角色提交已分類的 `Discovery`，Bridge 不會由目錄文字推定範圍：

| 新發現 | 結果 |
| --- | --- |
| 不改變合約的選用輔助技能 | 先確認技能 ID 格式，再檢查政策。記錄決定；政策同時允許新發現與按需解析時，才按需驗證。不更動必要閉包。 |
| 缺少必要技能 | 暫停；明確允許且通過驗證的等效技能，或重訂受影響合約後重驗。不會自動替換。 |
| 必要服務、新寫入路徑或其他實質範圍變化 | 暫停；重規劃受影響 ID、取得適用授權並重驗，再恢復工作。 |

結果保留宣告的角色成果、`none` 理由、通過驗證的 `required_closure` 及各
根項目的決定（含通過的選用閉包）。CLI 與角色交接包的呼叫端須拒絕暫停
結果；交接的必要上下文只使用請求角色的必要閉包。`execution_authorized`
一律為 false。事實或快照變動後須重驗，另行確認原生權限、實際上下文成本、
載入、呼叫及成果證據。離線測試不解除
[實際目錄綁定的暫緩](catalog.md#實際綁定仍暫緩)。
