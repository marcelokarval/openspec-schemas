# Hermes session binding

[繁體中文](#hermes-工作階段綁定)

Task 4.5 implements the fixture-level boundary for
[BR-TRANSPORT / AC-HERMES-SESSION](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#scenario-hermes-changes-session).
It uses the [v1 adapter contract](../../adapters/contract.json) and the
[operation qualification model](compatibility.md). **No live Hermes
composition is qualified.** No hook is registered, installed, enabled or
configured by this delivery. The module does not discover live permissions or
intercept tools by itself.

## Native boundary assessed

The source review targeted the candidate associated with the local launcher
selection, Hermes Agent **0.21.0 / Python 3.14.6**, not the older engineering
stack's **1.0.2 / Python 3.14.9** reference. The candidate has local changes;
version labels are not binary, backend, plugin-order or policy attestations.
The historical stack is a recovery reference only; nothing imports it.

| Surface | Source finding and boundary |
| --- | --- |
| `agent/agent_runtime_helpers.py` (`invoke_tool`) and `model_tools.py` (`handle_function_call`) | The checked hook receives the native tool name and arguments plus `session_id`, `tool_call_id`, `turn_id`, `api_request_id` and `task_id`. A resolved explicit block returns before dispatch in the inspected branches. Missing IDs default to empty; exceptions are not a reliable veto. |
| `hermes_cli/plugins.py` (pre-call directives) | Only an explicit `block` with a nonempty message is the adapter's refusal. A returning `None` abstains; the host still owns approvals and other plugin decisions. The first valid block or approval directive takes precedence; a native composition must demonstrate the effective order. |
| Execution middleware and `post_tool_call` | Modifiers and execution middleware can change the arguments after the pre-call hook. The post hook may see the input to middleware, a blocked return, or a result before downstream transformation. It is not automatically the final operand, an effect oracle or proof of a veto. |

## Embedding API

Use [`adapters/hermes/binding.py`](../../adapters/hermes/binding.py) only from a
trusted embedding that already owns the actual route, not as an automatically
loaded plugin:

1. Correlate the outstanding assignment, change, scope and snapshot with the
   native call's tool, session, call, turn, API request and task. Construct one
   `Assignment` with that `NativeCall`, opaque Bridge session/call aliases, and
   a complete 4.1 `Composition` from the actual host. The embedding owns
   freshness and uniqueness across instances/restarts; never mint a second
   instance to replay an assignment or create it from an agent payload.
2. Supply `resolve(call, args)` to resolve the fresh route, actual execution
   root and target, and normalized effective operands, including all
   destinations, against the assigned scope. Return `ResolvedRequest` with
   those JSON operands and a verified `in_scope` flag. Use `None` for an
   unobserved route; do not substitute process cwd, a default task, a value
   printed by a tool, or a guessed remote/backend. The resolver handles native
   canonicalization and all endpoints; the module is not a path sandbox,
   patch parser or shell interpreter.
3. `pre_tool_call` consumes the matching attempt once. When identity is
   established it binds a `checked` native event. The required `gate(event)`
   receives only that metadata and returns the exact v1 UTF-8 JSON gate
   result. Missing, failed, oversized or malformed replies (including
   duplicate keys, non-integer versions and different bindings) refuse.
   The embedding supplies a bounded, authenticated, non-reentrant gate and
   resolver; the module performs no I/O or timeout management. A verified
   `abstain` returns `None`; a refusal returns a static `block` directive.
   Scope violations are refused locally; unresolved identity does not fabricate
   a wire binding. `gate_result` is a detached diagnostic of this admission,
   never a grant, cached authorization or live receipt.
4. Wire `check_final(call, args)` only where the owner can re-resolve the
   effective request **before** effects, after applicable rewriting, and
   actually honor its `directive`. A changed operand with the same bound row
   produces distinct final metadata and a block, not an admitted final. A
   generic post hook must not call this as a substitute. If this seam or native
   coverage is missing, hold the governed route where that guarantee is
   required; do not enable coverage by settings or assume every native tool
   travels through either inspected branch.
5. After an admitted final, pass `observe_result(call, composition)` only a
   trusted terminal notification on the same actual call and row. It emits
   the single correlated `result` event, not result contents or a statement
   that the operation succeeded. An unrelated callback gets nothing. An
   exact repeated pre-call invalidates pending correlation; neither another
   session nor a replay can borrow the first result. No final/result is
   manufactured for early native or Bridge refusal; a live observer would
   need independent evidence at its actual refusal boundary.

`request_sha256` is SHA-256 over `bridge.hermes.request.v1` and a NUL followed
by compact, key-sorted, ASCII-escaped JSON
`[assignment, change, scope, snapshot, tool_name, normalized_effective_args]`
without a final newline. Resolve operands locally from the actual call; never
forward or log command bodies, content, paths, raw event/result bodies or
credentials. The transport uses opaque aliases and digests, not raw native
identifiers. Bridge read-only queries keep their
[existing envelope](../../bridge/envelope.schema.json); none of the adapter
messages grant execution.

## Evidence and limits

The [sandboxed fixture suite](../../tests/test_hermes_adapter.py) checks a
bound local `write_file`, preservation of a native refusal, outside scope,
missing native identity, missing/invalid gate, an unobserved route, cross-session
and exact replay, and changed or uncorrelated final/result metadata. It does
not invoke Hermes, use private settings, or prove real effects. A route that
does not emit a checked event, supplies only conversation text or exposes
only post observation remains unqualified for control. Any later L3/L4/L5
claim must follow the independent per-composition evidence requirements in
[4.1](compatibility.md). With live evidence absent, `live_level` is `None`;
there is no permission, activation, or adoption claim.

## Hermes 工作階段綁定

4.5 依照 [BR-TRANSPORT / AC-HERMES-SESSION](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#scenario-hermes-changes-session)
和 [4.1 資格模型](compatibility.md) 實作離線傳輸邊界。**任何實際 Hermes 組合
均未通過資格驗證。** 本次沒有註冊、安裝、啟用或設定掛鉤。檢視的是本機啟動器
所選 Hermes Agent **0.21.0 / Python 3.14.6** 的候選原始碼（含本機修改），
不是歷史工程環境的 **1.0.2 / Python 3.14.9**；版本標籤不能證明實際載入的
二進位檔、後端、外掛順序或政策，也不匯入歷史環境。

- 受信任的整合端先將尚有效的指派、變更、範圍和快照綁定至實際工具、
  `session_id`、`tool_call_id`、`turn_id`、`api_request_id`、`task_id`，
  再建立一個 `Assignment`。共用封套使用不透明別名；不可拿代理文字、參數、
  終端輸出、預設任務或行程工作目錄作為身分與執行根目錄。整合端負責跨實例及
  重新啟動的唯一性和時效，不得重建指派以重放已使用的收據。
- `resolve` 從原生邊界解析實際根目錄、目標、路徑的所有端點及有效參數，
  重新核對組合和範圍。無法觀測路徑時傳回 `None`。`pre_tool_call` 只接受一次
  已綁定嘗試；超出範圍、欠缺身分或閘門不可用時明確回傳 `block`，而非拋錯。
  一致的 v1 閘門結果若為 `abstain`，則回傳 `None`，不覆寫 Hermes 的拒絕、
  核准或其他外掛決定。只傳送中繼資料；不傳送或記錄指令、內容、路徑、原始
  識別碼、原始結果或憑證。唯讀查詢沿用原封套。
- 原生 `invoke_tool` 和 `handle_function_call` 的受檢分支會在派送前處理明確的
  阻擋；掛鉤例外不保證拒絕，前面的核准指示及後續中介層亦可能影響結果。
  `check_final` 只可由能在產生效果前解析最終輸入並遵守否決的可信邊界呼叫。
  不可用一般 `post_tool_call` 冒充最終輸入、實際效果或否決證明；若缺少
  必要邊界，受控路徑必須暫停。
- `observe_result` 只關聯同一原生工作階段、呼叫和組合的可信終止通知；
  須先有通過比對的最終輸入，且只能產生一次結果事件，不傳回結果內容或
  認定作業成功。更換工作階段或重放不能沿用前次收據。提前拒絕也不會被
  自動填成最終輸入或結果，須由獨立觀察者在實際拒絕邊界取證。

離線測試涵蓋本機 `write_file`、保留原生拒絕、越界、身分缺失、閘門失效、
未觀測路徑、跨工作階段與重放，以及最終輸入和結果的關聯；並未呼叫 Hermes
或驗證實際效果。缺少原生證據時 `live_level` 為 `None`。L3/L4/L5 須按
[4.1](compatibility.md) 對個別實際組合獨立取證；本文件不授予權限，
也不代表已啟用或採用。
