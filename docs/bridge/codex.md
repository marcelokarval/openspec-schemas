# Codex PreToolUse adapter

[繁體中文](#codex-pretooluse-轉接器) · [Operation qualification](compatibility.md)

Task 4.4 implements the local contract for
[BR-CODEX](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#requirement-bind-codex-only-to-emitted-pre-use-events).
**Inactive candidate; no live Codex route is qualified.** The isolated CLI
inventory reported `codex-cli 0.180.0`, `hooks stable true` and
`plugin_hooks removed false`. That identifies a CLI and feature inventory,
not hook parsing, trust, invocation, argument stability, or a veto. The
historical 0.177.3 reference informed the fixture shape; its private bindings
and results are not part of this candidate and cannot qualify 0.180.0.

## Supported fixture and explicit gaps

| Route | Local contract behavior / evidence gap |
| --- | --- |
| Direct synchronous `PreToolUse` for local `apply_patch` | Check the complete supported patch and bound effective working directory before requesting a gate decision. The hook requires `tool_target_is_remote: false` and `tool_input` containing only `command`. |
| Intercepted shell patch or otherwise parented call | Not covered; an event carrying a non-null `parent_tool_use_id` is rejected if delivered to this hook. No nested or parallel-call qualification. |
| `Bash`/`exec_command`, shell heredocs and `write_stdin` continuations | Not covered. No claim of a fresh event or veto for an existing shell, including input after an earlier checked operation. |
| MCP, plugins, remote targets, other tools or backends | Not covered. Aliases and names resembling `apply_patch` do not carry its evidence. If delivered to this hook, nonmatching or remote input is rejected. |
| Untrusted, unloaded, disabled, unmatched or late hook; changed input after check | No veto evidence. A governed route requiring this control must stay on hold, not proceed because configuration parsed or the hook once abstained. |

The trusted hook launch directory is the assigned workspace. A supplied native
`workspace_cwd` must agree with it. The event's absolute `cwd` is the effective
tool directory, including any workdir applied by the host. It must be one of
the explicit workdirs inside the workspace, and relative patch endpoints are
resolved there, not in the launch directory. A nested `workdir` overrides
nothing; extra `tool_input` keys and unknown top-level fields are rejected.

The parser accepts a conservative LF/CRLF subset, with canonical
`Add File`, `Update File`, `Delete File`, and `Move to` headers. It checks
every add, delete and update path and both move endpoints against the exact
assigned writable files, in one decision. A single unassigned destination,
ambiguous section, invalid path, unsupported wrapper or environment selection
rejects the whole request. Absolute paths are allowed only within the bound
workspace. The adapter requires existing canonical parent directories and
rejects duplicate endpoints, symlink traversal, nonregular files and
multiply-linked files. It performs metadata checks, never patches a file.
It does not replace Codex hunk validation or claim filesystem immutability
between the check and use (for example concurrent renames or mount aliases).

## Trusted embedding (example only)

[`hooks.example.json`](../../adapters/codex/hooks.example.json) is not a
discovery file. It contains one synchronous `^apply_patch$` command group
with `onFailure: "block"` and a 30-second native timeout. Its command points
to a deliberate placeholder, not an installed hook. Under a **separate
activation authorization**, a local operator would prepare a reviewed wrapper
at a trusted absolute location outside agent-writable paths. Review the
actual matcher, runner, failure policy, loaded hook order and trust in the
native Codex interface for the intended scope. Do not bypass trust checks or
enable a global hook. Launch failure and timeout depend on the native runner
honoring its settings; this candidate does not prove that behavior.

With an independently trusted import path under isolated Python, the wrapper
imports `BindingPolicy`, `Gate`, and `main` from
[`adapters.codex.pre_tool_use`](../../adapters/codex/pre_tool_use.py).
It resolves a new/current `BindingPolicy` from the authorized assignment and
the actual native composition, supplies a mandatory synchronous `gate`,
and terminates with `raise SystemExit(main(policy=policy, gate=gate))`.
The wrapper owns authenticated native provenance and freshness, exact
workdirs and file assignments, the local gate connection and its bounded
deadline. Do not take any of these from agent arguments, event fields,
project configuration, a guessed version, or ambient import paths. Running
the hook file directly without those injections always emits a veto; it
never searches for a gate or reads private configuration.

The injected `Gate` consumes UTF-8 JSON bytes (maximum 64 KiB) containing only
the [v1 `native-event`](../../adapters/contract.json) at phase `checked`.
The logical `Composition` uses `codex` / `apply_patch` /
`local-pre-tool-use`, the observed version and other independent identities
from the [4.1 matrix](compatibility.md). The binding contains the injected
opaque session/root/target, a domain-separated digest of opaque session,
native turn and call for `call`, and `request_sha256` binding the assignment,
change, scope, snapshot, call, composition, local directories, effective
endpoints and exact patch text. The local identity and request inputs are not
transmitted: no raw patch or shell body, paths, transcript, model,
environment or private arguments. The gate returns a single bounded v1
`gate-result` with the identical composition and binding. No available
binding, unavailable gate, refusal, malformed response or binding drift
can produce abstention.

- Exact `abstain` / `no-objection` returns exit 0 with **empty stdout**. It
  never grants a permission, overrides a native refusal, or rewrites input.
- All refusals return exit 0 and an explicit native
  `hookSpecificOutput.permissionDecision: "deny"` with a fixed reason.
  Neither raw event data nor gate diagnostics are emitted.

## Acceptance and promotion

The [offline fixtures](../../tests/test_codex_adapter.py) support local L1
contract evidence only. `AC-CODEX-PATCH` checks each excluded endpoint,
including a move destination, the entire operation on gate failure, both
directory bindings and the positive wire/no-permission control.
`AC-CODEX-GAP` checks that unsupported or unbound inputs cannot reuse the
guarded route, and that fixture evidence does not produce a live level.
The positive control tests abstention at the adapter boundary, not an observed
native permission decision. Run the [offline sandbox recipe](../../tests/README.md)
with `-p test_codex_adapter.py` appended to the unittest arguments.

Before promoting a specific live row, independently observe hook trust,
dispatch and the actual checked/final/result binding under the same
version, binary, backend, hook order, policy and root/target. Run the positive,
pre-effect refusal with zero writes and distinct native-refusal controls from
[4.1](compatibility.md). Disallow later argument rewriting or withhold veto
qualification if the final operands differ. This handoff makes no claim that
the wrapper is deployed, that any event is emitted, or that Codex honored
any verdict. Do not transfer any eventual proof to eventless continuations
or an unobserved composition.

## Codex PreToolUse 轉接器

4.4 實作
[BR-CODEX](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#requirement-bind-codex-only-to-emitted-pre-use-events)
的本機合約。**此候選未啟用，沒有任何 Codex 實際路徑通過資格驗證。**
隔離環境回報 `codex-cli 0.180.0`、`hooks stable true`、
`plugin_hooks removed false`；這只證明 CLI 版本和功能清冊，不證明解析、
信任、呼叫、參數穩定或否決效果。歷史 0.177.3 只用於了解測試事件結構，
不沿用其私人綁定或資格結果。

支援的測試範圍限於本機直接同步 `apply_patch` 的 `PreToolUse`：
`tool_target_is_remote` 必須明確為 `false`，`tool_input` 只有 `command`。
有父呼叫的攔截式修補、巢狀或平行呼叫、`Bash`/`exec_command`、heredoc、
既有 shell 的 `write_stdin`、MCP、其他工具及遠端均未通過資格驗證；
不假設既有 shell 後續輸入會產生新事件。不受信任、未載入、停用、未比對、
太晚執行或下游重新改寫參數的掛鉤，不提供否決證明。受控作業若必須有此
保證，就應停止，不能以設定可解析或先前一次不介入代替。

啟動目錄必須是已指派工作區，事件如有 `workspace_cwd` 必須一致。
有效 `cwd`（含主機已套用的 workdir）必須絕對且在明確指派的工作目錄
集合內。相對端點以有效 `cwd` 為準，不以啟動目錄為準。事件中另加
`workdir`、額外工具參數或未知頂層欄位均不接受。解析僅支援保守的 LF/CRLF
標準修補區段，整體檢查新增、更新、刪除及移動兩端是否都在已指派的確切
檔案內。任何不明區段、環境選擇、路徑不符或端點重複即拒絕整次呼叫。
父目錄必須存在且為標準路徑；不接受符號連結、非一般檔案或多重硬連結。
只檢查中繼資料，不寫入檔案，不取代 Codex 的修補片段驗證，也不保證
檢查之後的檔案系統狀態（例如並行改名或掛載別名）。

[`hooks.example.json`](../../adapters/codex/hooks.example.json) 是非探索、
非啟用的範例：一個同步 `^apply_patch$` 命令組、`onFailure: "block"`、
原生 30 秒逾時以及刻意保留的包裝程式路徑。只有另經授權才在核准範圍
準備受信任的絕對路徑，以原生介面確認比對、實際執行器、失敗策略、
掛鉤次序和信任；不可繞過信任或全域啟用。本次未驗證原生逾時及啟動失敗
的處理。受信任包裝程式須使用獨立驗證的匯入路徑、根據已授權指派及當前
真實組合建立 `BindingPolicy`，提供同步 `Gate`，然後執行
`raise SystemExit(main(policy=policy, gate=gate))`。包裝程式負責原生來源、
新鮮度、工作目錄與檔案指派、閘門連線及其期限；不得讓代理輸入、事件、
專案設定或環境搜尋路徑產生這些信任。直接執行轉接器而未提供可信注入，
只會回傳否決。

閘門只收到上限 64 KiB 的 UTF-8
[v1 `native-event`](../../adapters/contract.json)，階段為 `checked`，
包含組合、不可辨識的工作階段/根目錄/目標/呼叫及請求摘要。摘要綁定
指派、變更、範圍、快照、呼叫、組合、有效目錄、所有端點與確切修補文字，
但不傳送原文、路徑、逐字稿、模型、環境或私人參數。必須收到同一組合和
綁定的單一 v1 `gate-result`；只有 `abstain` / `no-objection` 會以結束碼
0 和空標準輸出維持原生決定，不授權、不改寫輸入、不覆蓋原生拒絕。
其餘回傳結束碼 0 和固定的原生 `deny`，不回顯資料或閘門診斷。

[離線測試](../../tests/test_codex_adapter.py)只提供本機 L1 合約證據：
`AC-CODEX-PATCH` 驗證排除各端點、閘門失敗、目錄綁定和不授權的正向對照；
`AC-CODEX-GAP` 驗證不支援或未綁定的輸入不能借用受控路徑，離線證據也
不能產生實際等級。依[沙箱指令](../../tests/README.md)在 unittest 參數
後附加 `-p test_codex_adapter.py`。要提升實際資格，須在相同組合獨立
觀測信任、派送及受檢、最終、結果三者的綁定，再依[4.1](compatibility.md)
確認正向效果、零寫入的事前否決以及獨立的原生拒絕。最終參數若不同，
不得宣稱有否決保證。本次未部署也未觀測事件或原生裁決。
