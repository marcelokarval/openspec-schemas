# openspec-schemas

[English](./README.md) · [繁體中文](./README.zh-TW.md)

社群貢獻的 [OpenSpec](https://github.com/Fission-AI/OpenSpec) schema 集合。每個 schema 都是一個自包式 bundle —— 把它複製到你專案的 `openspec/schemas/` 目錄,然後用 `--schema <name>` 在每次 change 個別選擇。

## 本 repo 提供的 bridges

| Bridge | 用途 | 狀態 |
|--------|------|------|
| [`superpowers-bridge`](./superpowers-bridge/) | 結合 OpenSpec 文件與 [Superpowers](https://github.com/obra/superpowers) 規劃、TDD、審查及證據導向的 retrospective。 | v2 本地候選，相容性未驗證 |

## 為什麼另外開一個 repo?

[OpenSpec PR #970](https://github.com/Fission-AI/OpenSpec/pull/970) 原本提議把 `sdd-plus-superpowers` 收進 OpenSpec 內建 schema。維護者 review 後建議改成社群 repo —— 這跟 [github/spec-kit 的 community extension catalog](https://speckit-community.github.io/extensions/) 處理第三方工具整合的模式相同:讓它們待在社群層,不進 core。

好處:

- OpenSpec core 不需要跟 Superpowers 的發布節奏綁在一起
- bridge 可以獨立疊代、發版
- 其他社群 schema 之後可以以 sibling 的方式加入本 repo

## 安裝

請先閱讀[安裝、診斷與復原指引](./docs/bridge/guide.zh-TW.md)。
可只使用[自包含 OpenSpec bundle](./superpowers-bridge/README.zh-TW.md#獨立-bundle)，
不需 portable CLI；也可選用本 repository 的唯讀 CLI 診斷。
[涵蓋與投影操作說明](./superpowers-bridge/README.zh-TW.md#合格的涵蓋範圍與投影)
區分新舊計畫契約。本地候選不是正式發佈，不能證明外部 consumer 採用、adapter 合格或相容。
安裝須另行授權。

## 使用 OpenSpec 開發 Bridge

本 fork 在 `superpowers-bridge/` 開發並發佈 bundle，同時在自己的
[OpenSpec 專案](./openspec/config.yaml) 使用另行確認身分的參考版本。
處理 [portable-bridge](./openspec/changes/portable-bridge/proposal.md) 時，
請將 `openspec status --change portable-bridge --json` 和
`openspec schema which superpowers-bridge` 的結果與
[記錄的參考版本](./openspec/changes/portable-bridge/design.md) 核對。
請勿以工作目錄中的候選 guard 取代參考版本。

提議中的規格差異、`tasks.md` 與 `plan.md` 均由該變更管理。`openspec/specs/`
只存放已接受的基準規格，不存放待審的差異。`docs/superpowers/` 保留歷史文件與獨立設計，
不得在此另建同一變更的可編輯計畫。文件就緒不代表獲准執行。

## 開發檢查

見[嚴格 Python 型別檢查與離線回歸](./tests/README.md)。

## Roadmap

未來規劃見 [`docs/roadmap.md`](./docs/roadmap.md)。

## License

MIT — 詳見 [LICENSE](./LICENSE)。
