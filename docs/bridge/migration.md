# Bridge adoption and migration rehearsal

[繁體中文](migration.zh-TW.md) · [Adoption rules](../../openspec/changes/portable-bridge/specs/bridge-adoption/spec.md) · [Task contracts](../../openspec/changes/portable-bridge/plan.md#task-52-rehearse-cross-host-adoption-and-recovery)

## Status and boundary

Task 5.2 covers **offline rehearsal only**. The [simulator](../../bridge/transition.py)
uses in-memory Git and filesystem records. It does not run Git, inspect a real
checkout or HOME, contact a host, install or remove tools, or authorize any
operation. Fixture success is not live cross-host acceptance. The six host
reports have no qualified live combination. The [benchmark](benchmarks.md)
supplies a protocol and a synthetic two-composition control (144 pairs), not
measured savings. No cutover, upstream change, clone, consumer reconfiguration
or cleanup is released.

## Reproduce the rehearsal

From the repository root, use the [official Linux sandbox](../../tests/README.md).
The following runs its exact discovery recipe once per focused file. Stop if
namespace setup fails; never run the fixtures directly on the host.

```sh
(
for check in test_adoption.py test_transition.py; do
  /usr/bin/timeout 120 /usr/bin/bwrap --unshare-all --die-with-parent --new-session \
    --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind /lib64 /lib64 \
    --ro-bind "$PWD" /src --proc /proc --dev /dev --size 67108864 --tmpfs /scratch \
    --chdir /src --clearenv --setenv HOME /scratch --setenv TMPDIR /scratch \
    --setenv XDG_CACHE_HOME /scratch --setenv PATH /usr/bin:/bin \
    --setenv PYTHONDONTWRITEBYTECODE 1 /usr/bin/python3 -c \
    'import os,resource; resource.setrlimit(resource.RLIMIT_CPU,(25,25)); resource.setrlimit(resource.RLIMIT_AS,(536870912,536870912)); resource.setrlimit(resource.RLIMIT_NPROC,(32,32)); resource.setrlimit(resource.RLIMIT_FSIZE,(10485760,10485760)); os.execv("/usr/bin/python3",["python3","-m","unittest","discover","-s","tests","-v","-p",os.sys.argv[1]])' \
    "$check" || exit "$?"
done
)
```

Keep each command, exit status, policy-test ID and exact candidate in the
review record. [`test_adoption.py`](../../tests/test_adoption.py) rehearses clean
and upgraded settings, removal, interrupted installation and guarded recovery.
The fresh consumer gets the same literal task IDs, material contrasts and
candidate decision without conversation history. A separate fixture scope
binds the destination session and allowed effects. A reviewer distinct from
the planner and executor reads back the result; first Verify, retrospective,
and second Verify retain one candidate and verdict and separate receipt IDs.
[`test_transition.py`](../../tests/test_transition.py) checks source parity,
clone, rename before creation, and minimal activation, with failure,
interruption, late writes and no-overwrite controls. Its benchmark comparison
uses the real protocol with synthetic observations. Each simulated consumer's
skill and pin readback must match the frozen expectations, not merely report
a skill or a matching subset of pins.

### Before allowing clone or switch

- **Upstream (`AC-UPSTREAM-STOP`):** Whether proving a merge or no-delta
  parity, compare the actual active tree with the Git-local and reviewed
  tracked bytes. A missing or changed tracked file (including a skill or its
  reference), duplicate or ambiguous path, or an active extra without an
  explicit `exclude`/`retain` disposition holds the gate without effects.
  Classified extras stay in the original tree; they do not enter the clone.
- **Switch (`AC-SWITCH-STOP`):** Before rename or directory creation,
  compare current activation expectations to the frozen bootstrap allowlist,
  mandatory skill IDs and pins. The simulator's allowlist must contain
  exactly four logical files with non-whitespace content: `AGENTS.md`
  (instruction entry), `policy.md` (mandatory policy references),
  `bootstrap.md` (Superpowers/Bridge bootstrap) and `catalog.md` (catalog
  lookup). Missing, substituted, duplicate and extra paths, including the
  full catalog or skill documents, are refused. These names are a fixture
  convention, not a real filesystem mapping.
  Each unique mandatory `global:<id>`, including nested IDs, must resolve to
  `skills/<id>/SKILL.md` in the verified simulated clone. That document
  must have a pin matching its exact nonblank bytes; a catalog entry or
  matching consumer claim is not enough. The other tracked `skills/` files,
  including references, still require matching pins. Missing, invalid or
  changed expectations hold with all trees untouched. This checks
  prerequisites only; actual bootstrap, consumer and benchmark observations
  are still required at activation.

## Operation release matrix

The checks below name the focused rehearsal file; the command above supplies
the full sandbox. A pass only qualifies the simulation. Record the real proof
separately, under the named owner, before requesting a release of any row.

| Operation / owner | Offline command selector and ceiling | Live gap, recovery and required readback |
| --- | --- | --- |
| Clean install, upgrade, remove / release and host owners | `-p test_adoption.py`; simulated setting change only | Pin the reviewed manager, binary, bundle, plugin and selection. Snapshot authorized settings and references. Compare clean/upgrade resolution, validation and actual fallback after removal; original tools and unrelated settings must work. Restore only the prior owned entry if unchanged, otherwise retain the unique data and hold. |
| Cross-host plan → consume → execute → review → Verify twice / release owner, scoped executor, independent reviewer and verifier | `-p test_adoption.py`; simulated delivery, scope and readback only | Authorize an isolated fixture, not the operator's active environment. Start the second host fresh with no transcript. Independently reproduce IDs, contrasts and decision; read back scope/effects, review and both Verify results on the same frozen candidate. Missing consumer, stale candidate or missing evidence holds; never expand the scope to make it pass. |
| 5.3 upstream parity or PR / library owner, authorized Git operator, independent reviewer | `-p test_transition.py`; simulated inventory, PR and tree readback | Classify unpushed commits, staged, unstaged, untracked, ignored, linked and unique items. Authorize the exact eligible commit/PR scope; record checks, merged default-branch identity and matching skill **and reference** bytes (also after squash), or prove no-delta parity without an empty PR. Recheck late changes. Open PR, mismatch or unclassified private state holds clone; leave the active tree alone. |
| 5.4 independent clone / workstation operator, reviewer | `-p test_transition.py`; simulated clone/readback | Resolve the exact remote and destination through trusted mappings. With a separate clone grant, check vacant destination, capacity, independent directory identity, effective origin, approved revision, tracked bytes, catalog inputs and clean status. Collision, changed revision or failed readback: stop, retain both directories if cloning started, and do not adopt, reuse or clean the destination by inference. |
| 5.5 preserve → create / workstation operator, consumer owners | `-p test_transition.py`; simulated order and guarded recovery | Approve and quiesce the paired 5.5/5.6 window; inventory services, watchers, hooks, launchers, catalog, harnesses, absolute paths and instructions. Recheck parity, identity/ownership, links, mounts, space, unique state and preservation-name absence. Observe old identity and bytes at `.agents.remove` **before** creating a distinct real `.agents`; keep the projects clone untouched. If creation is interrupted, keep consumers stopped and restore only with explicit recovery approval, an unchanged preserved tree and a vacant original path. |
| 5.6 activate and recheck / workstation operator, harness owners, independent QA | `-p test_transition.py`; synthetic benchmark and continuity only | Approve only minimal instruction entry, mandatory policy references, Superpowers/Bridge bootstrap and catalog lookup. Rebind consumers to trusted sources; observe each fresh client, both language lookups, exact pins, mandatory skills and justified `none`, resolved direct/legacy links and no reads from `.agents.remove`. Compare against a measured baseline with the same compositions. Broken links, stale consumers or new data: hold, quiesce and keep both trees. No automatic deletion or reversal. |

The operator's logical mapping is active `~/.agents`, preserved
`~/.agents.remove`, and independent clone `~/Backup/Projetos/agents-global`.
These are not portable task identities. The clone is not a copy, move,
worktree, symlink or parallel runtime. Recheck all identities just before each
separately authorized effect. No task grants deletion, a second backup, or
disposition of original or newly written unique data.

## Host operation ceilings and next proof

The release owner requires proof for each exact composition and operation
using the [4.1 controls](compatibility.md). L1 is local contract evidence and
L2 is projection, not permission or live delivery. No row below has a live
level. Overlap in operation names or version labels does not transfer proof.

| Host / operation | Current ceiling | Separate proof needed before release |
| --- | --- | --- |
| [OmO/Senpi](omo.md): read-only `bridge`; direct, nested, parallel and delegated native `edit` | Offline projection/query contract; offline edit checks only. Synthetic OmO controls are not live qualification. | Bind the actual route, callback order, assignment and checked/final/result. A later rewrite observed by `tool_call_ready` cannot be vetoed there. Qualify each placement separately; `apply_patch`, shell and other writes cannot borrow edit coverage. |
| [OpenCode/OpenChamber](opencode.md): local native `edit`, `write`, `patch`, `read` | Offline decoded target/executor checks only. Unknown backend, `skill://`, shell and resumed/other routes remain opaque. | Independently confirm the actual server connection, decoder and retained final executor at the observed workspace and target; prove the whole patch is held before execution and native refusal stays intact. |
| [Codex](codex.md): direct synchronous local `apply_patch` | L1 offline; eventless continuations, shell and parented/remote routes unqualified. | Verify loaded/trusted matcher, runner policy, complete checked operands and no later rewrite. Observe actual native refusal and zero-effect refusal; scope any gap separately. |
| [Hermes](hermes.md): bound local `write_file` | Offline session and checked/final/result seam; no live control. | Observe actual session, request and plugin order and a final pre-effect seam that honors refusal; a post hook or a reused session is insufficient. |
| [AGY](agy.md): manifest, read-only projection, local file fixture | L1 manifest; separately offline L2 projection. No controlled write when callback is unproven. | Verify version-specific callback loading and provenance, final/result correlation and failure behavior; hold protected writes without the actual pre-effect seam. |
| [DSH](dsh.md): direct local `write` | L1 offline; no final event proven, no remote/nested/parallel route inherited. | Bind `workingDirectory.ensure` readback and actual `fs-local` provider/root/target, intent listener ordering and native result. Prove the final effective operand and effect boundary. |

## Obtain proof without granting it here

1. Request a new scoped mandate from each operational owner: exact candidate,
   composed versions/backends, actual bindings, target, operation, time window,
   independent reviewers and allowed recovery. Use a disposable, independently
   authorized environment first. The [installation guide](guide.md) describes
   normal setup, diagnostics and removal; this runbook is not an installer.
2. Resolve the installed reference and current plan/snapshot separately, read
   back exact pins and classify missing consumers or untested combinations.
   For each actual host row acquire independent positive, pre-effect refusal
   (no executor entry and zero effects) and native-refusal controls, then
   separate end-to-end evidence. Requalify on drift. Acquire comparable
   benchmark observations without substituting synthetic pairs or treating
   incomplete usage as savings.
3. Keep `policy_test` attribution and genuine rehearsal RED/GREEN with the
   actual 5.2 implementation owner, test IDs, paths, commands, results and
   candidate. Structural references must identify that owner and do not
   supply live evidence. If the installed reference cannot represent the
   real evidence under its existing contract, hold rather than invent edits
   or copy results as though the operator ran them.
   The [3.3 callback](../../openspec/changes/portable-bridge/plan.md#task-33-reconcile-independent-evidence)
   provides a separate proof route for a non-characterization executor with
   **zero declared writes in this repository** and exact, nonempty validated
   rule/scenario links. The coordinator must independently qualify the live
   sources and expect the literal task, operation, target, approved revision,
   and both action and readback results. Record the separate scoped grant
   before the nested action; finish required skill exercise before that
   action starts. Obtain the separate nested readback after action completion
   and before executor result and freeze. Reserve the grant and receipt IDs
   for this attempt only. Require independent review, QA, first Verify,
   retrospective and second Verify on the same candidate, carrying the exact
   first-pass receipt and preparation into the second Verify. The callback
   neither grants authority nor releases 5.3–5.6.
4. Have the release owner compare the matrix against actual scope, known
   residuals and tested rollback, then explicitly record release or hold.
   If interruption or unique data makes safe reversal uncertain, stop affected
   consumers, preserve every tree, and request a non-overwriting procedure from
   the owner. A successful startup cannot authorize cleanup.
