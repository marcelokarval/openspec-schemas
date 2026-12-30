# CLAUDE.md

> 給 Claude Code 在這個 repo 工作時的脈絡指引。維持繁體中文書寫。
>
> 關於這個 repo「是什麼、為什麼存在、有哪些 bridges」 → 看 [README.md](./README.md)(英文)或 [README.zh-TW.md](./README.zh-TW.md)(繁中)。
> 本檔聚焦 Claude 在這個 repo 工作時需要知道的**慣例與紅旗**。

---

## 結構約定

```
openspec-schemas/                     ← 本 repo
├── README.md                         ← 英文,GitHub 預設 render
├── README.zh-TW.md                   ← 繁中,有切換連結
├── CLAUDE.md                         ← 你正在讀的(繁中,給 Claude 看)
├── LICENSE                           ← MIT
├── .gitignore
├── .github/workflows/
│   ├── validate-schemas.yml          ← CI 對每個 bridge 跑 openspec schema validate
│   └── version-check.yml             ← 每週驗證 upstream OpenSpec / Superpowers,落後就開 issue
├── openspec/                         ← 本 repo 作為消費者，以 superpowers-bridge 管理變更
│   ├── config.yaml                   ← 專案預設 schema；另核對變更實際解析的版本
│   ├── changes/portable-bridge/       ← 提案、規格差異、唯一的 tasks.md 與 plan.md
│   └── specs/                        ← 已接受的基準規格，不提前同步
├── docs/
│   ├── roadmap.md / .zh-TW.md        ← 公開 roadmap
│   └── superpowers/
│       ├── specs/                    ← 歷史與獨立設計，不是 OpenSpec 變更
│       └── plans/                    ← 歷史與獨立計畫，不得複製受管變更進度
└── superpowers-bridge/                ← 第一個 bridge,自包式 schema bundle
    ├── README.md / .zh-TW.md         ← 完整 bridge 文件(含 install + integration runbook)
    ├── schema.yaml                   ← OpenSpec 讀的 schema 定義
    └── templates/                    ← artifact 模板
        ├── brainstorm.md
        ├── proposal.md
        ├── design.md
        ├── spec.md
        ├── tasks.md
        ├── plan.md
        ├── verify.md
        └── retrospective.md
```

未來新增 bridge:在 repo 根加一個 `<new-bridge>/` 子目錄,內含與 `superpowers-bridge/` 相同結構。CI matrix 在 `.github/workflows/validate-schemas.yml` 的 `matrix.bridge` 加一行即可。

本 repo 同時是生產者與消費者。請依 [變更設計](./openspec/changes/portable-bridge/design.md)
核對參考 bundle 與 OpenSpec 解析的變更路徑；不得讓開發中的 guard 自行核准變更。
規劃完成不等於授權執行。

一般安裝、升級、移除與診斷見[採用指引](./docs/bridge/guide.zh-TW.md)；
只安裝 bundle 時，依[套件內說明](./superpowers-bridge/README.zh-TW.md#獨立-bundle)，
不需要 portable CLI 或 adapter。新候選使用 `tasks.md` 與 `plan.md` 中一致的
`Bridge task contract: 2`、plan 的 `Bridge skill contract: 1`，以及有實質規則時
的 `Bridge rule contract: 1`。執行 guard 時使用 `--require-skills --require-coverage`；
不替既有參考版本或歷史計畫補標記。獨立審查同一 candidate 的實際證據後，
先 Verify，寫 retrospective，再對同一 candidate Verify；唯讀診斷不授權執行。

## 命名約定

- **Repo / 目錄 / schema name**:lowercase + hyphen + 對的單複數
  - repo:`openspec-schemas`(複數,可長多個 bridge)
  - bridge dir / schema name:`superpowers-bridge`(單數)
  - 不用 PascalCase(雖然 OpenSpec 自身 repo 用 `OpenSpec`,但他們的 CLI / npm package 都是 lowercase,我們對齊功能性命名)
- **Locale 編碼**:用 `zh-TW`(繁中)、`zh-CN`(簡中);避免裸寫 `zh`

## 雙語策略

| 檔案類型 | 語言 |
|---------|------|
| 入口 `README.md` | 英文 canonical + `README.zh-TW.md` 翻譯 + 頂端切換連結 |
| `CLAUDE.md`(這份) | 繁中(給維護者 + Claude;國際讀者從 README 入口進來) |
| `docs/roadmap.md` | 英文 canonical + `.zh-TW.md` 翻譯 + 切換連結 |
| `superpowers-bridge/README.md` | 英文 canonical + `.zh-TW.md` 翻譯 + 切換連結 |
| `schema.yaml`、`templates/*.md` | 英文(機器讀 + 國際讀者) |
| Commit message | 英文(國際慣例) |
| Code comment | 英文 |

**翻譯同步原則**:英文 canonical,翻譯版可能滯後。修改英文版時若 schema / 工作流發生實質變動,要同步更新繁中版。小改動允許先英文後繁中。

## Schema 修改流程

1. 編輯 `<bridge>/schema.yaml` 或 `<bridge>/templates/*.md`
2. 本地驗證:
   ```bash
   mkdir -p /tmp/test-project/openspec/schemas
   cp -R <bridge>/ /tmp/test-project/openspec/schemas/
   cd /tmp/test-project
   openspec schema validate <bridge-name>
   openspec schemas
   ```
3. 時序或行為更動時同步更新 bridge 英文與繁中 README；verify 與 retrospective 的 graph 依賴不代表實際完成順序。
4. Commit message 用英文,符合 conventional commits(`feat:`、`fix:`、`refactor:`、`chore:`、`docs:`、`ci:`)
5. push 觸發 CI

## 三個 alfred-openspec 顧慮的應對(內化記憶)

PR #970 review 提出三個顧慮,本 schema 在 v1 已具體應對。Claude 在這個 repo 修任何 schema 行為前都要記住:

| 顧慮 | 應對 |
|------|------|
| #3 主動 commit 使用者 git | **完全移除**。Step 0 改為 skill PRECHECK,只驗 skill 不動 git |
| #1 與 Superpowers 強耦合無 capability detection | 明確對應可用 skill 名稱與實際呼叫；verify / retrospective 使用明確 base、manifest 與 guard，缺失即停止。 |
| #2 verify 時序錯位(以及 retrospective 同型) | 已知限制：graph 依賴不代表實際完成順序；具體 guard 與執行順序見 [bridge README 的「前置檢查與驗證」](./superpowers-bridge/README.zh-TW.md#前置檢查與驗證)。完整修法等 OpenSpec 引擎引入 `post_apply` phase。Layer 2 evidence-based PRECHECK 是當前緩解 |

**修 schema 時的紅旗** —— 以下行為**不要做**(會反 PR #970 的應對):

- ❌ 在 instruction 寫「主動 git add / git commit」
- ❌ 拿掉某個 PRECHECK 但沒換更強的替代品
- ❌ 把 verify / retrospective 從 artifact 拉掉但沒在雙語 README 同步更新限制
- ❌ 改 schema name 但沒同步改 bridge 內所有文件 + 頂層 README 的 bridge 索引

## 相關連結

- 設計 spec:[`docs/superpowers/specs/2026-05-02-openspec-schemas-monorepo-design.md`](./docs/superpowers/specs/2026-05-02-openspec-schemas-monorepo-design.md)
- 實作 plan:[`docs/superpowers/plans/2026-05-02-phase-1-implementation.md`](./docs/superpowers/plans/2026-05-02-phase-1-implementation.md)
- PR #970 review:<https://github.com/Fission-AI/OpenSpec/pull/970>
- 既有 spec-kit superpowers bridges 參考:
  - [RbBtSn0w/spec-kit-extensions/superpowers-bridge](https://github.com/RbBtSn0w/spec-kit-extensions/tree/main/superpowers-bridge)
  - [WangX0111/superspec](https://github.com/WangX0111/superspec)
