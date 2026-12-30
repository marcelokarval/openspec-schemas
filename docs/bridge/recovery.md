# Portable recovery

[繁體中文](#可攜復原) · [Source map / 來源清冊](sources.md)

This is the task 0.2 baseline for [BR-RECOVER](../../openspec/changes/portable-bridge/specs/bridge-reconciliation/spec.md#requirement-recover-portable-behavior-without-importing-host-policy).
It recovers reviewed sources and the marked-plan portion of legacy projection,
not the installed stack. It incorporates no local branch files or private
policy and makes no claim about a host's live state.

## Recover the selected set

Obtain [`components.json`](../../bridge/components.json) from the reviewed
candidate and its SHA-256 from a separately trusted review record. For this
manifest the pin is
`e80fb5dc7a8b733bdcd5905b94c086cb768aba9830ade467d9cef51167b19278`.
Do not derive an approval from a manifest that arrived with the sources under
inspection. The manifest is not in its own digest table; it binds the
compatibility adapter itself and the accepted inventory comparator. Preserve Git
file modes (`100644`, `100755`), not the original host's read/write permissions.

1. Materialize the manifest and its `components` at their logical paths in a
   clean root. Neither Git nor an installed bundle is required there.
2. Run the trusted adapter with `verify_components(root, manifest_sha256=pin)`.
   It returns the checked path, SHA-256 and mode for each component. Missing,
   duplicate, unexpected, unreadable, linked or mismatched sources stop recovery;
   do not substitute local bytes or repin an unreviewed adapter. Identity-bound
   source is excluded by review and pinning, not by guessing which strings are
   private. A matching digest alone cannot establish that new bytes are safe
   to publish.
3. For legacy projection, materialize separately approved `task_dag.py` at
   `superpowers-bridge/scripts/task_dag.py` with Git mode `100644`. One reproducible
   choice is the historical blob named under `historical_references.projection_2_2`.
   Read it with `git --no-replace-objects show <revision>:<path>` from a repository
   that has that revision. Supply the approved bytes' independent `dag_sha256`.
   Subsequent tasks may ship a new reviewed DAG without making this historical
   pin mandatory for the live checkout. The adapter executes the exact verified
   DAG bytes and never loads the checkout guard, rule parser or skill parser as
   an authority. Use the fixture sandbox for regression; a digest check is not
   an OS sandbox.

`project_legacy(root, manifest_sha256=pin, dag_sha256=dag_pin,
plan_text=plan, tasks_text=tasks, planning=observation)` returns the marked
plan's literal IDs and checklist lines, readiness states, decision holds, held
consumers, conflict-aware front and declared skills when present. The approved
DAG recomputes the front after holds, retaining marked reservations; there is no
second scheduler. It always reports `authorized: false` and
`verification: not_checked`. Native discovery, native status, policy display,
CLI flags and rendering remain outside this adapter. See the
[source-only test example](../../tests/test_recovery.py) for a hand-derived
legacy row with a held branch, contending tasks and a marked reservation.

Before any structural read, the adapter uses the verified DAG's
`decode_artifact` exactly once on each UTF-8 text. This removes one leading
BOM and normalizes CRLF and bare CR to LF; other Unicode separators are not
line breaks. Task markers, rules, holds and checklist line numbers all use
this same view. The DAG must recognize exactly one supported, visible task
contract marker. Missing, duplicate or unsupported task markers cannot enter
projection or preflight. For a skill-marked plan, the adapter binds a declaration-only
validator inside the verified DAG's own namespace: all three roles are
required, references must have the supported origin/path syntax, and duplicates
are rejected. It does not import the host skill module, change the process
module search path or read a local registry. All-`none` skills need no skill
trust check.

When a rule marker or any non-`none` skill is present, `planning` is required.
Pass the result of successful planning independently obtained from the
qualified guard, not a raw list of holds. The caller binds the observed result
to the exact `plan_text` and `tasks_text` it evaluated as
`{"status": "ok", "input_sha256": ..., "rule_blocked_tasks": [...]}`. The hash
is SHA-256 of `json.dumps([plan_text, tasks_text]).encode()` with Python's
default JSON options, over the **original texts before normalization**.
Planning and preflight observations for equivalent normalized text are
stale if either original differs. Provide an explicit empty block list when the successful
observation reports no blocks (including a skill-only plan). For a rule-marked
plan the observed IDs must be unique, known, unchecked and match the plan's
declared blocked tasks. A malformed rule marker, orphan rule fields, missing
or stale planning observation, or inconsistent block list stops projection;
the adapter does not resolve external rules or qualify skill trust itself.
A task-marked plan with neither a rule marker nor non-`none` skills needs
no planning observation for ordinary projection.

Ordinary projection never exposes `preflight` or `task_writes`. Supply both
`preflight_base` and an independently obtained `preflight` observation to
request those fields. The trusted caller is responsible for observing the
active change, consistent strict validation and the qualified guard against
the intended repository, candidate and manifest. The adapter checks
`status: ok`, `strict: true`, `manifest: true`, matching `base` and
`rule_blocked_tasks`, canonical `head`/`candidate` identifiers and the same
`input_sha256` used to correlate planning. Preflight cannot replace required
planning evidence or bypass the task marker. It exposes only the checked
observation fields and model-declared writes, or rejects the request. It does not verify the
observation's provenance, run preflight, grant the declared writes or mark
verification complete.

### Why a small adapter?

Importing the local launcher and gate would recover their host assumptions as
well as their semantics. Duplicating the eligibility code would drift from the
marked plan and its claim rules. Instead, the adapter uses the approved DAG for
IDs, dependencies and conflicts and translates only the legacy row fields.
The immutable Git records identify behavior to compare, not permission to run
those scripts or to copy the rest of that tree. Exact observed modes and
identities for the following exceptions remain in the [source map](sources.md#local-reference-installed-stack-and-launcher).

## Installed exceptions and recovery ownership

The observations below describe coordinator-reviewed deltas, not a
qualification result. `E/` stands for the public logical prefix
`engineering-stack/`. Each successor is a separate review and test gate.

| G22 exception | Review delta / 已審差異 | Owner → recovery and successor / 負責人 → 復原與後續 |
| --- | --- | --- |
| `bin/stack-check` | Split policy; combined `--json --dag` / 分離政策；合併 JSON 與 DAG | Interface and documentation maintainers → compare with pinned launcher; port diagnostics and CLI separately from projection, 3.1/3.2/3.4 / 介面及文件維護者從固定啟動器重建診斷，與投影分開 |
| `E/gate.py` | Split policy inputs / 分離政策輸入 | Admission owner → independently rehearse split inputs and deny cases, 4.1/5.2 / 准入負責人獨立演練分離輸入與拒絕情境 |
| `E/verifier.py` | Repinned launcher / 更新啟動器固定值 | Verification owner → bind a reviewed launcher and exact candidate, 3.3 / 驗證負責人綁定已審啟動器與確切候選 |
| `E/test_bridge22.py` | Split-policy and isolated protocol regression / 分離政策與隔離通訊回歸 | Bridge QA → re-express the reference cases as offline acceptance, 3.3/4.1 / Bridge QA 重建離線驗收 |
| `E/test_integration.py` | Split-policy and isolated protocol regression / 分離政策與隔離通訊回歸 | Integration QA → reproduce success and denial in an isolated fixture, 4.1/5.2 / 整合 QA 以隔離測試重現成功與拒絕 |
| `E/test_verifier.py` | Split-policy and isolated protocol regression / 分離政策與隔離通訊回歸 | Verification QA → reproduce candidate and protocol contrasts, 3.3 / 驗證 QA 重建候選與通訊對照 |
| `E/adapters/opencode/README.md` | Combined diagnostics and ABI trial, 2.5.1 → 2.6.7 / 合併診斷與 ABI 試驗 | OpenCode owner → document version limits and verify native behavior independently, 3.4/4.3 / OpenCode 負責人記錄版本限制並獨立驗證 |
| `E/adapters/opencode/gate.test.mjs` | Combined diagnostic and ABI test delta / 合併診斷與 ABI 測試差異 | OpenCode QA → rebuild positive and negative version-specific tests, 4.1/4.3 / OpenCode QA 重建版本專屬正反測試 |
| `E/adapters/opencode/index.mjs` | Combined diagnostic entry point / 合併診斷入口 | OpenCode owner → bind actual post-decode targets via native APIs, 4.3 / OpenCode 負責人透過原生介面綁定解碼後目標 |
| `E/adapters/opencode/installed-api.mjs` | ABI trial, 2.5.1 → 2.6.7; not live proof / ABI 試驗，非實際執行證據 | OpenCode owner → qualify the effective ABI and observed hooks, 4.3 / OpenCode 負責人驗證有效 ABI 與實測掛鉤 |
| `E/skill_receipt.py` | Observes session, native skill origin, pinned body before work and oracle command output/result / 觀測工作階段、原生技能來源、先行固定內容及判定指令結果 | Evidence owner → prove provenance and ordering independently, 3.3 / 證據負責人獨立證明出處及時序 |
| `E/skill_delivery.py` | Binds dispatch role, candidate and distinct sessions; rechecks observation / 綁定派送角色、候選及相異工作階段，並重驗觀測 | Delivery owner → re-express the envelope and test the native handoff separately, 3.3/4.1/5.1 / 交付負責人重建封套，另測原生交接 |
| `E/qa_delivery.sh` | Isolated delivery experiment / 隔離交付實驗 | Delivery QA → reproduce with fixture inputs and no live transport, 5.1/5.2 / 交付 QA 以測試輸入重建，不使用實際傳輸 |
| `E/test_delivery.py` | Isolated delivery experiment / 隔離交付實驗 | Delivery QA → rebuild rejection for swapped roles, candidates and sessions, 3.3/5.1 / 交付 QA 重建角色、候選及工作階段對調的拒絕測試 |
| `E/test_round.py` | Isolated round experiment / 隔離輪次實驗 | Integration QA → rehearse independent review and recovery, 5.1/5.2 / 整合 QA 演練獨立審查及復原 |
| `E/test_skill_receipt.py` | Isolated receipt experiment / 隔離收據實驗 | Evidence QA → rebuild observation and oracle contrasts, 3.3 / 證據 QA 重建觀測與判定對照 |

### Other local bindings / 其他本機綁定

| Binding / 綁定 | Owner → recovery / 負責人 → 復原 |
| --- | --- |
| Policy origin and split policy references / 政策來源與分離參照 | Local policy owner → rediscover approved policy inputs through native lookup, never copy them into the baseline (1.2/3.4/4.1) / 以原生查詢重新解析，不複製 |
| Effective OpenSpec root, change, schema and bundle / 有效專案根、變更、綱要與套件 | Schema maintainer → rediscover and independently verify approved source and native status (1.1/3.4) / 重新解析並獨立驗證來源與原生狀態 |
| Modified checkout guard and existing receipt regression / 工作目錄防護程式差異與既有收據測試 | Repository and evidence owners → preserve both unchanged pending reconciliation (3.3) / 保持原樣直到 3.3 協調 |
| Three maintainer guides / 三份維護指南 | Separate PR owner → retain as independent input (excluded from 0.2) / 由原 PR 管理，不納入 0.2 |
| Catalog source and trust index / 目錄來源與信任索引 | Catalog and trust owners → resolve logical locators and reconcile each pin (2.1/2.2/2.3) / 解析邏輯位置並逐筆核對固定值 |
| `omo` registry mismatch / `omo` 登錄差異 | Registry and OmO owners → reconcile privately before native qualification (2.2/4.2) / 私下核對後方可進行原生資格驗證 |
| `opencode` registry mismatch / `opencode` 登錄差異 | Registry and OpenCode owners → reconcile privately before native qualification (2.2/4.3) / 私下核對後方可進行原生資格驗證 |
| Codex native scopes / Codex 原生範圍 | Codex owner → requalify each operation against emitted events (4.4) / 按實際事件逐項驗證 |
| Hermes session binding / Hermes 工作階段綁定 | Hermes owner → prove native identity and cross-session rejection (4.5) / 證明原生身分並拒絕跨階段重用 |
| AGY callbacks / AGY 回呼 | AGY owner → prove version-specific callback coverage; otherwise report unavailable enforcement (4.6) / 驗證版本回呼範圍，否則標示無法強制 |
| DSH target root / DSH 目標根目錄 | DSH owner → rebind and prove the actual native root (4.7) / 重新綁定並證明原生根目錄 |
| Broker, transport, service units and watcher state / 代理、傳輸、服務單元與監看狀態 | Local service operator → private bindings and isolated activation/rollback rehearsal only (4.1/5.2) / 私下綁定，只做隔離啟用與回復演練 |
| Admission mandate and native permissions / 准入授權與原生權限 | Operator and native host → establish a fresh, scoped authorization outside the adapter (4.1/5.2) / 於轉接器之外建立當次範圍授權 |
| Qualification receipts and observer/oracle state / 資格收據及觀測判定狀態 | Evidence and QA owners → recollect independent evidence, not session exports (3.3/4.1/5.1) / 重新取得獨立證據，不匯出工作階段資料 |
| Release, clone, discovery and activation bindings / 發佈、複製、探索與啟用綁定 | Library and workstation operators → rehearse first; every real transition requires its own approval and readback (5.2–5.6) / 先演練，實際遷移須獨立授權並回讀 |

`held/operator-01`, `held/operator-02`, `held/operator-03`, `held/operator-04`,
`held/operator-05`, `held/operator-06`, `held/operator-07` and `held/operator-08`
are eight distinct held bindings. **For each**, the local operator preserves it
in place and resolves recovery privately under separate authority; no private
path, name, bytes, digest or mode is published. Rehearsal 5.2 does not release
these holds. / 八個別名各自受阻；對每一項，本機操作者保留原物，另經授權
私下復原，不公開路徑、名稱、內容、摘要或模式。5.2 演練不解除限制。

## 可攜復原

[規格 BR-RECOVER](../../openspec/changes/portable-bridge/specs/bridge-reconciliation/spec.md#requirement-recover-portable-behavior-without-importing-host-policy)
的 0.2 基準只重建通過審查的來源與舊版標記計畫的投影；不匯入已安裝工具
或私人政策，也不是實際執行環境的證明。上表逐一記錄例外、負責人及後續動作。

1. 從審查候選取得 [`components.json`](../../bridge/components.json)，從獨立可信
   的審查紀錄取得其 SHA-256（如上），依邏輯路徑還原清單內檔案。保留
   Git 模式 `100644` / `100755`，不保留原主機權限。清單不對自身取摘要，
   但涵蓋轉接器及已接受的清冊比較器。
2. 用可信的 `verify_components(root, manifest_sha256=pin)` 驗證。缺少、重複、
   非預期、無法讀取、連結或不相符時一律拒絕；不得因檔案自行聲稱新摘要就
   採用未審差異。以審查與獨立摘要排除綁定工作站的內容，不猜測字串是否私人。
3. 投影另行提供已核准的 `task_dag.py` 與其 `dag_sha256`。可使用清單內的
   2.2 歷史版本，並按上方固定 Git 路徑重建；後續任務可審查更新版，不把歷史
   摘要當成工作目錄強制條件。只執行已核對的 DAG 位元組，不把工作目錄
   防護程式作為權威；摘要驗證不等同作業系統沙箱。

`project_legacy` 保留原樣任務 ID 與行號、就緒狀態、決策保留項、受阻下游、
衝突感知的批次和技能宣告。原 DAG 在套用保留項後重算批次，並保留標記
任務的資源占用；沒有第二套排程。結果恆為 `authorized: false`、
`verification: not_checked`。任何結構讀取前，已驗證 DAG 的
`decode_artifact` 對兩份 UTF-8 文字各執行一次：移除單一起始 BOM，將 CRLF
及單獨 CR 轉為 LF，不將其他 Unicode 分隔字元視為換行。任務標記、規則、
保留項與任務清單行號共用同一份正規化結果。任務標記必須可見、唯一且為支援版本；即使
已有預檢也不接受缺少、重複或不支援的標記。轉接器只在已驗證的 DAG 命名
空間內檢查技能宣告的三個角色、來源與路徑語法及重複項，不匯入主機技能模組、
不改變模組搜尋路徑，也不讀取本機信任登錄。全部角色為 `none` 時不需技能
信任證明。

如有規則標記或任何非 `none` 的技能，須提供由合格防護程式獨立取得的成功
`planning` 觀測：`status: ok`、對應確切計畫及任務文字的 `input_sha256`，
以及明確的 `rule_blocked_tasks` 清單（沒有阻擋時為空清單）。摘要按上方算法
綁定正規化前的兩份原始文字；任一原文有異，即使正規化結果相同，規劃或預檢觀測
也視為過期。
規則阻擋 ID 必須存在、不重複、未勾選完成，並與計畫宣告的阻擋相符。無效
規則標記、缺少或過期觀測及不一致阻擋皆拒絕；轉接器不解析外部規則，也不
替技能建立信任。

只有明確提供 `preflight_base` 及與相同計畫輸入、嚴格驗證、清單、候選和
規則阻擋一致的獨立 `preflight` 觀測，才傳回觀測欄位與 `task_writes`。
預檢不能替代必要的 `planning` 證據。呼叫端負責證據來源；轉接器不執行預檢、
不授權寫入也不標示已驗證。離線測試不代表原生准入、權限、資格驗證或傳輸
已證實。操作與安裝診斷由後續任務處理。
