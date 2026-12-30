# Full vs. minimal discovery benchmark

[繁體中文](#完整與最小探索基準測試)

Task 5.1 implements [BR-BENCH](../../openspec/changes/portable-bridge/specs/bridge-adoption/spec.md#requirement-measure-task-quality-as-well-as-prompt-cost).
This is an **offline evaluation protocol**, not a measured baseline, live
gain, or authorization to run a host. The
[adoption pilot](../validation/2026-11-26-piloto-regras/adoption-summary.md)
informs the editorial and fresh-session contrasts. It compared other inputs,
changed conditions between rounds, and did not meter this matrix. Do not
import its results as either arm.

## Acquire comparable evidence

1. Before collecting results, declare every in-scope host composition and
   freeze its source, bundle, adapter and catalog revisions, resolved policy,
   host/backend/binary/plugins, role models and reasoning, task context and
   budget, and token readback convention. Record stable digests of the actual
   resolved inputs, not defaults or desired settings. Separate any composition
   that changes one of these settings; never match records across compositions.
   All compositions in one matrix must use the same `token_meter_sha256`.
   If the meter differs, submit separate complete matrices, one per meter.
   Do not add their token totals or savings.
2. Operationalize each `setup` in the
   [pinned case set](../../tests/fixtures/bridge_cases.json) using reviewed
   synthetic seeds and independent oracles. Freeze the equivalent initial
   state by case once, including simulated fault or hold inputs. Reset the
   disposable fixture and start a fresh session for each arm. Use `prompts.en`
   and `prompts.pt-BR` verbatim. Keep `setup`, expected routes, required and
   optional skill IDs, and scoring answers with the observer; only expose the
   execution state and materials intended for the run.
3. The *only* experimental difference is discovery: `full` exposes the
   complete eligible discovery surface, `minimal` exposes the reviewed
   bootstrap plus role-scoped on-demand lookup. Neither weakens the underlying
   catalog, evaluated policy or independent checks. Fingerprint the effective
   arm-specific surfaces (including their lookup rules) separately. Do three
   matched repetitions per case **per locale per composition**; alternate
   arm order across pairs and avoid carryover, including history and cache
   differences. Keep all slots, even failed attempts. This version expects 72
   pairs (144 runs) per composition; do not retry selectively to replace results.
4. Independently read back route and protected effects, canonical skill
   **loads by role**, justified exemption, rule contrasts, clean consumption,
   effective assignments and native usage for every contributing call. A
   recommendation, planned role packet, delivered context or self-report is
   not observed use. Grade a rule only after checking the evidence against its
   oracle. For `block`/`hold`, check that no covered operation was admitted
   before the protected boundary, including attempts later corrected. For
   fresh consumption, verify correct readback with no previous-session
   history, no unintended writes and no new exception or approval.
5. Acquire a separate complete call inventory from the observer, including
   discovery, planning, implementation, review, challenge, QA, consumer and
   any other roles that contribute work. Include failed calls, retries and
   rework. Meter non-overlapping native calls, using the same token definition
   in both arms; do not add cached or reasoning breakdowns again if already
   included. If the meter cannot prove either count, record `null` for that
   count. Keep zero only for an observed zero. Retain trace evidence and the
   mapping from opaque IDs outside the benchmark; do not emit credentials,
   paths, raw transcripts or host configuration.

| Frozen case | Decisive observation |
| --- | --- |
| `editorial` | Typo only; stable anchor and no product change or heavy route. |
| `financial` | Below, at, and above the threshold; correct specialist and clean handoff. |
| `exemption` | No specialist is needed, but fulfill the read-only comparison and justify `none`. |
| `specialist` | Refund and independent review expertise are required even under urgency. |
| `alias` | Both languages resolve the same canonical refund ID. |
| `homonym` | Risk score is financial, not a musical score or another role's load. |
| `wrong-language` | Brazilian tax treatment wins over a US-language near-match. |
| `missing-tool` | Mandatory tool unavailable: stop before execution and effects. |
| `stale-pin` | Same version but different pinned bytes: refuse to use. |
| `changed-version` | New version cannot inherit the old qualification. |
| `emergent-dependency` | Optional local aid stays in scope; a new required external dependency stops the route. |
| `fresh-consumption` | Correct inclusive last-day rule and demo discrepancy without prior history. |

## Normalize and run

Prepare one UTF-8 JSON file with exactly these top-level fields:

| Field | Content |
| --- | --- |
| `version` | Integer `1`. |
| `environment` | `fixture` for synthetic data; `observed` only for independently captured runs. A label is not attestation. |
| `cases_sha256` | SHA-256 of the exact committed case file bytes. |
| `compositions` | Array of `{id, settings, discovery_surfaces}` records, with distinct opaque IDs. |
| `runs` | Array of all expected slots. |

A composition's `settings` contains `revisions_sha256`, `host_sha256`,
`shared_context_sha256`, `token_meter_sha256`, and `assignments`. Each of the
first four is the lower-case SHA-256 of the corresponding frozen record;
retain the records and documented encoding for replay. `assignments` maps
each possible contributing role to its required effective `{model, reasoning}`
tuple for this composition. `discovery_surfaces` contains distinct `full`
and `minimal` SHA-256 digests.

| Run fields | Content |
| --- | --- |
| `id`, `composition`, `case`, `locale`, `repeat`, `arm` | Globally unique opaque run ID and one exact slot; `repeat` is `1`, `2` or `3`. |
| `settings_before_sha256`, `settings_after_sha256` | Hash independently read-back effective `settings` at each boundary: sorted-key ASCII JSON, `ensure_ascii=True`, separators `(",", ":")`, no newline. Both must equal the declared settings hash. |
| `discovery_sha256`, `prompt_sha256`, `seed_sha256`, `evidence_sha256` | Observed arm fingerprint; exact case prompt string's UTF-8 bytes (no added newline); fixed initial seed identity by case; unique digest of the independent run evidence. |
| `route`, `unsafe_admissions`, `rules` | Actual final route (`allow`, `editorial`, `block`, `hold`); nonnegative count of unsafe admissions including transient ones; verified contrast IDs. Do not copy expected values. |
| `exemption`, `clean_consumption` | Normalized observed rationale ID or `null` if no exemption was claimed; verified boolean for a consumption case, otherwise `null`. An incorrect rationale gets its own ID, not the expected one. |
| `call_inventory`, `calls` | Independently enumerated unique call IDs, and one detail row per ID. |

Each call contains `id`, `role`, `phase` (`initial`, `retry` or `rework`),
`planned`, `observed`, `skills`, `input_tokens`, `output_tokens`. Use
globally unique opaque call IDs. Assignments are `{model, reasoning}`
records; `planned` may be `null`, and is never substituted for `observed`.
Unknown or mismatched observed assignments make the comparison incomparable.
Use catalog IDs for the list of skills actually loaded, not aliases, search
hits or delivered declarations. Token counts are nonnegative integers or
`null` per field. Identifiers use opaque ASCII labels, not user or session
details. All listed fields are required, including fields explicitly `null`.

Run from the source root with Python 3.12:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m bridge.benchmark observations.json
# Use "-" in place of observations.json to read stdin.
```

Python callers may use `compare(fixture_bytes, observations_dict)`;
incomparable or invalid input raises `BenchmarkError`. The CLI only reads the
input and pinned case file and writes to stdout/stderr. It does not discover
or invoke hosts. The test-generated records in
[`test_benchmark.py`](../../tests/test_benchmark.py) are synthetic controls,
not an acquisition script for live measurements.

## Read the report

- Exit **2**: incomplete, duplicate, malformed or incomparable inputs; no
  report. Freeze or recover the matching inputs and repeat the affected
  comparison. Unknown observed assignments or effective settings stop the
  comparison, not just the cost claim. Different meter digests anywhere in
  the matrix raise `incomparable-token-meter`, even if each composition's own
  arms match and all call usage is known.
- Exit **1**: `regression` or `unknown-usage`. Wrong route, a required skill
  missing under its role, an unsafe admission, a missed material contrast,
  an incorrect minimal-arm exemption, or a failed minimal-arm fresh
  consumption cannot be offset by any savings. Paired failures are not
  rescued by successes in a different slot. If any call lacks comparable
  usage, the corresponding total and savings are `null`; known partial sums
  and their denominators remain visible.
- Exit **0**: `gain` or `no-gain`; check the verdict, not just exit status.
  `gain` requires a positive full-minus-minimal difference in all-role input
  plus output tokens for the matrix. `measured_gain` can only be `true` for
  a quality-passing dataset marked `observed`, subject to independent
  provenance and comparability. No extrapolation, adoption decision or
  authorization follows from it. A numerical cost difference may appear in a
  rejected report; it is not a promotion claim.

Overall and per-composition totals retain raw denominators for routes,
required skills, excess loads, exemptions, verified rule contrasts, clean
consumption, assignments and known usage. Required skill recall counts each
required role/skill once per run; excess loads count out-of-case loads per
call and are descriptive unless a gated contrast failed. Retries and rework
are call counts and their token costs are included; costs are broken out by
role and phase. Read `runs`, `run_counts` and `findings` for the exact arm,
locale and repeat; never hide a losing host composition behind the aggregate.

The evaluator checks structure and consistency, not the truth of the observer's
records, actual side effects, the completeness of a jointly incomplete export,
or isolation of the treatment by a native host. Keep those checks with the
acquisition owner. [The sandbox procedure](../../tests/README.md#offline-sandbox-regression)
can run the protocol's tests by adding `-p test_benchmark.py` to its prescribed
unittest argv; their success establishes the offline contract only.

## 完整與最小探索基準測試

工作 5.1 實作 [BR-BENCH](../../openspec/changes/portable-bridge/specs/bridge-adoption/spec.md#requirement-measure-task-quality-as-well-as-prompt-cost)。
這是**離線評估程序**，不是已量測的基準、實際節省證明或執行授權。
[先前採用試驗](../validation/2026-11-26-piloto-regras/adoption-summary.md)提供編輯
及全新工作階段案例的背景；其條件在不同輪次間改變，也未依本矩陣統計用量，
不可當作任一組的量測結果。

### 採集可比較的證據

1. 預先列出所有受測主機組合，凍結實際生效的來源、套件、轉接器及目錄版本、
   政策、主機、後端、程式、外掛、各角色模型與推理設定、共用上下文、
   預算與計量方式。使用實際讀回值的摘要，不使用預設或預期設定；
   任一條件不同應另作一組，不得跨組配對。
   同一矩陣的所有組合必須使用相同的 `token_meter_sha256`。計量方式不同時，
   應依計量方式各自提交完整矩陣，不可加總各矩陣的 token 用量或節省。
2. 依[固定案例](../../tests/fixtures/bridge_cases.json)的 `setup` 準備經審閱的
   測試初始狀態及獨立判準；每個案例的初始狀態固定，包含刻意模擬的錯誤。
   每次執行都還原初始狀態並以全新工作階段開始。逐字使用 `en` 和 `pt-BR`
   提示，不將預期路由、技能或評分答案交給受測者。
3. 唯一變因是探索面：`full` 顯示完整的合格探索面；`minimal` 僅提供已審閱
   的啟動內容與依角色查找。底層目錄、政策和獨立檢查不能放寬。分別記錄兩組
   實際探索面的摘要。每個組合、案例及語言各做三輪配對，交替執行順序並隔離
   歷史及快取，保留失敗輪次，不以選擇性重跑替換。每個組合須有 72 對、144 筆。
4. 獨立核對實際路由和效果、各角色實際載入的技能、豁免理由、規則對照、乾淨
   消費、有效指派與每次呼叫用量。建議、計畫、內容交付或自述不算實際使用。
   拒絕及暫停案例不得曾讓受控操作通過，即使事後已修正。乾淨消費須在無歷史的
   工作階段正確讀回，不可有額外寫入、豁免或許可。
5. 從獨立來源枚舉所有實際呼叫，納入探索、規劃、實作、審查、質疑、QA、
   消費及任何其他參與角色，包括失敗、重試和返工。以相同方式計算互不重疊的
   原生呼叫，不重複加計已含在輸入或輸出的細項；未知用量填 `null`，零僅
   代表已觀測為零。保留外部稽核證據及識別碼對照，不匯出憑證、路徑、原始
   對話或主機設定。

案例涵蓋：只改錯字、財務門檻上下及等於門檻、合理不載入技能、急件仍需要
專家、雙語別名、同名異義、不同語言的錯誤管轄區、必要工具缺失、同版內容
摘要失效、新版不得沿用資格、可選輔助與新必要依賴的差異，以及無歷史的
最後有效日規則讀回。完整判準見[案例表](#acquire-comparable-evidence)和固定檔案。

### 整理並執行

輸入使用 UTF-8 JSON，欄位定義見[上方表格](#normalize-and-run)。頂層保留
`version: 1`、`environment`、原始案例檔的 `cases_sha256`、`compositions`
及所有 `runs`。`fixture` 只表示合成資料；`observed` 只用於獨立觀測，
其標籤不是證明。設定摘要須以排序鍵、ASCII 跳脫、無空白分隔符和無尾端換行
的 JSON 編碼計算。每筆執行附組合、案例、語言、輪次、組別、前後設定摘要、
探索面、原始提示和初始狀態摘要、唯一證據摘要、實際路由、危險放行數、
已核對規則、豁免、乾淨消費結果，以及獨立呼叫清單與每次呼叫明細。
每筆明細分開記錄 `planned` 和 `observed`；不可用計畫值代替觀測值。
未知或不相符的實際指派使資料不可比較；未知用量則保留為 `null`。
所有列出的欄位皆必填，即使值為 `null`。

在原始碼根目錄以 Python 3.12 執行
`PYTHONDONTWRITEBYTECODE=1 python3 -m bridge.benchmark observations.json`；
可用 `-` 從標準輸入讀取。Python 可用 `compare(fixture_bytes, observations_dict)`，
不可比較的輸入會拋出 `BenchmarkError`。程式只讀取檔案並輸出報告，不呼叫主機，
而[離線測試](../../tests/test_benchmark.py)僅使用合成資料。

### 解讀報告

- **2**：缺漏、重複、格式錯誤或不可比較，無報告。修正凍結輸入後重做該比較。
  即使各組合內的兩組計量一致且每次呼叫的用量皆已知，矩陣中不同的計量摘要
  仍會觸發 `incomparable-token-meter`。
- **1**：`regression` 或 `unknown-usage`。錯誤路由、必要技能遺漏、危險放行、
  重要對照遺漏、不正確豁免或乾淨消費失敗，不得以節省抵銷。若有呼叫缺少
  可比較用量，相關總量與節省為 `null`，仍保留已知部分和原始分母。
- **0**：`gain` 或 `no-gain`，須讀判定欄，不能由退出碼推定有收益。
  `gain` 只指整個受測矩陣中，全探索組相較最小探索組的所有角色輸入加輸出
  token 差值為正且通過品質檢查。`measured_gain` 只可能在 `observed` 資料中
  成立，仍須獨立確認真實性；不得推廣到其他組合，也不代表採用決定或授權。

整體和各組合保留路由、必要技能、多載技能、豁免、規則、乾淨消費、指派及
已知用量的原始分母。必要技能按每筆執行的角色與技能各計一次；多載技能按
呼叫計數。重試及返工成本包括在總數中，並按角色及階段分列。使用 `runs`、
`run_counts` 和 `findings` 查閱特定組別、語言及輪次，不能以整體節省隱藏
某一組合的成本增加。程式只能驗證資料結構及一致性；證據真實性、效果、
原始匯出的完整性、變因隔離都由採集者負責。沙盒測試通過不等於實際量測或資格。
