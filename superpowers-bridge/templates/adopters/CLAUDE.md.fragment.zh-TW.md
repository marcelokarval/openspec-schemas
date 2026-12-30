<!-- Source: superpowers-bridge/templates/adopters/CLAUDE.md.fragment.zh-TW.md -->
## OpenSpec 與 Superpowers 工作流程

明確對應本地 skill 名稱，並記錄實際呼叫。遵循實際解析的 bundle
[涵蓋與投影指引](../../README.zh-TW.md#合格的涵蓋範圍與投影)（或已安裝 bundle 的對應 README）；單獨複製本片段不等於 bundle。
新計畫在 `tasks.md` 與 `plan.md` 都保留可見的 `Bridge task contract: 2`，
plan 另加 `Bridge skill contract: 1`，只在有實質規則時加入 `Bridge rule contract: 1`。
依計畫模板填寫 traces、有序 profiles、明確 check 與獨立語意審查。
planning、projection、preflight、candidate、verify 都須使用 `--require-skills` 與
`--require-coverage`。使用相符的當前 preflight snapshot 與決策 owner 確認的 holds；
缺少或過期時不得提供可用批次，錯誤後不可退回舊版。投影僅供參考，不授權執行。
執行前在已授權工作區以明確的
repository、base、change 執行 `bridge_guard.py preflight`。歷史計畫保留實際解析的版本
契約及適用旗標；未標記舊版投影僅供診斷。缺少檔案即停止。
記錄 RED/GREEN 與對應 candidate 的獨立審查。characterization 任務 ID 並非 owner 身分或寫入路徑；應分別核對其專屬宣告。只有已在計畫中明確宣告、純粹記錄
既有行為的測試，才可改用相同測試在 Git base 與 candidate 皆通過的證據；不得用於
行為變更或已連結的規則情境。記錄必要結果後先 Verify，再寫 retrospective，
最後再次驗證同一 candidate 及 verdict。guard 成功不是獨立證據或人工驗收。
建立工作區、封存、PR、push、merge 與人工驗收
均為獨立授權的行動，不得自動執行。
