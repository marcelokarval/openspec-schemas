# OpenCode local adapter candidate

[繁體中文](#opencode-本機轉接器候選) · [Operation qualification](compatibility.md)

Task 4.3 implements the **offline contract** for
[BR-OPENCODE](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#requirement-bind-opencode-to-the-actual-server-and-final-executor).
No live OpenCode or OpenChamber composition is qualified, and no runtime
configuration or activation is part of this delivery.

## Supported boundary

| Route | Contract behavior |
| --- | --- |
| Direct native `edit`, `write` and `patch` | Check the decoded file target, not the model's proposed path. For the supported patch subset, check every add, update and delete path and **both** endpoints of each move before invoking the original executor. No partial dispatch. |
| Direct native `read` | An independently bound filesystem reader may read a bound regular file. Virtual `skill://` paths and substituted readers are opaque. Reading source is not invoking a skill. |
| Skill invocation, shell, grep/glob, MCP, Code Mode, durable/resumed and other routes | Opaque for this control. Names, catalogs, skill documents and exported sessions do not identify the producer. |
| OpenChamber | Can use a row only if the actual connection is to the same observed OpenCode server, backend, local workspace and snapshot as the call. Another or unknown backend is opaque. |

The [plugin](../../adapters/opencode/index.mjs) implements the OpenCode V2
Promise plugin shape, `{ id, setup(ctx) }`. It registers `execute.before` for
native call identity, uses a synchronous `tool.transform` to wrap the retained
executor after the native decoder, and uses `execute.after` only to retire
pending call state, not to veto or certify an effect. It does not replace the
schema, tool definition, context, permissions, result or native error. A
successful gate response is **abstention**, not a grant or a second dispatch.

A before-only check would inspect the wrong operand after a decode or repair.
Importing the historical stack would also inherit its launcher, policy and
host-specific bindings. The local wrapper keeps native dispatch and the
accepted v1 boundary, without importing that stack or adding a new dispatcher.
The inspected 2.2.7 Promise API, 2.6.4 Core source and historical 2.5.1 ABI
trial explain the seam. The installed 2.6.7 CLI observation is not proof of
the running server, loaded order, decoder, or final executor. See the
[recovery notes](recovery.md#installed-exceptions-and-recovery-ownership).

## Embedding contract

`createOpenCodePlugin({ expected, observe, gate })` creates a bound plugin
object for a **trusted in-process owner**, not an OpenCode settings entry.
Directly loading the default export has no trusted binding; its registered
before hook refuses instead of inferring a policy. Neither form establishes
whether any particular live call goes through the registrations.

- `expected` pins `directory` (canonical absolute Linux location with no
  native workspace override), opaque `server` and `workspace` IDs, `snapshot`,
  `assignment`, `change`, `scope`, a [v1 composition](../../adapters/contract.json)
  without `operation` (`harness: opencode`, `capability: direct-local-file`),
  and a `routes` map keyed by covered native tool. Each route has a trusted
  `producer` ID and exact `paths` relative to the execution directory.
  Include only rows for which the host owner independently binds the actual
  session root and final native executor. The policy digest must bind the
  resolved policy including these route/path restrictions, not a default or
  an incomplete split policy.
- `observe({ phase, tool, sessionID, id, messageID })` obtains **fresh**
  host-owned evidence for the precise `before` or `final` call. It returns
  independent `directory`, `server`, `clientServer`, `workspace`, `snapshot`,
  `clientSnapshot`, `assignment`, `change`, `scope`, `composition` (including
  native `operation`), `producer`, `session`, `call` and `message`. Observe the
  client connection when relevant; a native direct caller binds both server
  and snapshot pairs to the same instance. An observer that merely echoes
  `expected`, assumes a name identifies the provider, or cannot see the
  effective call/location/composition is **not** a trusted binding. This
  candidate ships no live observer, loader or policy configuration.
- `gate(event)` receives only a v1 `native-event` at the decoded `final`
  boundary. It returns the same composition and binding in a v1 `gate-result`.
  Only `abstain` with `no-objection` may continue; a refusal, missing gate,
  malformed or stale result, unbound identity or drift holds execution. The
  gate uses the applicable resolved policy and a bounded transport owned by
  the embedding host. No retries, stale-reply fallback or attempt to override a
  native refusal. If crossing a byte transport, validate duplicate keys and
  the integer version token before converting to these in-process objects.

The request digest uses UTF-8 `bridge.opencode.request.v1`, NUL and compact
JSON `[assignment, change, scope, snapshot, operation, decodedArgs]`, with
object keys sorted recursively and array order preserved. The adapter does not
send paths, addresses, command strings, session arguments or decoded payloads
in normalized messages. Identifiers must already be opaque, and a digest is
not a secrecy guarantee for predictable values. Adapter errors are bounded
codes; this says nothing about separate native host logs.

One before registration admits only one matching wrapper entry for a pending
session/call/message. Decoded arguments, targets and the trusted composition
are checked again after the asynchronous gate before handing the same input
and context to the executor. No matching before record means no entry through
that wrapper. Missing terminal observations can consume pending capacity
(bounded at 128) and force a hold; do not replay to recover. Cleanup retires
the plugin's registrations and state, not effects or somebody else's state.

File checks are deliberately conservative: absolute operands must be inside the
bound location; a path must be unambiguous and exactly listed. Existing
ancestors must be directories, and existing leaves must be regular files
with a single link. Use existing parents only; a covered mutation may name a
not-yet-created leaf, while `read` must name an existing file. Unsupported
patch syntax or paths, symlinks and virtual targets are not granted a partial
check. This is **not** a filesystem sandbox or an atomic open/rename guard;
bind the native file semantics independently and keep operations held where
concurrent changes, mounts or side effects defeat the exact-target assumption.

The installed diagnostic delta is isolated in the plugin's pure literal
classifier, which recognizes the combined projection form for a separately
bound executable. It does not dispatch the launcher, forward commands,
inspect shell semantics, or qualify shell execution.

## Proof and recovery

| Rule | Scenario | `policy_test` contrasts in [`test_opencode_adapter.py`](../../tests/test_opencode_adapter.py) |
| --- | --- | --- |
| BR-OPENCODE | AC-OPENCODE-TARGET | `test_decoded_excluded_target_has_zero_effects`, `test_every_decoded_patch_endpoint_including_moves_is_checked`, `test_permitted_control_executes_once_without_exposing_arguments`, `test_native_refusal_is_not_retried_or_converted`; negatives for drift, unavailable gate and ambiguous paths. |
| BR-OPENCODE | AC-OPENCODE-OPAQUE | `test_skill_shadow_and_virtual_reader_remain_opaque`, `test_another_server_workspace_or_snapshot_cannot_borrow_attestation`; covered plain file read contrasted with opaque providers. |

Use the [project sandbox recipe](../../tests/README.md#offline-sandbox-regression),
adding `-p test_opencode_adapter.py` to unittest discovery for this scope.
Counts are effects/entries in an offline direct-call fixture, not observations
of OpenCode permissions, server ABI, live providers or OpenChamber. No
fixture can raise a live row to L3–L5.

Before any separately authorized trial, independently reconcile the running
binary, real server/connection and location, decoder, resolved policy,
loaded plugin order, final providers/executors and actual snapshot. In
particular verify earlier/later hook repairs, tool redirection and executor
replacement against the final composition: another plugin can bypass this
wrapper. Setup failure, missing hooks, old snapshots and eventless or
non-tool paths are **not globally fail-closed**. Hold any route lacking
proof, including a UI on another backend. If authorized, obtain distinct
positive, zero-effect negative and native-refusal observations and apply the
[4.1 qualification rules](compatibility.md), without treating the adapter's
message as an observer. On drift withdraw the affected claim; the authorized
owner may discard only this plugin's registration on a new snapshot and
check the effective composition again. This delivery does not activate,
reload or remove anything. Adoption and recovery rehearsal remain task 5.2.

## OpenCode 本機轉接器候選

4.3 僅交付 [BR-OPENCODE](../../openspec/changes/portable-bridge/specs/bridge-adapters/spec.md#requirement-bind-opencode-to-the-actual-server-and-final-executor)
的**離線合約**。沒有 OpenCode 或 OpenChamber 實際組合通過資格驗證；
未變更設定或啟用外掛。

可綁定的範圍僅限直接呼叫的原生 `edit`、`write`、`patch` 與本機一般檔案
的 `read`。`execute.before` 核對原生呼叫身分，`tool.transform` 包裝原生
解碼後的執行器，逐一檢查新增、修改、刪除路徑及移動的**來源與目的地**；
任一端點不合格即拒絕整個呼叫。`execute.after` 只清理等待狀態，不能否決
效果或證明結果。保留原生結構、解碼器、權限、輸入、環境、回傳值及拒絕；
`abstain` 只是不介入，不會授權、改派或重試。

技能同名、目錄中的文件、虛擬 `skill://` 讀取或匯出的工作階段都不能證明
最終生產者。讀取來源與調用技能不同。Shell、grep/glob、MCP、Code Mode、
可恢復與其他不透明路徑未驗證。OpenChamber 必須實際連到同一伺服器、後端、
本機工作區及快照才能使用同一筆證據。已安裝的 CLI 2.6.7 不是對執行中
伺服器、掛鉤順序、解碼器或最終執行器的觀測。

可信的主機擁有者才可呼叫 `createOpenCodePlugin({ expected, observe, gate })`。
`expected` 固定本機絕對位置、伺服器、工作區、快照、分派、變更、範圍與
v1 組合，逐工具列出已獨立綁定的生產者和精確相對路徑。`observe` 必須
在 `before` 和 `final` 邊界重新觀測實際身分，包括 UI 連線、最終生產者和
原生工作階段、呼叫與訊息 ID；不能回填預期值當作證據。未提供實際觀測器、
載入器或政策設定。直接載入預設匯出不會取得綁定，其已註冊的 before
掛鉤會拒絕請求。

`gate` 只收到解碼後的 v1 `native-event`，並以同一組合與呼叫綁定傳回
`gate-result`。缺少閘門、無效或過期回覆、任一不相符的組合、無法識別的
路徑都停止受控呼叫。不傳私人路徑、指令、位址或原始參數；請求摘要涵蓋
分派、變更、範圍、快照、作業及排序過的解碼參數。雜湊不是保密機制，
也不保證主機的個別紀錄已脫敏。非同步閘門返回後重查組合、參數及路徑，
通過後才讓原生執行器處理同一份輸入。

僅接受精確列入的本機檔案；拒絕模糊路徑、連結、非一般檔案與不可辨識的
patch，寫入新檔仍要求父目錄已存在。這不是檔案系統沙箱，也不保證抵擋
競爭條件、掛載變動或執行器間接效果。合併診斷的純文字辨識不執行或授權
任何 Shell 指令。

上述 `policy_test` 只證明離線測試中的正向單次效果、負向零效果、原生拒絕
以及不透明分流。重現須用[專案沙箱](../../tests/README.md#offline-sandbox-regression)，
不以本機外掛存在、舊快照或未觀測通道取代實際證據；載入失敗不是全域封鎖。
任何另經授權的驗證須核對繫結、政策、載入順序與最終執行器，重新取得正向、
負向與原生拒絕的獨立觀測，按 [4.1](compatibility.md) 逐筆評估。出現漂移即
撤回受影響的資格；清理只處理自己註冊的掛鉤與狀態，不還原既有作用。
未執行啟用、重載或移除；採用及復原演練由 5.2 負責。
