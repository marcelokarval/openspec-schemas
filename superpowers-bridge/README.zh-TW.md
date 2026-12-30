# superpowers-bridge v2

[English](README.md) · [繁體中文](README.zh-TW.md)

## 獨立 bundle

此目錄是完整的 OpenSpec schema bundle。安裝與驗證不需要 portable `bin/bridge`、
host adapter、repository checkout 或 skill 管理工具。這是本地候選，不代表
相容、外部採用或 adapter 合格。Superpowers 另行安裝；驗證 schema 不會安裝、載入或呼叫 skill。

1. 在已授權 consumer 使用已批准的 OpenSpec 版本與既有管理工具。見
   [固定版本上游 README](https://github.com/Fission-AI/OpenSpec/blob/288182470c89874d098609396b98ce129ff4d4ab/README.md)
   與 [OpenSpec 安裝指引](https://openspec.dev/docs/installation)。只有已批准設定的新專案
   才執行 `openspec init`；既有專案先檢查預設及進行中變更。
2. 在已核准變更前確認受影響設定與同名 bundle；備份複製須事先另獲明確批准。
   將完整且已核准的 `superpowers-bridge/` 複製到
   `<project>/openspec/schemas/superpowers-bridge/` 或已批准的 OpenSpec 使用者 schema 目錄。
   Linux 上 OpenSpec 2.4.2 的使用者 bundle 目標為
   `${XDG_DATA_HOME:-$HOME/.local/share}/openspec/schemas/superpowers-bridge/`，
   與下文的 skill 登錄檔位置不同。不要合併目錄或預設覆蓋使用中的安裝。
3. 若要設為預設，在專案 `openspec/config.yaml` 設 `schema: superpowers-bridge`，
   保留其他設定。優先順序為明確選擇、變更中繼資料、專案預設、引擎預設。
   同名套件從專案優先於使用者目錄，引擎內建 package 為備援。
4. 在目標 consumer 執行 `openspec --version`、`openspec schema which superpowers-bridge --json`
   和 `openspec schema validate superpowers-bridge --json`，比對後兩者的名稱及 bundle 目錄。
   既有變更另以 `openspec status --change <id> --json` 核對 `schemaName` 與 `changeRoot`，
   不能用 `planningHome.defaultSchema` 代替。分別記錄 `VERSION`（bundle 版本）、
   `schema.yaml` 版本、`source-versions.json`（審閱 pins）與已安裝的執行檔版本。
   原生探索可能寫入快取；應在已批准環境或對等暫用配置採集，不可由診斷暗中執行。
5. 升級前記錄可用版本、選擇設定與 bundle 目錄的版本身分，先分開測試選定替代品。
   `openspec update` 更新生成的 skills，不會更新執行檔；支援時用 `--dry-run --json`
   預覽，不強制覆寫。還原 bundle、pins 與設定須事先獲得明確批准，完成後重跑原生解析及驗證。
   移除也須事先獲得明確批准；先找出仍選用此 schema 的變更，還原前一個預設或僅移除採用的項目，
   再撤下已批准的那份安裝；重查勝出的 schema（包括較低優先來源）。保留變更文件、
   歷史及無關設定；不要暗中遷移進行中的變更或移除其他元件。

## 技能契約（2.2）

新計畫在 `tasks.md` 與 `plan.md` 第一個核取方塊或任務前均保留可見的
`Bridge task contract: 2`；`plan.md` 另有 `Bridge skill contract: 1`，
每個任務 ID 分列 executor、reviewer、qa。新計畫的 guard 指令使用
`--require-skills` 與 `--require-coverage`。舊計畫保留原契約，不自動遷移。
在每台目標主機從可信版本建立 `~/.config/openspec/bridge-skills.tsv`，以定位字元
分隔完整 `global:` 路徑、SKILL.md 的 SHA-256 和允許的角色。驗證不代表已執行或授權。
詳見[格式與範例](README.md#skill-contract-22)。

此 checkout 候選擴充 2.2 獨立讀取器，支援選用的操作人控制檔
`~/.config/openspec/bridge-library-root`。不存在時維持 `~/.agents/skills`。
存在時必須是目前使用者擁有、非群組或其他人可寫入的直接一般檔，最多 4096 bytes。
內容只能是一個相對於 HOME 的 ASCII checkout 路徑，結尾可有一個 LF；以斜線分隔的
各段只能使用英文字母、數字、`.`、`_`、`-`，不可為 `.`、`..` 或 `.agents.remove`。
讀取器在該 checkout 的 `skills/` 下尋找文件；間接路徑、無效或不可用的設定均失敗，
不回退至舊位置。專案設定不能選擇此根目錄。選擇不授予信任，仍須符合獨立 TSV
的 pins 與角色限制。獨立讀取器只檢查文件 bytes，不檢查 portable registry 的 helper manifest。

獨立 catalog installer 可用 `--root <relative>` 選擇相同 checkout；須確認 checkout
一致且本地 Git hooks 已就位。其預設不變，遇到衝突檔案須拒絕，不可覆寫。
這些是不同的控制，不是安裝或切換指令。此原始碼擴充不會變更使用中的 bundle、
catalog、policy 或 service；替換須先獨立證明所有前提，並另獲授權。

本套件結合 [OpenSpec](https://github.com/Fission-AI/OpenSpec) 文件與
[Superpowers](https://github.com/obra/superpowers) 規劃及執行紀律。schema
只是提示指引，不是執行期強制機制。來源版本清單選定 CI 使用 OpenSpec 2.4.1，
並記錄 Superpowers v7.1.0 作為來源參考。本地 CLI 驗證與託管 CI 是不同證據；
兩者皆不代表端到端相容或實際 agent 執行。

## 前置檢查與驗證

使用已授權工作區，明確指定 Git repository 根目錄、祖先 base 與現有 change
目錄；不需要 remote。路徑應引用為參數，勿作為 shell 片段。替換 `<bundle>`；
新計畫的每個指令都須使用兩個嚴格旗標：

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' preflight --repo '<repo>' --base '<base>' --change '<change>' --require-skills --require-coverage
python3 -B '<bundle>/scripts/bridge_guard.py' candidate --repo '<repo>' --base '<base>' --change '<change>' --require-skills --require-coverage
python3 -B '<bundle>/scripts/bridge_guard.py' verify --repo '<repo>' --base '<base>' --change '<change>' --require-skills --require-coverage
```

歷史計畫依實際解析的版本保留標記與適用旗標：歷史 2.1 coverage 路徑要檢查 coverage，
2.2 適用時要檢查 skills。marked 收據本身不代表涵蓋完整。不可自動遷移、移除必要標記
或旗標，或將新契約的檢查失敗當成退回舊版的理由。

前置檢查要求非空 brainstorm、proposal、design、tasks、plan，以及至少一個
`specs/**/spec.md`。缺少即停止，不得由聊天內容重建。建立或轉移工作區須另行
授權並重新檢查。tasks 使用唯一的 `- [ ] 1.1 說明` 穩定 ID；plan 需引用該 ID，
記錄實際測試結果與審查 candidate 身分。行為變更須記錄 RED/GREEN；只描述既有行為
的測試可依下節使用不同證據格式。

實作後執行 candidate，將 candidate 摘要單獨放在 `verify.md` 的
`## Candidate`。實際取得證據後，在 `## Mandatory checks` 放置三行
`- [x] structural`、`- [x] tests`、`- [x] review`。必要工作與缺口都解決後，
`## Overall Decision` 僅使用 `- [x] PASS`；其他狀態不是 PASS。第一次 verify 前，
須取得並記錄對此精確 candidate 與實際證據的正面獨立審查，然後執行 verify。接著撰寫以證據為基礎的
retrospective，再以相同 repository、base、change 與參數重跑 verify；
新計畫兩次都須使用兩個旗標，並要求範圍內 coverage 完整。兩次的 candidate 與 verdict 必須相同；
失敗或漂移即停止。若 inventory 涵蓋 retrospective，須依下列條件在 candidate 凍結前
規劃其 exclusion 與 disposition。先在 change 建立 `candidate-manifest.json`，例如
`{"paths":[{"path":"src/new.py","state":"present"},{"path":"src/old.py","state":"absent"}]}`，列出相關實作
檔（包括被忽略檔案）的 repository 相對路徑及最終狀態。preflight 容許預計新增
檔案尚未存在、預計刪除檔案仍存在；candidate 與 verify 要求 present 存在且
absent 不存在。現存父目錄不得為符號連結；preflight 摘要僅供準備。
不可列入 change 內檔案；owner 與
審查者須核對清單完整性：歷史路徑不會偵測未列入檔案及新增檔；coverage-aware 檢查在已授權宣告範圍內
核對，已知遺漏或不確定時停止，不能證明範圍外的檔案。摘要綁定 base、HEAD、
清單、列出的檔案與必要規劃/spec；符號連結及不支援的檔案類型會被拒絕。
事後報告排除在摘要外。當 inventory 以 file 或 directory 涵蓋 retrospective 時，
只有在 candidate 之後建立的檔案是此 change 精確 retrospective 路徑的一般檔、已明確排除且
disposition 為 `before: absent` 與 `mode: null`、未進入 index（含 intent-to-add），且其他已綁定
輸入沒有漂移時，才保留身分；其他情況可能使 candidate 失效或受阻。已涵蓋檔案
變更會使摘要失效。guard 只檢查格式與新鮮度，不證明測試執行、
審查獨立性、語意完整性或人工驗收。

另建 `evidence.json`，其格式見英文 README 範例。每個 task ID 都要有對應 plan ID；
一般任務記錄 RED/GREEN 指令、證據與精確 outcome `expected_failure` / `passed`。
已宣告的純特性測試例外：依下方「既有行為的純特性測試」規則，以 `characterization`
記錄 Git base 與 candidate 各自通過的證據，不填 RED/GREEN。另記錄 structural 指令及
`pass`、獨立 reviewer 身分及 `pass`、相同 candidate，以及空的 unresolved 陣列。
plan 每個任務使用 `## Task 1.1` 或 `## Task 1.1: 標題`，不得有未完成項；GREEN 的
`details` 不可與成功矛盾。報告中的 FAIL 或 NOT VERIFIED 會阻止通過；既往失敗另行保存。
既有 `details` 記錄仍相容；guard 核對可識別的執行摘要及 RED 的預期斷言失敗，
不解讀任意文字。`Ran 12 tests: 12 passed, 0 errors` 可作為 GREEN；零個測試不能通過。
既有 `passed; asserted existing SQLite error: no such table: example` 仍支援，
但前綴 `asserted` 不會把測試執行失敗或跳過變成領域觀察。
在同一筆觀察中，guard 會交叉核對可識別的測試總數、結果計數、狀態及結束碼，
包括多行 `unittest` 輸出及可識別的 `pytest` 摘要，不論有無等號分隔或耗時。
`no tests ran` 或收集數為零均與已執行的主張矛盾。正數的收集資訊可與同一筆觀察中
的有效結果並存，但本身不能證明已執行測試。執行數不得超過選取數；未記錄選取數時，
上限為收集數扣除取消選取數。收集時的錯誤或跳過會阻止通過。警告和取消選取不計入測試結果。只有
通過計數而無失敗計數，即使記錄了斷言或未列出總數，也不能作為 RED。`0 errors`
不會抵銷失敗、跳過或非零結束碼。純特性測試的兩筆觀察也適用上述檢查。

新證據建議用 `execution` 取代 `details`，並用可選的 `observation` 記錄領域結果。
`execution` 記錄 `state: completed`、正數且一致的測試總數及各結果計數，並要求無
執行錯誤或跳過。GREEN 要求全部通過且結束碼為零；RED 要求一個預期的斷言失敗、
正數結束碼，並在 `execution.assertion` 記錄不同的 `expected` 和 `actual`。
這些資料仍是自述，須由獨立審查核對實際執行及斷言，不可用領域觀察取代執行證據。
這些仍是自述，須獨立核對。單檔上限 4 MiB。舊版 guard 允許程式碼圍欄前有 0–3 個
空格；有標記的文件要求起始圍欄從行首開始，不得縮排。

### 既有行為的純特性測試

只有測試或 fixture 的變更、且行為在指定 Git base 已存在時，才能在有標記的任務
加入 `- Test evidence: characterization`。行為變更、混合測試與實作的任務、以及
已連結規則情境的任務仍須實際 RED/GREEN。無標記的舊計畫沿用原格式。

在 `Write paths` 列出該任務專用的確切測試或 fixture 檔，並在 manifest 標記為
`present`。`planning` 不需 manifest 即檢查專屬路徑，拒絕相同或有上下層關係的宣告，
並列出兩方路徑、任務 ID 及負責人。後續 Git guard 階段也檢查 manifest 的涵蓋範圍
與檔案存在狀態。若同一 candidate 有不同類型的任務，manifest 每個路徑都須對應任務，
行為變更另設 RED/GREEN 任務。使用相同指令及相同測試與 fixture，分別對 Git base
及 candidate 的實作執行，兩次都須通過。任務記錄用 `characterization` 代替 `red`、
`green`，其中 `base` 是解析後的 Git commit，`baseline` 與 `candidate` 各填通過
的 `command`、`outcome: passed` 與 `execution`（舊記錄可沿用 `details`）。`review.characterization_tasks` 須列出
全部且僅列出這類任務 ID。完整 JSON 範例見[英文 README](README.md#pure-characterization)。

審查者在給予 `pass` 前，須查核完整差異、僅限測試的範圍、既有行為不變及兩次結果。
guard 只驗證記錄、宣告路徑及版本身分，不會執行測試或判定程式是否只是測試。

明確對應實際可用 skill 名稱，例如 `brainstorming` 或
`superpowers:brainstorming`，並記錄實際呼叫。subagent 模式需授權；inline 模式
仍須 TDD 與審查。發現 skill 不代表已載入或執行。commit、建立工作區、安裝、
archive、release、PR、push、merge 均須獨立授權；archive 不等於人工驗收或發布。
未經 owner 批准，選用檢查不能替代必要驗收。

## 以任務微契約規劃

在規劃階段拆解、審視及細化任務。每個任務只交付一項可獨立驗證的成果，支援步驟
留在同一任務。`tasks.md` 仍是正式清單。保留穩定 ID 及已有證據的進度；拆出的新工作
使用新 ID，更新兩份文件中受影響的引用，再重新驗證。不另建逐任務檔案或追蹤表。

新計畫與任務清單均須在首個任務或核取方塊前保留一行可見且無縮排的
`Bridge task contract: 2`。依模板填寫每個 `## Task X.Y` 或
`## Task X.Y: 標題` 下的頂層欄位：

- `Outcome`、`Owner/resolver`、`Acceptance`、`Stop`、`Resume` 須填具體內容：成果、
  負責交付或解決尚未定案事項的人、驗收整項成果的檢查、停止及恢復條件。
- `Inputs` 列出任務圖以外的必要輸入，沒有則寫 `none`。
- `Depends on` 列出前置任務 ID，沒有則寫 `none`。每個前置任務須有一行
  `Needs: ID => output-id`，識別碼須和該任務的 `Produces` 完全一致。沒有前置任務
  時只寫一行 `Needs: none`。`Produces` 定義一個交付物識別碼，實際內容由 `Outcome` 說明。
- `Write paths`、`Exclusions`、`Shared resources` 以逗號分隔，沒有則寫 `none`。
  路徑須為精確的 repository 相對路徑，各段只用英文字母、數字及 `. _ @ + -`；不接受
  絕對路徑、跳脫目錄或萬用字元。`Exclusions` 限制該任務的寫入範圍。資源及交付物
  識別碼以 ASCII 字母或數字開頭，其餘也可用 `_ . : -`。每個路徑或識別碼最多 1,024 字元。
- 每個有效需求均有 `Trace: REQ-id => DEC-id`，每個移除或改名均有
  `Trace: DELTA-id => DEC-id`。依[規格模板](templates/spec.md)使用穩定 ID，
  非實質需求也須追溯至任務；純移除或改名不得捏造有效需求。
- `Profiles` 依 executor、reviewer、QA 順序列出三個鍵；偏好不是實際模型身分。
  以 `Check` 宣告一個或多個唯一明確測試目標，並宣告 `Semantic review: independent`。
  審查者查核決策、任務成果及對照案例，不只比對 ID。

程式碼圍欄中的範例與 HTML 註解不算欄位內容。有標記的文件不接受原始 HTML 區塊；
HTML 註解與行內程式碼的起訖符號必須在同一行。多行範例或 HTML 註解起訖符號的示例
請使用程式碼圍欄，且起始圍欄必須從行首開始，不得縮排。在註解與圍欄外，有標記的文件不接受
以反斜線跳脫這些符號，也不接受把它們放在行內程式碼中或同一行未配對的反引號後。
有標記的計畫中，每個任務微契約欄位須使用不縮排的 `-`；欄位名稱周圍的空格或 tab 不會
改變欄位的識別。
`tasks.md` 只接受頂層的 `- [ ] X.Y 說明` 格式及支援的勾選狀態，不接受其他清單符號
或巢狀任務核取方塊。可並列 `- [Design](design.md)`、`- [Design](design.md "Design notes")` 或 `- [Design][notes]` 等文件連結；連結不會建立任務。請為 `notes` 提供 Markdown 參照定義；檢查器不解析連結目的地。空白欄位、`TBD` 等占位符及互相矛盾的宣告也會被拒絕。
交付新計畫前及每次細化後執行 Bridge planning。受管變更另執行
`openspec validate <change-id> --strict`；原生差異規格驗證與 Bridge 結構驗證互不替代。

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' planning --change '<change-dir>' --require-skills --require-coverage
```

未啟用規則契約時，契約 2 仍檢查需求與差異規格的追溯及 plan、tasks；不需 candidate manifest。
若規格使用 `Rule reference`，或 coverage 指定 inventory 外由 guard 綁定的正式輸入，必須指定所屬 Git 根目錄：

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' planning --repo '<repo>' --change '<change-dir>' --require-skills --require-coverage
```

既有 marked pre-2.1 計畫若未要求 coverage，省略 `--require-coverage`；不要隱含遷移，
也不要在必要宣告缺失或無效時退回舊版。`project --phase planning` 須沿用成功 planning
收據相同的 `--repo` 與適用旗標，並提供當前 snapshot 及已確認的 holds。

CLI 參數以實際套件的 `scripts/bridge_guard.py --help` 為準。
`planning` 要求支援的任務契約標記；歷史契約 1、無標記的舊版及新契約 2 不可混用。
未知或重複標記在任何讀取此契約的指令中均會失敗。`preflight`、
`candidate`、`verify` 也會依 `tasks.md` 檢查有標記的計畫；candidate 摘要仍綁定原始
位元組。對有標記的計畫，`verify` 要求報告區段必須可見，且不接受一般 Markdown
清單項目（含巢狀項目）上的未完成核取方塊。未標記的舊計畫保有既有檢查及投影行為，
不自動遷移。通過結構檢查不代表
輸入已存在、資源宣告完整或計畫已獲批准。

若兩種解讀會改變結果、權限或驗收條件，由代理在既有需求啟用規則契約。只改措辭而不改效果時，無須宣告。區分來源所顯示的現況、誰有權決定，以及決定的預期結果；全新行為不必虛構現況。列出預期結果及一個條件相近、結果卻必須不同的案例。
保留 REMOVED 的 Reason/Migration 及 RENAMED 的 FROM/TO；只改名不新增規則。移除或跨能力變更若改變其他能力的結果，應在仍存續的對應需求描述新結果，並引用共用決策。

- 在 `### Requirement:` 下以獨立純文字行寫 `Rule: BR-LIMIT` 與 `Decision: approved`（或 `proposed`、`blocked`）；實質需求中的每個可見 `#### Scenario:` 都必須恰有一行獨立、唯一的 `Scenario ID: AC-OVER`，包括邊界案例與引用規則的需求中的情境。沒有規則或情境中繼資料的需求中，`Decision: keep the existing copy` 等一般文字不會啟用契約。`approved`、`proposed`、`blocked` 是保留值，若直接填為 `Decision` 的值就必須有 `Rule`。共用規則改用 `Rule reference: BR-LIMIT => policies/limits.md#limit`，不重複定義。目標必須是同一 repository 內、變更目錄外的一般 Markdown 檔；其中 `### Requirement: Limit {#limit}` 須直接定義同一規則及決策。guard 將引用檔的位元組納入 candidate 摘要；一般引文或網址只交代出處，不會自動解析，也不能證明實作結果。
  若同一變更也修改定義規則的能力，請在 `specs/<capability>/spec.md` 的 `## MODIFIED Requirements` 下寫出完整需求。其他能力仍引用有錨點的基準規格，例如 `Rule reference: BR-LIMIT => openspec/specs/<capability>/spec.md#limit`。
  只有基準規格的能力路徑、去除首尾空白後區分大小寫的完整需求標題（含 `{#limit}`）及 BR ID 都相同時，guard 才使用修改後的決策與情境，並仍將兩份檔案納入 candidate 摘要。保留 OpenSpec 歸檔要求的情境名稱，或走其移除流程；guard 檢查有效規則的情境 ID 和覆蓋，不保證 OpenSpec 能套用差異規格。
- 在 `plan.md` 的任務標記旁加上 `Bridge rule contract: 1`。只在受規則影響的任務內，以純文字逐對寫 `Rule scenario: BR-LIMIT => AC-OVER`，並寫一行 `Rule readiness: ready` 或 `Rule readiness: blocked`；涵蓋所有本地宣告的規則情境。共用缺口只記一次，註明解決人、受影響 ID 與恢復條件。規則仍為 proposed 或 blocked 時，其任務必須標為 blocked 且不得勾選完成；任何狀態都不授予執行權。
- 審查時問：結果互斥的兩種實作能否同時通過這些情境？實作者是否必須自行制定政策？任一為是，就先細化受影響的決策或情境。每對規則及情境以 TDD 測試已決定的結果，在同一 candidate 記錄實際 RED/GREEN；於 `evidence.json` 的對應任務加上 `"rule_scenarios":[{"rule":"BR-LIMIT","scenario":"AC-OVER","proof":"policy_test"}]`，每對一筆。只描述既有行為的測試不足以證明政策。

派工前使用下述合格投影：選擇批次前納入 guard 的 `rule_blocked_tasks`、已確認的決策 holds 及其所有後續相依任務。局部規則阻擋可通過規劃檢查，但不能通過最終驗證；實際輸入、保留與授權仍須獨立核對。

執行階段只使用並複核已批准的計畫。若缺少必要輸入、關鍵決策或範圍，只將受影響的
工作批次退回規劃細化；獨立就緒、無衝突且已獲授權的工作仍可進行。不得略過失敗
的檢查。檢查與投影皆不取代 Superpowers 或原生協作機制。

## 合格的涵蓋範圍與投影

凍結前，若 inventory 涵蓋 retrospective 路徑，須規劃其 exclusion 與 disposition；
請依[前置檢查與驗證](#前置檢查與驗證)執行 Verify → retrospective → 再次 Verify，並遵循適用條件。

新的 coverage-aware 計畫須依[計畫模板](templates/plan.md)加入可見的 `## Candidate coverage`
區段及 version-1 JSON。每個 slice 宣告穩定任務 ID、明確 inventory 邊界、必要唯讀輸入、
確切輸出與有理由的排除；必要時依模板提供 owner 證據綁定的 dispositions。盤點與讀取不授予寫入權。
guard 在宣告邊界內核對 base、HEAD、index 及工作樹，不能證明邊界外完整。正確宣告的未來新增或刪除
可在 preflight 為 `planned`；candidate 與 Verify 必須 `complete`。已知遺漏為 `incomplete`；
owner、盤點或漂移未釐清為 `indeterminate`，仍保留已知遺漏。Verify 綁定 candidate 與外部提供的
證據，不會執行測試或認證審查者。

spec 搜尋最多訪問 8,192 個項目（含未選取的同層項目）、深度 32，最多 512 個 spec、合計 32 MiB；
每個 artifact 最多 4 MiB。超限或輸入不穩定即停止，不能當作不存在。guard 已綁定的正式輸入不必在
manifest 重複宣告。characterization 的任務 ID、owner 與專屬測試／fixture 寫入路徑是不同事實；
必要唯讀輸入不變成寫入。characterization 不能替代行為 RED/GREEN 或已連結的規則證據。

先執行對應 guard 階段，新計畫用兩個旗標；Apply 使用含明確 repo、base、change 的
`preflight`。成功的 marked `planning` 或 `preflight` 回傳 snapshot ID；決策 owner 須針對相同
change、階段及 snapshot 核對所有 holds。以下使用解析後的 bundle，替換真實路徑與 ID：

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' project --phase preflight --repo '<repo>' --base '<base>' --change '<change-dir>' --require-skills --require-coverage --snapshot '<snapshot-id>' --holds-for '<snapshot-id>' --hold '<task-id>' --format ascii
```

只有 owner 確認集合為空才可不傳 `--hold`。確認缺失、未解決、過期或不相符時，不得提供可用批次；
不得以新 ID 包裝舊決策。planning 收據用 `--phase planning` 及相同階段的輸入。`mermaid` 與 `json`
呈現相同投影。guard 階段會重新執行；snapshot 過期、preflight 失敗或輸入無效都會停止整條路徑。
投影先排除規則阻擋、holds 與其後續任務，再選擇批次；保留 `[~]` 宣告，不修改 DAG 邊。
批次僅供參考，不代表授權或驗收。

Apply 只有在未標記的舊計畫、未要求 2.1，且 preflight 成功明確回報 `projection_mode=legacy_unqualified`，
才可使用下方歷史 `task_dag.py` 視圖；它沒有合格 snapshot 或可用 Apply 批次。coverage 缺失、
新宣告無效或版本不支援，以及合格投影失敗均不得退回舊版。此 fork 是 producer；外部 consumer 的
修改與已安裝 pin 的驗證是獨立工作，本指引不表示其已完成。

## 任務相依性投影

多任務工作預設顯示 ASCII 相依圖、任務表及下一批工作。獨立 DAG 也可檢視支援的 marked 計畫，
但僅是不含當前 guard 與已確認 holds 的未合格診斷，不是 Apply fallback 或可用的合格批次；
以下指令也可用於明確未合格的舊版 Apply 視圖，並可輸出 Mermaid：

```sh
python3 -B '<bundle>/scripts/task_dag.py' --change '<change-dir>'
python3 -B '<bundle>/scripts/task_dag.py' --change '<change-dir>' --format mermaid
```

恢復時依目前計畫及清單重算；相依性、勾選狀態或下一批有變動才再次顯示。舊計畫
缺少可見的 `Depends on` 表示未知，不等於 `none`；HTML 註解內的宣告不算。舊版 DAG 也讀取最多縮排三格且附有說明的任務核取方塊；有標記的計畫仍要求頂層任務核取方塊。舊版 `Next front` 顯示所有相依性已滿足的
待辦 ID，不判斷資源衝突。`[x]` 不代表驗收；`[~]` 不證明正在執行，也不會滿足後續相依性。

合格的有標記計畫以 `Dependency ready` 列出相依性已滿足的任務；`Declared conflicts`
另外列出重疊的寫入路徑（含已宣告的上層路徑與其下層路徑）及相同資源識別碼，
不把衝突轉成相依邊。`Next front` 排除已確認的 holds、規則阻擋與其後續任務，
保留所有 `[~]` 任務宣告的路徑及資源，再依 ID 數字順序選入沒有碰到保留項或已選項的就緒任務。Mermaid 以註解呈現相同結果。
這批工作只對已宣告的衝突做投影，不能證明安全、授權或驗收；派工前仍須核對計畫、
實際輸入、資源及授權。工具不寫檔，只讀每檔最多 4 MiB 的一般 UTF-8 檔案，不接受
符號連結及特殊檔案。

## 從 v1 遷移

v2 改變驗證格式並加入 guard。保留既有 consumer 文件與歷史，不自動覆寫或刪除。
取得 owner 授權後更新 bundle，將進行中 change 的 task ID、plan 證據與驗證遷移至
v2 格式，再重新執行 preflight。舊的空白或缺少 FAIL 勾選不能視為 PASS。安裝與
升級不由本指引授權。
舊版 v2 的字串清單與 result 格式須遷移為上述狀態物件與 outcome 欄位。
