# Portable Bridge 採用與診斷

[English](guide.md) · [繁體中文](guide.zh-TW.md) · [Repository](../../README.zh-TW.md)

## 選擇要安裝的元件

| 路徑 | 元件 | 無法證明的事項 |
| --- | --- | --- |
| 只用 bundle | OpenSpec 與完整的 [`superpowers-bridge/` bundle](../../superpowers-bridge/README.zh-TW.md#獨立-bundle)，Superpowers skills 另行取得。 | Skill 呼叫、工作流程強制執行或 host adapter 合格。 |
| Portable 查詢 | 原生受管流程使用上述元件，另選用同一版本中包含 `bin/bridge` 與 `bridge/` 的原始碼（Python 3.12）。獨立文件也可不透過 OpenSpec 診斷。 | Host 整合或授權；`bin/bridge` 不是安裝管理工具。 |
| Host 整合 | 僅使用已另行審查且在實際主機／版本取得能力證明的 adapter。 | 其他主機或未觀察操作的支援。上游外掛、工具 ID 或測試 fixture 不代表 adapter 合格。 |

OpenSpec 管理已登錄的變更與文件；Superpowers 提供方法；Bridge 檢查宣告的結構、身分
與證據；真正的權限、協作與 skill 載入由 host 管理。此為本地候選。選用查詢不須安裝至
正式使用的 harness；不要只複製 `bin/bridge`，也不要為宣稱相容而修改使用中的 host。

## 安裝與實際生效的設定

1. **OpenSpec。** [審閱版本的 OpenSpec 2.4.1 README](https://github.com/Fission-AI/OpenSpec/blob/288182470c89874d098609396b98ce129ff4d4ab/README.md)
   提供[官方獨立安裝指引](https://openspec.dev/docs/installation)；`openspec install` 用於升級
   獨立安裝。上游也列有 `npm install -g @fission-ai/openspec@latest`（Node ≥22.20.0）及
   `brew install openspec`／`brew upgrade openspec`。這是管理工具的用法，不是要求追最新版本。
   保留原管理工具與已批准的 pins，使用 `openspec --version` 核對實際執行檔。
   新專案須先獲准才執行 `openspec init`；既有專案先檢視進行中變更及生成的 skills。
2. **Bundle。** 依[獨立 bundle 說明](../../superpowers-bridge/README.zh-TW.md#獨立-bundle)
   複製一份完整已批准版本，可選擇在專案 `openspec/config.yaml` 設
   `schema: superpowers-bridge`，保留其他設定。Linux 上 OpenSpec 2.4.2 的使用者 bundle
   位於 `${XDG_DATA_HOME:-$HOME/.local/share}/openspec/schemas/superpowers-bridge/`；
   `~/.config/openspec/bridge-skills.tsv` 是獨立的 skill 登錄檔。
   已獲准建立的新變更也可在支援的原生命令
   以 `--schema superpowers-bridge` 個別選擇。勿改寫既有變更中繼資料來通過檢查。
   **名稱**優先順序為明確選擇 → 變更中繼資料 → 專案預設 → 引擎預設。
   **同名來源目錄**另有優先順序：專案優先於使用者目錄，最後用內建 package。
   兩者都須檢查。Host 偏好與 schema 選擇不同：請使用目標 host 實際支援的
   profile／執行期設定；設計範例與專案欄位不會安裝 adapter、覆寫拒絕或證明模型可用。
3. **Superpowers。** 只使用目標 host 與範圍適用的原生方法。見
   [固定版本 Superpowers v7.1.0 安裝說明](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/README.md#installation)
   及[固定版本 OpenCode 安裝指引](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/.opencode/INSTALL.md)。
   這些是上游安裝程序，不是 Bridge 在本地通過資格檢查。

| Host | 上游安裝方法 |
| --- | --- |
| Claude Code | `/plugin install superpowers@claude-plugins-official` |
| Codex CLI／App | CLI：`/plugins`，搜尋 `superpowers` 後選 **Install Plugin**。App：使用 **Plugins**。 |
| Antigravity（AGY） | `agy plugin install https://github.com/obra/superpowers`（同一指令也是原生升級方法；已固定版本時不可直接執行）。 |
| Hermes | `hermes plugins install obra/superpowers --enable`，再重新啟動。 |
| OpenCode | 將 `superpowers@git+https://github.com/obra/superpowers.git#v7.1.0` 加入 V1 的 `plugin` 或 V2 ≥2.0.4 的 `plugins` 陣列，保留現有項目，再重新啟動。V2 須檢查提供服務的程序及其外掛鎖定資料與快取，不能只看 client 設定。 |
| Pi | `pi install git:github.com/obra/superpowers` 只適用 Pi，不代表 OmO/Senpi 或 DSH 支援。 |
| OmO/Senpi、DSH、其他未驗證 host | 此處沒有已查證可直接使用的 Superpowers 安裝指引，不得套用 Pi 方法。OpenSpec 的 `dsh`、`pi`、`oh-my-pi` 是 OpenSpec 目標 ID，並非 Superpowers 支援證據。 |

在實際 session 核對適當角色是否原生發現**且呼叫**所需 skill；若壓縮遺失啟動脈絡，
請開新 session。比對執行中模型／variant 與要求的 profile，如實記錄替代或未知，勿猜測。
[Skill 登錄契約](../../superpowers-bridge/README.zh-TW.md#技能契約22)核對固定版本的角色文件，
不證明原生使用。Skill、角色偏好及證據來源均不授權執行。

## 診斷實際解析結果

Doctor 只接收**正規化觀察**，不接收檔案、shell 指令、原始日誌或授權；不查詢檔案系統或
原生 CLI，也不能辨認誰取得證據。來源須獨立確認。僅採集獲准且已去除敏感資訊的中繼資料，
勿包括憑證、session 匯出或不必要的私密路徑；owner 與觀察標籤使用不含敏感資訊的代號。
原生探索可能修改快取：維護者觀察到 OpenSpec 2.4.2 的 `schema which` 在新隔離 HOME
建立五個 binary-schema 快取檔。請在獲准的 consumer 另行採集，或使用搜尋順序與 pins
相同的暫用環境。暫用環境的觀察不是正式安裝的證明。

### 採集與正規化

1. 從預定使用的執行檔取得 `openspec --version`（`cli_version`）。只讀取實際曾用的明確
   選項、該變更 `.openspec.yaml`、專案 `openspec/config.yaml` 與該 CLI 版已觀察的引擎預設，
   分別填入 `explicit`、`change`、`project`、`engine`。確定不存在才填 `null`，
   未知則省略。`project_root` 填探索出的根目錄，確定不是專案則填 `null`。
   不得用 `init` 補診斷缺口。
2. 既有變更記錄 `openspec status --change <id> --json`：`root.path` 是原生根目錄，
   `changeRoot` 與 `schemaName` 是變更身分，`artifactPaths[id].existingOutputPaths`
   是觀察到的產物路徑（必要時用變更目錄轉成絕對路徑）。安裝輸入只保留
   `status: {schemaName, changeRoot}`；不要以 `planningHome.defaultSchema` 代替。
   只有狀態能將中繼資料綁定到探索所得專案中的指定變更時，才採用該資料。
   只查專案而不查變更時，request 的 `change`、`installation.change` 與
   `installation.status` 都填 `null`。
3. 對預期名稱執行 `openspec schema which <name> --json`、
   `openspec schema validate <name> --json`。原生 `path` 都是 **bundle 目錄**；
   對各自解析結果附加 `schema.yaml`，用探索當下及驗證當下的實際位元組算 SHA-256。
   `which` 填 `{name,path,sha256,source}`，`source` 用實際的 `project`、`user` 或
   `package`；未確認時省略。`validate` 填 `{name,path,sha256,passed}`，以 `valid`
   與觀察的命令結果正規化。將勝出來源和 `shadows` 轉成 `candidates` 的來源／絕對
   `<schema-name>/schema.yaml` 路徑對；原生輸出不清楚就在獲准的採集環境查核來源。
   已知根目錄時，每筆勝出或候選觀察的正規化路徑恰為
   `<root>/openspec/schemas/<schema-name>/schema.yaml` 才能標為 `project`，反之亦然；
   不因另一項觀察缺少而略過。確認沒有專案時排除 `project`，省略根目錄則表示位置未驗證。
   不在該位置的路徑無法區分 `user` 或 `package`；應使用實際觀察，不可從目錄名稱推測。
   候選來源未知時省略；空陣列表示已檢查卻沒有來源，與已觀察到勝出來源矛盾。
   正常跨層遮蔽不等於來源或路徑
   重複。狀態的名稱、解析來源、路徑或摘要不同即停止，排除差異後重採資料。
   不能改驗另一個 schema 再稱為同一結果。
4. Bridge bundle 再觀察 `{name,path,sha256}`，另由 `VERSION` 取得 `version`、
   `schema.yaml` 取得 `schema_version`（字串）、`source-versions.json` 取得
   `review_pins`（`openspec`、`superpowers`），並從已獨立比對的完整目錄或版本取得
   `pin`（40 或 64 位小寫十六進位）。整份安裝應與已審查的不變參考比對。
   版本字串與 review pin 不是位元組檢查或執行檔版本。若 bundle 身分、版本、review pin
   或不變 pin 有任何未知，請省略整個 `bundle` 物件或填 `null`，不得提供不完整物件或
   編造資料。Schema 驗證仍可單獨回報，但 bundle 來源證據不齊不能證明受管整合。

### 不安裝即可重現查詢

在原始碼 repository 執行下列虛構範例，驗證優先順序及結果對照，不會讀取 fixture
路徑，也不代表你的主機。`decision: ok` 只代表查詢完成；個別結果可能通過、未知、不符或受阻。
缺少證據不能視為通過。

```sh
./bin/bridge --format json <<'JSON'
{
  "version": 1, "operation": "doctor", "change": null, "scope": "diagnosis", "snapshot": null,
  "inputs": {"mode": "standalone", "installation": {
    "project_root": "/fixture/project", "explicit": null, "change": null,
    "project": "superpowers-bridge", "engine": "spec-driven", "status": null, "cli_version": "2.4.2",
    "which": {"name": "superpowers-bridge", "source": "user", "path": "/fixture/user/superpowers-bridge/schema.yaml",
              "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
    "validate": {"name": "superpowers-bridge", "path": "/fixture/user/superpowers-bridge/schema.yaml",
                 "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "passed": true},
    "candidates": [{"source": "user", "path": "/fixture/user/superpowers-bridge/schema.yaml"}],
    "bundle": {"name": "superpowers-bridge", "path": "/fixture/user/superpowers-bridge/schema.yaml",
               "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
               "version": "2.2.0", "schema_version": "2", "pin": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
               "review_pins": {"openspec": "2.4.1", "superpowers": "v7.1.0"}}
  }}
}
JSON
```

預期 `installation.selection_source: project`、`schema_source: user`、
`schema_validation: pass`、`structural: unknown`、`integration: unavailable`、
`adapter_qualification: not-assessed` 以及 `execution_authorized: false`。
等效原生 fixture 使用發行版 `bridge.doctor.handle_doctor`，呼叫
`bridge.cli.dispatch(raw, handlers={"doctor": handle_doctor})`。
不接受專案自訂命令或權限欄位。

### 加入規劃觀察

- **獨立／匯入。** 文件來源用 `mode: standalone`，未完成重驗證的移轉用 `mode: import`。
  提供 `artifacts: {owner, task_source, editable_sources}`，用絕對路徑列出唯一正式
  任務清單及所有仍可編輯的替代來源。結構通過與 planned coverage 都要求 owner 已知，
  且探索到的唯一可編輯清單與 `task_source` 相符。使用實際解析 guard 的
  `planning --change <dir> --require-skills --require-coverage`，契約要求時加 `--repo`。
  `structure` 填 `task_source`、`snapshot`（guard 的 `projection_snapshot.id`，也填到
  request 的 `snapshot`）、`input_sha256`、`current_input_sha256`。驗證與回讀各以同一
  排序方式對完全相同的檢查集合（包含已綁定參考的路徑與位元組）產生 SHA-256 摘要；
  目錄移動或輸入改變須取得新 snapshot。`marked`、`require_skills`、`require_coverage`
  取自成功的呼叫與收據；`task`、`skill`、`rule` 用觀察的 `pass`、`fail` 或 `unknown`
  （無適用規則才用 `rule: not-applicable`），`coverage` 依回傳狀態。唯有綁定目前輸入且
  通過的 planning 收據能證明 `planned`；不可將 planning 結果填為 `complete`。結構通過不代表原生
  整合。匯入仍是 pending，直到另獲移轉授權、核對進度及參考、撤下舊可編輯來源，並以
  新受管身分重新探索目的地。
- **受管。** 用 `mode: openspec-managed`，以 `managed` 代替 `artifacts`，保留
  `installation` 和 `structure`。確切欄位見[受管 fixture](../../tests/test_doctor.py)。
  `before`、`after` 各自提供不同的 `observation_id`、`binding`（原生根目錄、變更
  ID／目錄、schema 名稱與來源、bundle 目錄及版本、schema 版本、不變 pin、owner、
  產出路徑及唯一 `task_index`）、`editable_indexes`、`reference`（獨立批准的路徑、
  版本及 pin）。`listed_change_ids` 取自 `openspec list --json`。從狀態正規化 `native`：根目錄、
  變更路徑、schema、`apply_requires`、各 artifact ID 的狀態及 `is_planning_complete`。
  參考計畫階段驗證 `plan` 與五個前置文件完成。`native_status.isPlanningComplete` 保留原生
  旗標；`native_artifacts` 另回報實際觀察的各文件狀態（例如觀察到的 `"verify": "ready"`）。
  就緒不代表完成或授權。
- `strict`（`openspec validate <id> --strict`）與 `bridge`（上述 marked planning）
  各自綁定**該次觀察的身分**及輸入摘要。包含 `validator`（`openspec-validate`
  或 `bridge-planning`）、`passed` 及適用的 strict 或 marked／require 旗標。
  `plan` 與 `fresh_read` 分別採集 `{input_sha256,snapshot,change_id,rules,holds}`；
  `rules`、`holds` 是當前 ID 陣列。路徑、參考、摘要或 holds 改變時重採。
  Coverage planned 不等於 complete。指定變更與兩次計畫觀察須指向同一未變動的受管
  身分及唯一可編輯任務清單；不能以獨立文件補足受管身分。缺少原生狀態或嚴格驗證時，
  即使 Bridge 收據結構有效，整合也不能通過。重複同一筆觀察不能當作獨立回讀。

診斷只判斷所供觀察是否一致，不驗證採集者或 adapter 是否執行任何操作。
結構、整合、涵蓋與執行授權分開；未知結果不能支撐該項主張。不支援或格式錯誤
的輸入會回傳帶欄位診斷的否定 envelope。

## 規劃至驗證的流程

依實際解析的[規劃與涵蓋說明](../../superpowers-bridge/README.zh-TW.md#以任務微契約規劃)。
新工作在 `tasks.md` 與 `plan.md` 均用 `Bridge task contract: 2`，
plan 含 `Bridge skill contract: 1`，有實質規則才用 `Bridge rule contract: 1`。
追溯每個有效需求及原生移除／改名，記錄有序 profiles、明確 `Check`、
`Semantic review: independent`，只留一份可編輯任務清單。planning、projection、
preflight、candidate、verify 均用 `--require-skills --require-coverage`。
歷史契約及其適用旗標各自保留，失敗不可降級。新近授權與前置檢查不同於規劃，
必須尊重 owner 確認的 holds 及保留。獨立審查同一 candidate、證明必要檢查後：
先 Verify，再寫 retrospective，最後對同一 candidate 及 verdict 再 Verify。
探索、兩份相符收據或單一工具輸出不能證明呼叫、獨立性、人工驗收或執行權限。

## 升級、回復、排障與移除

- 記錄可用組合：執行檔路徑／版本與管理工具、bundle 目錄的版本身分與選擇、
  host 外掛版本／設定、生成的 OpenSpec skills。備份受影響的設定及文件參考前，
  須對該次備份及其目的地另獲明確批准。
  分開依 owner 批准的範圍升級；支援時以 `openspec update --dry-run --json` 預覽
  生成變動，事後重比原生解析與驗證。`openspec update` 更新 skills，不更新執行檔。
  必要時重啟實際 host，重查目標登錄 pins 與原生呼叫，勿沿用舊資格結論。
- 來源或版本不符：先比較 `status`、`which`、`validate`、位元組與遮蔽來源，再考慮變動。
  升級失敗，回復須事先另獲明確批准；用原管理工具復原執行檔／外掛 pins，
  並從已批准的備份還原完整 bundle 與設定，不可混用不同版本的檔案。
  重做探索、適用的兩種驗證與 owner holds 確認。
  檢查不可用即未驗證；不要強制升級、清除無關快取、新建第二份可編輯計畫，
  或只因同名而替換參考 guard。
- 移除前找出所有變更及專案的引用。另獲授權後還原原選擇或只移除採用項目，撤下指定
  專案／使用者 bundle 並確認實際備援。進行中變更保留其已解析 bundle，直到有意識完成遷移。
  移除 Superpowers 或 OpenSpec 時沿用原 host／管理工具的正式卸載方法，或核准還原
  外掛／設定項目；必要時重啟，確認已卸載且其他元件不受影響。原始碼版選用 CLI 沒有
  需要清除的 host 安裝狀態。保留變更文件、已接受規格、其他外掛及設定；
  備份副本僅依已批准的範圍與保留條件保存。
