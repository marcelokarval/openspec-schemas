<!-- Source: superpowers-bridge/templates/adopters/CLAUDE.md.fragment.zh-TW.md -->
## OpenSpec 與 Superpowers 工作流程

依 v2 合約明確對應本地 skill 名稱。遵循實際解析的 bundle
[涵蓋與投影指引](../../README.zh-TW.md#合格的涵蓋範圍與投影)（或已安裝 bundle 的對應 README）；單獨複製本片段不等於 bundle。
2.1 必須要求 coverage，並使用相符的當前 preflight snapshot 與決策 owner 確認的 holds；
缺少或過期時不得提供可用批次，錯誤後不可退回舊版。投影僅供參考，不授權執行。
執行前在已授權工作區以明確的
repository、base、change 執行 `bridge_guard.py preflight`；2.1 必須加入 `--require-coverage`，
`candidate` 和 `verify` 也須加入同一旗標。舊版呼叫不要求此旗標；缺少檔案即停止。
記錄 RED/GREEN 與對應 candidate 的獨立審查。characterization 任務 ID 並非 owner 身分或寫入路徑；應分別核對其專屬宣告。只有已在計畫中明確宣告、純粹記錄
既有行為的測試，才可改用相同測試在 Git base 與 candidate 皆通過的證據；不得用於
行為變更或已連結的規則情境。填寫必要結果後執行 `verify`。
guard 成功不證明結果真實。建立工作區、封存、PR、push、merge 與人工驗收
均為獨立授權的行動，不得自動執行。
