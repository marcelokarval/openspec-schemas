<!--
Delta spec template for a change.

此模板示範 4 種 delta section，按實際需要取用：
- ADDED / MODIFIED / REMOVED / RENAMED
檔名與位置：openspec/changes/<change-name>/specs/<capability>/spec.md
（`<capability>` 對齊 openspec/specs/<capability>/ 目錄名）

格式硬規則（OpenSpec 會 validate）：
- Requirement 句子 MUST 含 `SHALL` 或 `MUST`
- 每個 Requirement MUST 至少有一個 `#### Scenario:`
- Scenario MUST 用 level-4 (`####`)，level-3 或 bullet 會 silent fail
-->

## ADDED Requirements

<!-- 新增行為。列出本 change 要加到 capability 的新 Requirement。 -->

### Requirement: <!-- requirement name -->
<!-- requirement text — 須含 SHALL 或 MUST -->
<!-- New plan: copy one stable Requirement ID and one Decision ID as visible, unindented lines directly under every ADDED or MODIFIED Requirement, before its scenarios. Link both IDs in the plan. A Decision ID identifies the decision; it does not establish approval or turn a nonmaterial requirement into a rule. -->
<!-- Requirement ID: REQ-LIMIT -->
<!-- Decision ID: DEC-LIMIT -->
<!-- Material ADDED or MODIFIED requirement only: copy the applicable examples below as plain lines before the first scenario. Use stable unique IDs; state who decided, on what source, and why. -->
<!-- Rule: BR-LIMIT -->
<!-- Decision: approved -->
<!-- Choose approved, proposed or blocked according to actual authority. Alternatively reference the canonical definition instead of repeating Rule and Decision: -->
<!-- Rule reference: BR-LIMIT => policies/limits.md#limit -->

#### Scenario: <!-- scenario name -->
<!-- Scenario ID: AC-OVER -->
<!-- For each material scenario put its ID here as a plain line. Pair the outcome with a nearby case that must differ (e.g. at the limit versus just over it); give that case its own ID. -->
- **WHEN** <!-- condition -->
- **THEN** <!-- expected outcome -->

---

## MODIFIED Requirements

<!--
修改既有 Requirement。**MUST 使用與 openspec/specs/<capability>/spec.md
完全相同的 normalized header**（trim 後 case-sensitive 比對），否則 archive
時的 delta apply 會因找不到對應 requirement 而失敗。

**MUST 貼出修改後的完整內容**（不是只寫 diff），因為 OpenSpec archive
是用全文替換的方式 apply MODIFIED。
-->

### Requirement: <!-- 與既有 spec 中相同的 header -->
<!-- 修改後的完整 requirement text — 含 SHALL 或 MUST -->
<!-- For a new plan preserve or assign visible Requirement ID and Decision ID as in ADDED. For material effects also use Rule and Decision (or Rule reference) as above. -->
<!-- Requirement ID: REQ-LIMIT -->
<!-- Decision ID: DEC-LIMIT -->

#### Scenario: <!-- scenario name（可新增、可修改） -->
- **WHEN** <!-- condition -->
- **THEN** <!-- expected outcome -->

---

## REMOVED Requirements

<!--
刪除既有 Requirement。MUST 包含 Reason 與 Migration 說明，讓 reviewer
理解為何廢除以及既有引用方該怎麼遷移。
-->

### Requirement: <!-- 要刪除的 header，與既有 spec 完全相同 -->

<!-- Preserve Reason/Migration. If retiring this requirement changes what a surviving consumer must do, specify and test that effect under its ADDED or MODIFIED requirement. Do not turn the retired rule into active policy. -->
**Reason**: <!-- 為何廢除 -->

**Migration**: <!-- 既有呼叫方/依賴方應如何調整 -->

<!-- New plan: copy both lines as written (bold labels) into each REMOVED requirement after its human Reason and Migration. Plain labels can be read as part of those native fields instead. Reference the delta and decision IDs in plan.md; do not declare retired rules here. -->
<!-- **Delta ID**: DELTA-REMOVE -->
<!-- **Decision ID**: DEC-RETIRE -->

---

## RENAMED Requirements

<!--
重新命名 Requirement header。格式固定：FROM / TO 用 code-fence header。
若名稱變更 + 內容變更，**同時**在 RENAMED 列出名字變更，並在 MODIFIED
用**新的** header 再寫一份完整內容。

archive 時 apply 順序：RENAMED → REMOVED → MODIFIED → ADDED
-->

<!-- Keep FROM/TO unchanged for a pure rename. If behavior also changes, declare the rule in the full MODIFIED requirement under the new name. -->
- FROM: `### Requirement: <Old Name>`
- TO: `### Requirement: <New Name>`
<!-- New plan: copy both lines as written after each FROM/TO pair, without another heading or list item; use a unique Delta ID and link it to its Decision ID in plan.md. -->
<!-- **Delta ID**: DELTA-RENAME -->
<!-- **Decision ID**: DEC-RENAME -->
