# Bridge source map

[繁體中文](#來源清冊對照)

[`BR-INVENTORY`](../../openspec/changes/portable-bridge/specs/bridge-reconciliation/spec.md#requirement-account-for-every-source-before-promotion)
defines the inventory requirement. This page describes the Python interface for the
maintainer preparing task 0.1's source map and the reviewer selecting inputs for
[portable recovery (0.2)](../../openspec/changes/portable-bridge/plan.md#task-02-recover-and-separate-portable-components).

## Prepare the inputs

The source owner supplies metadata from an approved reference and an observed inventory.
Compare each ref, checkout, installed bundle, or local stack against its intended
reference, and keep the pair and acquisition scope with the report. Include the
applicable tracked, untracked and ignored candidates, launcher, adapters, receipts,
operator assets and registry. The comparator does not discover sources, open files,
run Git, fetch, or write anything. It cannot verify that the collector covered the
whole scope, that a revision is still current, or that the owner authorized publication.

| `SourceEntry` field | Input contract |
| --- | --- |
| `path` | Approved public logical path relative to the comparison root, or a non-identifying alias. Use the same label for the same artifact on both sides. Never pass an absolute local path or a private filename as the label. |
| `revision` | A public revision or snapshot identifier for this source, not a claim that the whole installed set matches it. |
| `content_id` | A lowercase 64-digit SHA-256 hex string of the approved content, using the same byte representation on both sides. Do not substitute a Git object ID for this digest. |
| `mode` | Six-digit Git-style octal file mode (`100644`/`100755` for typical files, `120000` for symlink, `160000` for gitlink). Use the same scheme on both sides. |
| `owner`, `consumer` | Approved public role or component labels. Omit `owner` instead of guessing when ownership is unknown. Never supply user IDs or private service names. |
| `classification` | `redistributable` only after review; `possible-private` for any privacy doubt; defaults to `unclassified`. |
| `availability` | `present` by default. Use `unreadable` for failed reads and `missing` for an explicitly expected absence. Do not use `missing` to hide an uncertain read. |
| `fresh` | Set `True` only after checking the observation against the current approved source; otherwise defaults to `False`. An explicit `missing` entry on the reference side also needs fresh confirmation. |

Path segments and public identifiers accept ASCII letters, digits, `.`, `_`, `+`,
and `-`, with `/` as a separator; the `.` and `..` segments are invalid. Path
segments also accept systemd template names such as `example@.service`; other
identifiers do not accept `@`. This is syntax checking, **not** a privacy classifier.
Use owner-approved aliases for valid-looking labels that are not redistributable.
For held sources, pass only the public alias and the minimum metadata needed to
represent the issue, never raw bytes, session exports or a private digest.

## Compare and read the result

```python
from bridge.inventory import SourceEntry, compare_inventories

entry = SourceEntry(
    path="schema.yaml",
    revision="feature/reviewed",
    content_id="a" * 64,  # Illustrative only; substitute the acquired SHA-256.
    mode="100644",
    owner="bridge-maintainer",
    consumer="schema-loader",
    classification="redistributable",
    fresh=True,
)
source_map = compare_inventories([entry], [entry])
assert source_map["totals"]["equal"] == 1
```

`SourceMap` is JSON-ready. `paths` has one row per distinct input path in
lexicographic order; `totals` has one counter per disposition and sums to the number
of rows. Each row has `path`, `disposition`, `promotion`, `reasons`, and `reference`
and `observed` evidence slots. When published, evidence includes the revision,
content identity, mode, owner, consumer, classification and availability.

| Disposition | Meaning |
| --- | --- |
| `equal` | Both sides are accounted for with equal content identities and modes. Revisions and other contextual metadata can differ. |
| `diverged` | Both sides are accounted for; content identity or mode differs. |
| `local-only` | Present in the observed set and absent from the supplied reference, by omission or by a freshly confirmed explicit absence. An explicit stale reference absence is `ambiguous` (`stale-evidence`), not `local-only`. |
| `missing` | No observed evidence for a reference or explicitly expected path. Promotion is blocked, but known public reference metadata is retained. |
| `private` | At least one observation is possibly private. |
| `unreadable` | At least one observation could not be read and neither side reports possible privacy. |
| `ambiguous` | Evidence cannot be attributed or compared safely, for example because of unknown ownership, duplicate observations on one side, stale evidence, an unsafe label, or incomplete metadata. |

Risk rows (`private`, `unreadable`, `ambiguous`) block promotion and redact both
evidence slots. They carry fixed reason codes rather than arbitrary input text.
An unsafe path label is `null` instead of being echoed. If privacy and unreadability
overlap, `private` takes precedence; the reason list can preserve both signals.
An absent side also has a `null` evidence slot. An otherwise empty comparison or any
blocked row sets `comparison_complete` to `False`. A true flag means the supplied
pair was accounted for, **not** that the map covers the workstation or that a
reconstruction is complete. Unblocked rows still require review and confer no
promotion or copying authority.

Leave held sources in place. The source owner resolves the identity, accessibility,
freshness or permitted disposition, then supplies a fresh comparison. Review the
map before publication and do not pass held items to portable recovery. The
[offline fixture tests](../../tests/test_inventory.py) cover the two normative
contrasts and edge cases; they do not inventory or qualify any installed source.

## Observed inventory · 2026-12-27

The execution coordinator supplied the dispositions and counts from its read-only
G22 comparison. The fixed trees below provide the per-path reference revision,
Git content identity and mode; the exception tables complete the observed sides.
`G22 checkout`, `G22 bundle` and `G22 stack` are observation labels, not installed
runtime version claims. The checkout scope is the original G22 bundle and tests,
before `tests/test_inventory.py` and `tests/test_drift.py` were added.

```sh
git --no-replace-objects ls-tree -r 1cee710e1f37ba5f7e58c9b853a928dc03bbefc4 -- superpowers-bridge tests
git --no-replace-objects ls-tree -r e36884bdf62fdee593e7de479a0cc78d28e6f065 -- superpowers-bridge tests
git --no-replace-objects ls-tree -r fb6b83b7f40bb269a94d983971bda90d2425e904 -- engineering-stack bin/stack-check
```

In these commands the output columns include Git mode, object ID and path. For an
equal observation, inherit the pinned row's identity and normalized Git mode.
For an exception, use the listed identity and mode instead. A Git object ID and a
SHA-256 of file bytes are different representations, not comparable strings. The
[Python interface](#prepare-the-inputs) expects a shared SHA-256 scheme; this
historical record can retain both kinds of identifiers.

### Published refs, installed bundle and checkout

The published refs' owner is the schema repository maintainer. `tests/*` is
consumed by regression QA; `superpowers-bridge/scripts/*` by Bridge validation;
the rest of `superpowers-bridge/*` by schema loaders, planners and maintainers.
Classification is published source for both refs; a public identity does not
authorize a new promotion.

- **Main → feature:** All 16 main paths not listed as changed below are `equal`
  (retain reference). The seven `diverged` paths are `superpowers-bridge/README.md`,
  `superpowers-bridge/README.zh-TW.md`, `superpowers-bridge/VERSION`,
  `superpowers-bridge/schema.yaml`, `superpowers-bridge/scripts/bridge_guard.py`,
  `superpowers-bridge/scripts/task_dag.py`, and `superpowers-bridge/templates/plan.md`.
  The two feature-only paths are `superpowers-bridge/scripts/skill_contract.py`
  and `tests/test_skill_contract.py`. Review all nine deltas before promotion.
- **Feature → G22 bundle:** Only the 20 `superpowers-bridge/*` rows in the feature
  tree, all `equal`. The bundle owner is the local schema maintainer. The
  installed bundle is the local preflight reference, not evidence of live use.
  No checkout exceptions belong in this set.
- **Feature → G22 checkout:** All 24 feature paths other than
  `superpowers-bridge/scripts/bridge_guard.py` are `equal`. Apply the five
  exceptions below. There were zero ignored paths in scope.

| G22 checkout path | Observed revision / content identity | Mode | Owner → consumer | Classification → disposition |
| --- | --- | --- | --- | --- |
| `superpowers-bridge/scripts/bridge_guard.py` | `G22 checkout` / Git blob `a440f66fdc649c01fe16f97c81befbbceea1f045` (recorded in the [G22 plan](../../openspec/changes/portable-bridge/plan.md)) | `100644` (raw `0664`, verified by coordinator) | Repository maintainer → guard validation | Local experiment → `diverged`; preserve, reconcile in 3.3, not the preflight reference |
| `superpowers-bridge/AGENTS.md` | `c20f07acaf845ff8b417f7e5b718d276e992dda5` / Git blob `7990624d4beb1d42f2cf0fc2195d71ec540f943e` | `100644` | PR #4 owner → bundle maintenance | Separate PR input → `local-only`; exclude from this change |
| `superpowers-bridge/scripts/AGENTS.md` | `c20f07acaf845ff8b417f7e5b718d276e992dda5` / Git blob `1ed07c1e9f4160bb4ec508c4365c2f2544c621d8` | `100644` | PR #4 owner → guard maintenance | Separate PR input → `local-only`; exclude from this change |
| `tests/AGENTS.md` | `c20f07acaf845ff8b417f7e5b718d276e992dda5` / Git blob `9ccc6c47271a5ca9e076a4f23d4722bc49cb482a` | `100644` | PR #4 owner → regression QA | Separate PR input → `local-only`; exclude from this change |
| `tests/test_receipts.py` | `G22 checkout` / SHA-256 `be650cda7c0215ca6007ca814288957c902923ae17c0c006afa7aedaa46f05ff` (G22 plan pin) | `100644` | Repository maintainer → receipt QA | Existing regression → `local-only`; preserve byte-for-byte and reconcile in 3.3 |

### Local reference, installed stack and launcher

Exclude `bin/stack-check` from the 69-path `engineering-stack/*` baseline. The
60 paths not listed as `diverged` below have equal content and normalized Git
mode; retain them as reference candidates. On both sides the role owner is the
stack maintainer. Default consumers by path are the named adapter for
`adapters/<name>/*`, service operators for `systemd/*`, receipt or stack QA for
`test_*`, and the stack CLI and delivery tooling for remaining paths.
These are non-private reference candidates, not publication decisions.

The following table is the complete set of named installed exceptions. The
`G22 stack` observed content identities and raw regular-file permissions were
read back for these 16 paths only. The pinned tree above supplies the reference
identity and mode for divergent rows; `local-only` rows have no reference.
All named rows have reviewable metadata and require owner review before any
recovery or publication of their contents. No baseline path was missing or had a
Git executable-bit change. The launcher is counted separately.

| Logical path | SHA-256 | Octal permissions | Consumer | Disposition |
| --- | --- | --- | --- | --- |
| `engineering-stack/adapters/opencode/README.md` | `73d7f7b069383f3a0682cace2ad4cefab1bb53501c460694244d2c7bed3b730b` | `0664` | OpenCode adapter | `diverged` |
| `engineering-stack/adapters/opencode/gate.test.mjs` | `2af80d3dc0067f615f2ab87600ab392d0a98fb81271d2edd21863b1053e47bd1` | `0664` | OpenCode QA | `diverged` |
| `engineering-stack/adapters/opencode/index.mjs` | `bdab736d64c712dd21060f8e9c3c200b1d88dbecdc5e3aa36b655045a4f5b325` | `0664` | OpenCode adapter | `diverged` |
| `engineering-stack/adapters/opencode/installed-api.mjs` | `f0e08d46a45baf4a6f91e0bd921cdda04410683185e8218d3411dc9177a46625` | `0664` | OpenCode adapter | `diverged` |
| `engineering-stack/gate.py` | `a52146b3316bcd5aa192fa002170b1186e154693da081780156f6e2654aba00f` | `0600` | Stack gate | `diverged` |
| `engineering-stack/verifier.py` | `bba9dd871aa318e33db39a4e95b8408cc522e50d7f444b121f2f38cabc438f0f` | `0664` | Stack verification | `diverged` |
| `engineering-stack/test_bridge22.py` | `771031903627a09f39822f6e756ef92c2c51a3bf6176ced7a76b53ac4f1912ae` | `0664` | Bridge QA | `diverged` |
| `engineering-stack/test_integration.py` | `2e340156bf4feaad5d8e0981bbdff0069b06509b4a4b67004cd73fdbe4967c25` | `0600` | Stack QA | `diverged` |
| `engineering-stack/test_verifier.py` | `a9488108e624e2bd94bd54397e5d066df3304658fda3b5ae759264d4b503bbab` | `0664` | Verification QA | `diverged` |
| `engineering-stack/skill_receipt.py` | `40010af346fecf6bf66037500c393423b0957642a742a91a5e672d8389d1e1ab` | `0664` | Skill receipt | `local-only` |
| `engineering-stack/skill_delivery.py` | `1a0444796a1076e84fcabafb44d001bac47c8699c4880c9490b569d0956a85da` | `0664` | Skill delivery | `local-only` |
| `engineering-stack/qa_delivery.sh` | `3f07cc3ec69207dcddb6919b365c70794f3cc5b084850c176a915904c757f521` | `0664` | Delivery QA | `local-only` |
| `engineering-stack/test_delivery.py` | `956d8bfaf06a8c5b1973ca4400c06db39ad3032efa4a674c8d2dfb012107ecf5` | `0664` | Delivery QA | `local-only` |
| `engineering-stack/test_round.py` | `22c3bfce449ed4f90c4ff41d6c492ee0b36a791e3b86c5e1280c5e5e01b32db5` | `0664` | Stack QA | `local-only` |
| `engineering-stack/test_skill_receipt.py` | `463fe5d6439f8adec8a67769a91bd8ee59e65e38149dfe9a655fce066f509ef6` | `0664` | Receipt QA | `local-only` |
| `bin/stack-check` | `ecde180411042f6c31889a2bbb0a0798f81c75fe73e6635e19491f23ef51f334` | `0700` | Stack CLI | `diverged`; review split policy separately |

The other eight G22 stack additions are accounted for by distinct sanitized
aliases: `held/operator-01`, `held/operator-02`, `held/operator-03`,
`held/operator-04`, `held/operator-05`, `held/operator-06`, `held/operator-07`,
and `held/operator-08`. Each has the same public record: observed revision
`G22 stack`, owner `local operator`, consumer `operator tooling`, classification
`possible-private`, disposition `private` / blocked; no reference, content
identity, mode or location is published. This accounts for all 14 additions
(six named `local-only`, eight private), without making private items recoverable
from the public map.

The `G22 registry` observation (owner: registry maintainer; consumers: native
adapters) counted 570 entries with mismatches for `omo` and `opencode`. Entry
details, identities, modes and locations are withheld. Treat both mismatches as
unresolved and block a qualification claim until the owner reconciles them.
No comparison here establishes live runtime use or authorizes a live change.

## 來源清冊對照

以[規格 `BR-INVENTORY`](../../openspec/changes/portable-bridge/specs/bridge-reconciliation/spec.md#requirement-account-for-every-source-before-promotion)
為準。來源負責人提供經核准的參考與實測中繼資料，使用上方的
`SourceEntry` 與 `compare_inventories` 介面。比較器不會搜尋、讀取或改動
來源，也不會替資料蒐集者驗證範圍、時效或公開權限。請為不可公開的名稱
指定不含身分資訊的公開別名，切勿傳入檔案內容、工作階段匯出或私人摘要。

每個邏輯路徑只有一筆結果。`equal` 比對內容摘要與模式，`diverged` 表示
其中一項不同，`local-only` 表示僅在實測端出現。若參考端明確標記缺少，
但該觀察已過時，應以 `stale-evidence` 標記為 `ambiguous`，不得視為
`local-only`。`missing`、`private`、
`unreadable` 和 `ambiguous` 都會阻擋提升；後三者會遮蔽兩端的中繼資料，
不安全的路徑標籤會顯示為 `null`。保留受阻來源原狀，由負責人確認後重新
比對。`comparison_complete` 只表示已對所提供的非空清冊完成比對，並不代表
已重建或有權提升、複製。公開或交給可攜復原前仍需審查。

### G22 逐路徑證據

上方指令列出固定 Git 版本內的每筆路徑、內容識別碼與模式。相同項目沿用
對應參考列；差異與新增項目以表中列出的實測資料及處置為準。Git 物件識別碼
與檔案位元組的 SHA-256 不可直接互相比對。表內 `Owner → consumer`
表示負責人與使用者；已安裝工程工具組由工具組維護者負責，`Consumer`
欄按元件標示用途。表中權限為實測八進位值，不是正規化的 Git 模式。

執行協調者於 2026-12-27 提供唯讀比對結果：主線對功能分支為 16 筆相同、
7 筆不同、2 筆新增；功能分支與已安裝套件的 20 筆相同。G22 工作目錄
有 24 筆相同、防護程式 1 筆不同、4 筆額外項目，且不含之後新增的測試。
保留防護程式與收據測試，於 3.3 處理；PR #4 的三份指南不納入本變更。

工程工具組有 60 筆相同、9 筆不同及 14 筆新增，啟動器另計。
表內六筆 `local-only` 項目必須經負責人審查；八個 `held/operator-*`
別名代表應留在原處的私人操作工具，不公開其位置、摘要或模式。
登錄共有 570 筆，`omo` 與 `opencode` 有差異，明細不公開，須由負責人
釐清後才能宣稱通過資格驗證。這是本機參考比對，不是執行期驗證。
