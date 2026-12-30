# Portable external skill catalog

[繁體中文](#可攜式外部技能目錄) · [Portable recovery / 可攜復原](recovery.md)

Task 2.1 implements the fixture-facing API for
[BR-CATALOG](../../openspec/changes/portable-bridge/specs/bridge-capabilities/spec.md#requirement-resolve-stable-identities-through-a-qualified-external-catalog).
The index, library and search engines remain in `agents-global`. The Bridge
does not discover a service, run the catalog CLI, index the library, read a
skill body or grant permission to load one.

## Bind and call

Use [`Catalog`](../../bridge/catalog.py) with a resolved 1.2 `EffectiveConfig`.
Supply these three inputs from the trusted user side, independently of the
project or change:

| Input | Key → value |
| --- | --- |
| `user_locations` | Effective `user.*` logical locator → absolute library directory or catalog path |
| `user_revisions` | Active origin → expected immutable full Git commit ID (40 or 64 lowercase hex digits) |
| `providers` | Effective catalog locator → selected `CatalogProvider` |

Only origins left in `skills.sources` after policy narrowing are eligible.
Both locations resolve via `EffectiveConfig.resolve_location`; missing
paths, relative paths, symlinks (including ancestors), traversal and missing
revision bindings stop the affected source. Do not normalize a substituted
path before handing it to the resolver. The caller must establish mapping
provenance; path checks cannot prove who provided a mapping, establish the
root's revision, detect arbitrary mount aliases, or lock a mutable filesystem.
An approved location move changes the trusted user mapping, not the plan ID.

* `lookup(query, mode="lexical" | "semantic", language=...)` forwards one
  mode and a language permitted by `skills.discovery.languages`. The producer
  implements each search method and indexes localized aliases and triggers.
  There is no fallback, local ranking or embedding model. The Bridge preserves
  provider order within each origin and sorts origins by ID. It evaluates
  localized positive and negative phrases on consecutive Unicode word tokens
  after case-folding and NFC normalization. Negative matches make a candidate
  ineligible even if a positive match is present; a semantic candidate need
  not contain a literal positive phrase.
* The summary exposes `origin`, `revision`, `summary`, `matched_positive`,
  `matched_negative` and `reasons`. Disabled and ineligible rows remain
  visible with reasons. A repeated canonical ID receives `duplicate-id`;
  distinct IDs sharing a final name in the returned set receive
  `ambiguous-name`. Results contain candidates and per-origin `issues`,
  never an automatically selected skill. No detail call or body preload is
  part of lookup. A source issue can make a result partial; it is not proof of
  absence or uniqueness.
* `detail("origin:relative-id")` requires a qualified ID even when lookup
  returned only one hit. It reads metadata on demand, not skill or helper
  bytes. An ineligible origin or row, duplicate ID, unexpected ID, absent
  record or unavailable provider is explicit. Unavailable fields yield
  `missing_fields`. `available` means that the response matched the mapping
  and contains complete metadata; it does not authorize use.

Both results always have `authorized: false`. In particular, declared pins,
roles, tools, evidence and host compatibility are provider metadata, not
verified bytes, effective role permissions, proof of invocation or a host
qualification. Reviewed pins and destination verification belong to 2.2;
minimum selection and policy-aware handoff belong to 2.3.

## Provider contract v1

Implement `lookup(source, *, query, mode, language)` and
`detail(source, *, skill_id)` over the supplied `CatalogSource` origin,
library root and catalog path. Each operation returns `None` when the
provider is unavailable, or a JSON-shaped mapping following
[`catalog.schema.json`](../../bridge/catalog.schema.json). The envelope
has `version: 1`, `kind`, `origin`, observed source `revision` and `entries`.
Return the independently observed indexed revision for **both** operations,
including empty results. Do not echo a requested or configured pin. Return
all discoverable collisions, including disabled matches, not a deduplicated
winner; detail returns all rows for the exact requested ID. An empty list
means a successful query with no match, not a missing index or field.

| Response | Required entry metadata |
| --- | --- |
| `lookup` | Qualified ID, short description, status, language-tagged aliases and positive/negative triggers. No body, long description, path or pins. |
| `detail` | Qualified ID; SHA-256 of the reviewed `SKILL.md` bytes and source-relative resource SHA-256s; short and long descriptions; phases; roles; qualified dependency IDs; tool IDs; estimated input-token cost; status; quality evidence references; host capability references. |

Use explicit `null` for unknown detail metadata, never fabricated values.
An empty list or resource map means known empty. A missing required key,
invalid type, unrecognized field (including `body`), unsupported version or
origin/revision mismatch is rejected. A provider that cannot supply the
required summary metadata must report unavailable. Metadata is bounded
and validated locally without an external JSON Schema dependency.

## Live qualification remains on hold

In the coordinator's separate observation, current `inspect` returned only
`path`, `blob`, `owner`, `name`, `description`, `state`, `invalid` and
`links`. `blob` is **not** a SHA-256 pin of the raw reviewed skill bytes.
Lexical `pagamentos` missed `payment-integration`; lexical `payments`
ranked it second. This task did not rerun those commands or qualify the live
catalog, either search mode, or any host.

Before real binding, the catalog producer must, under separately authorized
work in its own repository:

1. Expose versioned metadata-only lookup and detail for the explicitly bound
   index and library, with stable qualified IDs, an independently observed
   immutable source revision on every response, and explicit unavailable
   outcomes. Reconcile records with that revision; do not pass a mutable
   checkout or a blob identifier off as the reviewed revision.
2. Index bilingual aliases and positive/negative trigger phrases and support
   separately requested lexical and semantic lookup. Preserve collisions,
   disabled and ineligible states, and do not fetch skill bodies for summary.
3. Provide all detail fields above without synthesizing policy, pins or
   evidence. Compute or publish reviewed SHA-256 pins of the exact skill and
   resource bytes, independently of catalog blob IDs; use `null` when facts
   are unavailable. Missing required metadata remains a hold, not a reason
   to promote an adapter that guesses. Independently recheck matching
   revisions, relocations, metadata and failure contrasts before enabling
   the live binding.

## 可攜式外部技能目錄

[English](#portable-external-skill-catalog) · [可攜復原](recovery.md#可攜復原)

任務 2.1 實作
[BR-CATALOG](../../openspec/changes/portable-bridge/specs/bridge-capabilities/spec.md#requirement-resolve-stable-identities-through-a-qualified-external-catalog)
的離線測試介面。索引、技能庫與搜尋引擎仍由 `agents-global` 管理。Bridge
不會探索服務、執行目錄 CLI、重建索引、讀取技能正文或授予載入權限。

### 綁定與呼叫

以 1.2 解析得到的 `EffectiveConfig` 建構 [`Catalog`](../../bridge/catalog.py)。
呼叫端從可信使用者層獨立提供 `user_locations`（有效 `user.*` 邏輯名稱對應
絕對技能庫目錄或目錄索引路徑）、`user_revisions`（來源 ID 對應預期的完整
Git 提交 ID，40 或 64 個小寫十六進位字元）及 `providers`（目錄邏輯名稱對應
選定的 `CatalogProvider`）；不得從專案或變更取得這些輸入。

只處理政策收窄後仍在 `skills.sources` 的來源。兩個路徑均透過
`EffectiveConfig.resolve_location` 解析；缺少路徑、相對路徑、符號連結
（含上層）、路徑穿越或缺少版本綁定都會阻擋該來源。不得事先將替換過的路徑
正規化。呼叫端須確認映射出處；路徑檢查不能證明映射作者、來源實際版本或任意
掛載別名，也不能鎖定可變檔案系統。核准搬遷只更改使用者映射，不更改計畫 ID。

* `lookup` 接受 `lexical` 或 `semantic`、以及
  `skills.discovery.languages` 允許的語言。提供者實作兩種搜尋並索引在地化
  別名與觸發詞。Bridge 不代為回退、重排或產生嵌入；按來源 ID 排列，保留來源
  內順序。觸發詞經大小寫折疊與 NFC 後以連續 Unicode 詞比對。命中負向觸發時
  即使亦命中正向觸發仍不合格；語意候選不必包含字面上的正向觸發詞。
* 摘要回報來源、版本、摘要資料、命中的正負觸發詞與原因。停用和不合格項目
  仍可見；重複完整 ID 標示 `duplicate-id`，回傳結果中不同 ID 的末段名稱
  相同則標示 `ambiguous-name`。結果僅有候選與各來源問題，不自動選擇、
  不呼叫詳細查詢，也不預載正文。部分來源失敗不能證明缺項或唯一性。
* `detail("origin:relative-id")` 即使只有一筆候選仍要求完整 ID，只按需讀取
  中繼資料，不開啟技能或輔助資源。來源或資料列不合格、重複 ID、非預期 ID、
  無匹配或提供者不可用均明確回報；缺少資料以 `missing_fields` 表示。
  `available` 只代表回應符合映射且中繼資料完整，不代表可使用。

兩種結果一律為 `authorized: false`。固定摘要、角色、工具、證據與主機相容性
是提供者所宣告的資料，不是位元組驗證、有效角色權限、呼叫證明或原生資格。
2.2 負責已審固定值及目的地驗證，2.3 負責最小選擇與符合政策的交接。

### 提供者合約 v1

在提供的 `CatalogSource` 來源 ID、技能庫根目錄與索引路徑上實作 `lookup`
及 `detail`。不可用時傳回 `None`，其餘傳回符合
[`catalog.schema.json`](../../bridge/catalog.schema.json) 的 JSON 形狀物件。
封套含 `version: 1`、`kind`、`origin`、實測來源 `revision` 和 `entries`。
兩種查詢即使沒有結果，也須提供索引所對應的獨立觀測版本，不得照抄設定值。
須回傳衝突及停用匹配而不擅自去重選勝；詳細查詢須回傳確切 ID 的全部項目。
空清單代表成功但查無匹配，不代表索引或欄位缺失。

摘要要求完整 ID、短描述、狀態及帶語言標籤的別名、正負觸發詞；不含正文、
長描述、路徑或固定值。詳細資料要求完整 ID、經審查 `SKILL.md` 與各相對
資源的 SHA-256、長短描述、階段、角色、完整依賴 ID、工具 ID、估計輸入
token 成本、狀態、品質證據及主機能力參照。未知詳細資料必須明示 `null`，
不能虛構；空清單或空資源對應表示已知為空。缺少必要欄位、不合法型別、
額外欄位（含 `body`）、不支援版本或來源／版本不符一律拒絕。缺少必要摘要
時提供者應回報不可用。中繼資料有大小上限，由 Bridge 在本機驗證，不依賴
外部 JSON Schema 函式庫。

### 實際綁定仍暫緩

協調者另行觀測到目前 `inspect` 只傳回 `path`、`blob`、`owner`、`name`、
`description`、`state`、`invalid` 和 `links`；`blob` **不是**已審技能原始
位元組的 SHA-256。字面搜尋 `pagamentos` 找不到 `payment-integration`；
搜尋 `payments` 排第二。本任務未重跑這些命令，也未驗證實際目錄、搜尋或主機。

正式綁定前，目錄產生者須在其儲存庫另經授權：為明確綁定的技能庫及索引提供
帶版本的純中繼資料查詢，以穩定完整 ID、獨立實測的不可變版本及明確不可用結果
核對每一筆資料；建立雙語別名及正負觸發詞索引、分別支援字面和語意搜尋，
不去除衝突／停用／不合格項目且摘要不讀正文；提供上述詳細欄位及精確技能和
資源位元組的已審 SHA-256，不以 blob ID 或工作目錄代替。未知事實用 `null`，
缺必要資料時繼續暫緩，不以猜測補全。啟用前須獨立重驗版本、搬遷、中繼資料
與失敗對照。
