# superpowers-bridge v2

[English](README.md) · [繁體中文](README.zh-TW.md)

## Standalone bundle

This directory is a complete OpenSpec schema bundle. No portable `bin/bridge`,
host adapter, repository checkout or skill manager is needed to install and
validate it. This source is a local candidate, not evidence of compatibility,
external adoption or a qualified adapter. Superpowers is separate: schema
validation does not install, load or invoke skills.

1. On an authorized consumer use an approved OpenSpec version and existing
   manager. See the [pinned upstream README](https://github.com/Fission-AI/OpenSpec/blob/288182470c89874d098609396b98ce129ff4d4ab/README.md)
   and [OpenSpec installation](https://openspec.dev/docs/installation). Use
   `openspec init` only for a new project approved for setup; on an existing
   project inspect defaults and active changes first.
2. Before an approved change, identify affected settings and any same-name
   bundle; copy them for backup only with specific prior approval. Copy the
   entire approved `superpowers-bridge/` directory to
   `<project>/openspec/schemas/superpowers-bridge/` or the approved OpenSpec user
   schema directory. On Linux with OpenSpec 2.4.2, the user bundle target is
   `${XDG_DATA_HOME:-$HOME/.local/share}/openspec/schemas/superpowers-bridge/`.
   This is not the skill registry directory below. Do not merge trees or
   overwrite a live installation by default.
3. To opt in by default, set `schema: superpowers-bridge` in the project's
   `openspec/config.yaml`, preserving other settings. Explicit selection wins
   over change metadata, then project default, then engine default. For the
   selected name, project shadows user; the built-in package is the fallback.
4. In the intended consumer run `openspec --version`, `openspec schema which
   superpowers-bridge --json` and `openspec schema validate superpowers-bridge --json`.
   Compare the name and bundle directory in both results. For an existing change,
   compare `schemaName` and `changeRoot` in `openspec status --change <id> --json`,
   not `planningHome.defaultSchema`. Record `VERSION` (bundle release),
   `schema.yaml` version and `source-versions.json` (review pins) separately from
   the installed executable. Native discovery can populate caches; collect in an
   approved context or disposable equivalent, not as an implicit diagnostic action.
5. For an upgrade record known-good versions, selection and the bundle tree identity;
   test the reviewed replacement separately before switching. `openspec update`
   refreshes generated skills, not the executable; preview with `--dry-run --json`
   when supported and do not force changes. Obtain specific prior approval to
   roll back the bundle, pins and settings; after restoring, repeat native
   resolution and validation. To remove with specific prior approval,
   check which changes still select this schema, restore the prior default or
   remove just the adopted setting, and withdraw only the authorized copy.
   Recheck which schema now wins, including lower-priority copies. Keep change
   artifacts, history and unrelated configuration; do not migrate active changes
   or remove other components implicitly.

## Skill contract (2.2)

For new plans keep `Bridge task contract: 2` in both `tasks.md` and `plan.md`,
and `Bridge skill contract: 1` in `plan.md`, above the first checkbox or task.
Use exactly three declarations per literal task ID:

```text
## Task 1.2: Design
- Skills executor: global:db/design, global:testing
- Skills reviewer: global:review
- Skills qa: none
```

These are illustrative IDs. Select real entries at planning time. Explain `none`
in the mapping, separate actual invocation evidence, and hand off by ID and role.
Pass `--require-skills` to every guard command for new work, in addition to
coverage flags. This prevents a missing or removed marker being treated as legacy.
Older plans without skill declarations still work without the flag. Marked plans
are always checked by both the guard and the DAG parser.

Provision `~/.config/openspec/bridge-skills.tsv` on each destination independently
from a trusted revision, never from project input. Each unique row is three
tab-separated fields: `global:<directory below the selected skills directory>`, lowercase
SHA-256 of that revision's `SKILL.md`, and comma-separated allowed roles
(`executor,reviewer,qa`) or `disabled`. Review and refresh pins when updating
the library. Bare names, other origins, links and stale bytes are not accepted.
Validation checks availability of the pinned document for that role here, not
runtime discovery, tool permissions, dependencies or observed use. It never
installs or runs a skill. Recheck on the destination before execution.

The checkout candidate extends the 2.2 standalone reader with an optional
operator-controlled `~/.config/openspec/bridge-library-root`. If absent, the
reader retains `~/.agents/skills`. If present, the file must be a direct,
regular file owned by the current user, not group- or world-writable, and at
most 4096 bytes. Its only content is one ASCII HOME-relative checkout path
(optionally ending in LF): slash-separated components containing only letters,
digits, `.`, `_` or `-`, excluding `.` and `..` and `.agents.remove`. The
reader looks under that checkout's `skills/`; indirect components, invalid or
unavailable mappings fail without falling back. Project settings do not choose
the root. This selection grants no trust: the same independent TSV pins and
role restrictions still apply. The standalone reader checks document bytes,
not the portable registry's helper manifest.

The separate catalog installer can opt into the same checkout with
`--root <relative>`; its checkout must match and its local Git hooks must be
in place. Its default is unchanged, and conflicting existing files must be
rejected rather than overwritten. These are separate controls, not an
installation or switch instruction. This source extension does not modify the
active bundle, catalog, policy or service; replacement requires independently
proven prerequisites and separate authorization.

This bundle connects [OpenSpec](https://github.com/Fission-AI/OpenSpec)
artifacts with [Superpowers](https://github.com/obra/superpowers) planning and
execution discipline. The schema remains prompt guidance, not runtime enforcement.
The source-version manifest selects OpenSpec 2.4.1 for CI and records Superpowers
v7.1.0 as a source reference. Local CLI validation is distinct from hosted CI;
neither establishes end-to-end compatibility or live agent execution.

## Preflight and verification

From an authorized workspace, select an explicit Git repository root, ancestor
base, and existing change directory. No remote is required. Paths are arguments,
not shell fragments; quote them. Replace `<bundle>` with this bundle's path.
For a new plan use both strict flags on every command:

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' preflight --repo '<repo>' --base '<base>' --change '<change>' --require-skills --require-coverage
python3 -B '<bundle>/scripts/bridge_guard.py' candidate --repo '<repo>' --base '<base>' --change '<change>' --require-skills --require-coverage
python3 -B '<bundle>/scripts/bridge_guard.py' verify --repo '<repo>' --base '<base>' --change '<change>' --require-skills --require-coverage
```

Historical plans retain their resolved markers and applicable flags: require
coverage for the historical 2.1 coverage route and skills for 2.2 when applicable.
A marked receipt alone does not establish coverage. Do not migrate automatically,
strip required markers or flags, or retry a failed new contract as legacy.

Preflight requires nonempty brainstorm, proposal, design, tasks, plan and at least
one nested `specs/**/spec.md`. Missing files STOP: do not reconstruct from conversation.
Creating or transferring a workspace requires separate authorization and another
preflight. Tasks use unique `- [ ] 1.1 description` IDs; plan steps reference
those IDs and record test observations and review candidate identity. Use
RED/GREEN for behavior changes; see [pure characterization](#pure-characterization)
for the test-only evidence format.

After implementation run candidate. Put its candidate digest alone in
`verify.md` under `## Candidate`. Under `## Mandatory checks` put exactly the
three lines `- [x] structural`, `- [x] tests`, `- [x] review` when each is
actually evidenced. Under `## Overall Decision`, use only `- [x] PASS` after
all mandatory work and gaps are resolved. Other states are not PASS. Obtain and
record a favorable independent review of this exact candidate and the actual
evidence, then run verify. Write an evidence-based retrospective and
repeat verify with the same repository, base, change and arguments; use both
flags for new work and require complete scoped coverage on both runs. Require the
same candidate and verdict on both runs; stop on failure or drift. If the
inventory covers the retrospective, plan its exclusion and disposition before
candidate freeze, using the conditions below. Before preflight create
`candidate-manifest.json` in the change, for
example `{"paths":[{"path":"src/new.py","state":"present"},{"path":"src/old.py","state":"absent"}]}`.
Paths are explicit repository-relative files, including relevant ignored files.
Preflight permits planned additions to be absent and planned deletions to exist;
candidate and verify require present files to exist and absent paths not to exist.
Existing parent components cannot be symlinks. The preflight digest is provisional.
Do not list reports or files within the change. The owner and reviewer must
check manifest completeness. On the historical route, omitted files and future
additions are not detected; coverage-aware checks reconcile the authorized scope and
fails on known omissions or uncertainty, not on unspecified out-of-scope files.
Base, HEAD, manifest, named files and required planning/specs are bound. Symlink
components and unsupported file types are rejected. Post-verification reports
are excluded. When the inventory covers the retrospective by file or directory,
creating it after the candidate preserves identity only when it is a regular file at
this change's exact retrospective path, explicitly excluded with a disposition
`before: absent` and `mode: null`, absent from the index including intent-to-add,
and no other bound inputs drift. Other cases can invalidate or block the candidate.
Changes to covered bytes invalidate the digest. The guard checks formats and freshness, not whether tests ran, whether
review was independent, semantic completeness, or human acceptance.

`evidence.json` is a separate self-report, excluded from the digest to avoid a
cycle. Required shape (replace example values, and create one task record per
task ID):

```json
{"candidate":"<digest>","tasks":[{"id":"1.1","plan":"1.1","red":{"command":"test command","outcome":"expected_failure","details":"expected assertion"},"green":{"command":"test command","outcome":"passed","details":"all checks passed"}}],"structural":{"command":"validation command","result":"pass"},"review":{"reviewer":"independent reviewer identity","status":"pass","candidate":"<digest>"},"unresolved":[]}
```

RED and GREEN outcomes require these exact enums. Existing `details` records
remain supported: a reported RED must identify an expected assertion failure,
and recognized execution reports must agree with the outcome. For example,
`Ran 12 tests: 12 passed, 0 errors` is valid GREEN but `Ran 0 tests, OK` is not.
The legacy `passed; asserted existing SQLite error: no such table: example`
spelling remains readable; `asserted` does not turn a runner failure or a skipped
run into a domain observation. The guard recognizes common execution summaries
and assertion reports, not the meaning of arbitrary legacy prose. Within a
single observation, it reconciles recognized totals, result counts, status,
and exit codes, including multiline `unittest` output and recognized `pytest`
summaries with or without separators or elapsed time. `no tests ran` or zero
collection contradicts a reported run. Positive collection is compatible with
valid results in the same observation, but cannot establish execution on its own.
Reported execution cannot exceed the selection, or collection minus deselections
when no selection count is shown. Reported collection errors or skips are invalid.
Warnings and deselections do not count as test results. A pass tally without a
failure tally cannot support RED, even with an assertion and no explicit total.
A reported `0 errors` does not negate a failure, skip, or nonzero exit. These
checks also apply to both observations of pure characterization.

For new evidence, prefer `execution` in place of `details`. Put the conclusion
of the runner in `execution` and the optional domain observation in `observation`:

```json
{"command":"python -m unittest test_example","outcome":"passed","execution":{"state":"completed","tests":12,"passed":12,"failed":0,"errors":0,"skipped":0,"exit_code":0},"observation":"One case asserted SQLite error: no such table: example"}
```

The completed run needs a positive, consistent test count and no errors or
skips. `passed` requires every test to pass and exit code zero. For
`expected_failure`, report exactly one failing test, a positive exit code,
and a nonempty `assertion` object in `execution` with distinct `expected` and
`actual` strings. The optional `observation` never replaces an execution field
or the RED assertion. Both observation forms are self-reports; the guard checks
their consistency, not whether a command ran. Independent review checks the
actual runner output and assertion. Plan headings may be `## Task 1.1` or `## Task 1.1: Title`, with no uncompleted plan
checkboxes. The guard rejects conflict markers such as FAIL and NOT VERIFIED in
the verification report; use separate records for prior failed attempts. JSON
records remain assertions requiring independent examination. Individual files
are bounded to 4 MiB. The legacy guard fence syntax allows 0–3 leading spaces.
Marked artifacts require fence openers in column 0.

### Pure characterization

Use `- Test evidence: characterization` in a marked task microcontract only for
a task that adds or updates tests/fixtures for behavior already present at the
explicit Git base. Never use it for a behavior change, a mixed test/implementation
task, or a linked rule scenario. Such tasks still require genuine RED/GREEN.
Legacy plans retain the existing format; ordinary marked tasks need no new field.

Declare the exact test/fixture files in `Write paths`, give each exclusive
ownership, and list them in `candidate-manifest.json` as `present`. `planning`
checks ownership without a manifest and rejects both exact and ancestor/descendant
overlaps involving characterization. It reports both paths, task IDs and owners.
The Git-backed guard phases also check manifest coverage and declared `present`
states; `candidate` and `verify` require those files to exist. In a mixed
candidate, map every manifest path to a task and put behavior changes in separate
RED/GREEN tasks. Run the same command with identical test and fixture content
against the implementation at the explicit base and at the candidate. Both
runs must pass. Record each using `execution` and optional `observation`, or
the compatible `details` wire. Example using the legacy observation wire
(the outer evidence object still binds the candidate and the other checks):

```json
{"id":"1.1","plan":"1.1","characterization":{"base":"<resolved Git base commit>","baseline":{"command":"run the fixture test","outcome":"passed","details":"observed existing result"},"candidate":{"command":"run the fixture test","outcome":"passed","details":"observed same result"}}}
```

For a candidate with characterization tasks, add `"characterization_tasks":["1.1"]`
to `review`, listing exactly those task IDs. The independent reviewer checks
the complete delta, test-only scope, unchanged asserted behavior, and both
actual results before giving `pass`. The guard checks the typed records,
declared paths and identity; it does not execute the command or infer that a
path or its delta only contains tests. Missing scope or proof blocks acceptance;
do not manufacture a RED for observed existing behavior.

Map skills to observed native names, e.g. `brainstorming` or
`superpowers:brainstorming`, and record actual invocation. Supported subagent
mode requires authorization; inline mode still needs TDD and review. Discovery
alone is not proof of loading or behavior. Commits, new workspaces, installs,
archive, release, PR, push and merge require separate authorization. Archive is
not human acceptance or release. Optional checks cannot replace mandatory checks
without owner approval.

## Planning with task microcontracts

Decompose, review, and refine the plan before execution. Give each task one
outcome a reviewer can verify independently, and keep its supporting steps with
it. `tasks.md` stays the canonical checklist. Keep its stable IDs and proven
progress; give newly split work new IDs, update affected references in both
artifacts, and revalidate. No per-task files or separate tracker are needed.

New plans and task indices each keep one visible, unindented
`Bridge task contract: 2` line, before the first task or checkbox. Under each
`## Task X.Y` or `## Task X.Y: Title`, fill these top-level fields as in the
template:

- `Outcome`, `Owner/resolver`, `Acceptance`, `Stop` and `Resume` require concrete
  text. Name who owns the outcome or resolves open decisions, the check that
  proves the complete outcome, when to stop, and what allows resumption.
- `Inputs` records required inputs outside the task graph, or `none`.
- `Depends on` lists prerequisite IDs, or `none`. Use one `Needs: ID => output-id`
  per prerequisite and match its `Produces` identifier exactly. A root instead
  has one `Needs: none`. `Produces` is one identifier for the delivered output;
  describe the output in `Outcome`.
- `Write paths`, `Exclusions`, and `Shared resources` are comma-separated lists,
  or `none` when empty. Paths are exact repository-relative names, with letters,
  digits, `.`, `_`, `@`, `+`, or `-` in slash-separated segments; no absolute
  paths, traversal, or globs. `Exclusions` limits this task's writes. Resource and
  output IDs start with an ASCII letter or digit and may also contain `_ . : -`.
  Each path or identifier is limited to 1,024 characters.
- `Trace: REQ-id => DEC-id` covers each active requirement the task implements;
  `Trace: DELTA-id => DEC-id` covers each removal or rename. Use the
  [spec template](templates/spec.md) for stable IDs, including nonmaterial
  requirements. Every active requirement and native removal or rename needs a
  task trace. A pure removal or rename does not invent an active requirement.
- `Profiles` lists exactly three keys in executor, reviewer, QA order;
  preferences do not identify actual models. Declare `Check` as one or more
  unique literal test targets and `Semantic review: independent`. The reviewer
  compares decisions, task outcomes and contrasts, not just structural IDs.

Fenced examples and HTML comments do not count. In marked artifacts, HTML
comments and inline code must open and close on the same line, and raw HTML
blocks are rejected. Use a fence for multiline examples or literal HTML
comment delimiters. Open each example fence in column 0, without indentation.
Outside comments and fences, marked artifacts reject backslash-escaped comment
delimiters and comment delimiters in inline code or after an unmatched backtick
run on the same line. In a marked plan, use an unindented `-` for each task microcontract field;
spaces or tabs around field names do not change which field is declared.
In `tasks.md`, use only top-level `- [ ] X.Y Description` entries
with the supported checkbox states; alternate list markers and nested task
checkboxes are rejected. Documentation list items such as `- [Design](design.md)`,
`- [Design](design.md "Design notes")`, and `- [Design][notes]` do not create tasks.
Define `notes` as a Markdown link reference; the checker does not resolve link
destinations. The checker also rejects blank prompts, placeholders such as `TBD`,
and conflicting declarations.
Before handing off a new plan and after refining it, run the Bridge planning
check. For managed changes also run `openspec validate <change-id> --strict`;
native delta validation and Bridge structural validation do not substitute for each other.

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' planning --change '<change-dir>' --require-skills --require-coverage
```

Without rule opt-in, contract 2 still checks requirement and delta traces in the
specs as well as the plan and tasks. No candidate manifest is
needed. When a spec uses `Rule reference`, or coverage names a guard-bound
canonical input outside its inventory, provide the containing Git root:

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' planning --repo '<repo>' --change '<change-dir>' --require-skills --require-coverage
```

For an existing marked pre-2.1 plan not requesting coverage, omit
`--require-coverage`; do not migrate it implicitly or treat a missing or invalid
required declaration as a legacy fallback. For `project --phase planning`,
use the same `--repo` and applicable flags as the successful
planning receipt, along with its current snapshot and confirmed holds.

The resolved bundle's `scripts/bridge_guard.py --help` defines the CLI.
`planning` requires a supported marked task contract; historical contract 1 and
unmarked legacy are distinct from the new contract 2.
Add `Bridge rule contract: 1` only when the change involves material rules.
Unknown or duplicate
markers fail wherever the contract is read. `preflight`, `candidate`, and
`verify` also validate marked plans against `tasks.md`; candidate identity still
binds the original bytes. For marked plans, `verify` requires visible report
sections and rejects unfinished plan checkboxes on ordinary Markdown list items,
including nested items. Existing unmarked plans retain their legacy guard and
projection behavior. There is no automatic migration. A structural pass does
not prove the inputs exist, that claims are complete, or that a plan is approved.

The agent selects the rule contract when two interpretations would change an
outcome, permission or acceptance criterion. A wording change with no such effect
needs no declaration. Use the existing requirement: distinguish what a source
shows from who decided what should happen. New behavior need not have a baseline.
Give the expected outcome and a nearby case requiring a different answer.
Keep REMOVED Reason/Migration and RENAMED FROM/TO intact. A pure rename
adds no rule. For a removal or cross-cutting change, specify any changed outcome
in the affected surviving capability and reference the shared decision.

- Under `### Requirement:` write bare lines `Rule: BR-LIMIT` and `Decision: approved`
  (or `proposed` / `blocked`). Every visible `#### Scenario:` in a material
  requirement needs exactly one unique, bare `Scenario ID: AC-OVER` line. This
  includes the boundary case and scenarios in a consuming requirement. A prose
  line like `Decision: keep the existing copy` does not opt in a requirement
  without rule or scenario metadata. The exact values `approved`, `proposed`,
  and `blocked` are reserved declarations and require a `Rule`. For a shared definition use
  `Rule reference: BR-LIMIT => policies/limits.md#limit` instead of redefining it.
  The target must be a regular Markdown file outside the change in the same repo;
  its `### Requirement: Limit {#limit}` must define that rule and decision directly.
  The guard binds the referenced file's bytes. An ordinary citation or URL may
  explain provenance but is neither resolved by this wire nor proof of behavior.
  If the same change also modifies the defining capability, put the full
  requirement under `## MODIFIED Requirements` in `specs/<capability>/spec.md`.
  Other capabilities still reference the anchored baseline, for example
  `Rule reference: BR-LIMIT => openspec/specs/<capability>/spec.md#limit`.
  The guard uses the modified decision and scenarios only when the baseline
  capability path, the full case-sensitive requirement heading (including
  `{#limit}`, after trimming), and the BR ID match. It still binds both files
  to the candidate. Preserve the scenario names OpenSpec requires for archive
  or use its removal workflow; the guard checks scenario IDs and coverage for
  the effective rule, not whether OpenSpec will apply the delta.
- In `plan.md` add `Bridge rule contract: 1` alongside the task marker. Under each
  materially linked task use one bare `Rule scenario: BR-LIMIT => AC-OVER` per pair
  and one `Rule readiness: ready` or `Rule readiness: blocked`. Cover every local
  declared scenario. Record a shared gap once: resolver, affected IDs and what
  permits resumption. A proposed or blocked decision blocks its tasks; no status
  grants execution. Leave blocked tasks unchecked.
- Ask: could incompatible implementations both pass these scenarios? Would the
  implementer have to invent policy? If either answer is yes, refine the affected
  decision or scenario. For each pair, test the approved outcome with TDD and link
  observed RED/GREEN to this candidate. In the task’s `evidence.json` record add
  `"rule_scenarios":[{"rule":"BR-LIMIT","scenario":"AC-OVER","proof":"policy_test"}]`,
  one entry per pair. Characterization alone cannot prove intended policy.

Before dispatch use the qualified projection below: it incorporates the guard's
`rule_blocked_tasks`, confirmed decision holds and their transitive consumers
before selecting a batch. A localized rule block can pass planning but prevents
final verification. Independently check actual inputs, reservations and grants.

Execution consumes and rechecks the approved plan. If a material input, decision,
or scope is missing, return the affected front to planning for refinement. Keep
unaffected work eligible when independently ready, free of conflicts, and
authorized; do not bypass a failed guard. Neither checker replaces Superpowers
or native orchestration.

## Qualified coverage and projection

Before freezing, plan the retrospective's exclusion and disposition when its
path is inventoried; follow [Preflight and verification](#preflight-and-verification)
for Verify → retrospective → repeat Verify and the applicable conditions.

For a new coverage-aware plan, add the visible `## Candidate coverage` section
and version-1 JSON from the [plan template](templates/plan.md). Each slice names
stable task IDs, literal inventory boundaries, mandatory read-only inputs, exact
outputs and justified exclusions; where necessary use owner-bound dispositions as
described in the template. Inventory and reads do not grant write authority.
The guard reconciles base, HEAD, index and worktree within the declared boundary;
it cannot establish completeness outside it. Preflight may report `planned` for
correctly declared future additions or deletions. Candidate and Verify need
`complete`; known omissions yield `incomplete`, while unresolved ownership,
inventory or drift yields `indeterminate`, including any known omissions. Verify
binds the result to the candidate and independently supplied evidence; it does not
execute tests or authenticate a reviewer.

Spec discovery is bounded to 8,192 visited entries (including unselected siblings),
depth 32, at most 512 specs and 32 MiB aggregate; artifact files are at most 4 MiB
each. A bound or unstable input fails closed, not a proof of absence. Resolved
canonical guard inputs need no duplicate manifest entry. A characterization task's
ID, owner and exclusive test/fixture write paths are different facts; mandatory
read-only inputs do not become writes. Characterization never substitutes for a
behavioral RED/GREEN or linked rule proof.

Run the matching guard phase first with both flags for new plans; Apply uses
`preflight --repo <repo> --base <base> --change <change> --require-skills --require-coverage`.
After successful marked `planning` or `preflight`, take that receipt's snapshot ID.
The decision owner must reconcile holds for that exact change, phase and snapshot.
Then use the resolved bundle (substitute real paths and IDs):

```sh
python3 -B '<bundle>/scripts/bridge_guard.py' project --phase preflight --repo '<repo>' --base '<base>' --change '<change-dir>' --require-skills --require-coverage --snapshot '<snapshot-id>' --holds-for '<snapshot-id>' --hold '<task-id>' --format ascii
```

Omit `--hold` only when the owner has confirmed the set empty. Missing, unresolved,
stale or mismatched confirmation means no usable front; do not stamp old decisions
with a new ID. For a planning receipt use `--phase planning` and its corresponding
inputs. `mermaid` and `json` render the same projection. The guard phase runs again;
stale snapshot, failed preflight or invalid inputs stop the whole route. The projector
removes rule blocks and holds before selection, retains `[~]` reservations, and
does not modify DAG edges. Its front is advisory, not authorization or acceptance.

For Apply, only a successful unmarked legacy preflight with no 2.1 requirement and explicit
`projection_mode=legacy_unqualified` permits the historical `task_dag.py` view below.
It has no qualified snapshot or usable Apply batch. Missing coverage, malformed or
unsupported declarations, and failed qualified projections never fall back. The
fork is the producer; adapting an external consumer and proving its installed pin
are separate work, not implied by these instructions.

## Task dependency projection

For each task section headed `## Task 1.2` or `## Task 1.2: Title` in
`plan.md`, write exactly one top-level line in one of these forms:

```md
- Depends on: none
- Depends on: 1.1, 1.2
```

The second form lists existing stable task IDs separated by comma and space;
use it instead of `none`, not alongside it. For example, this excerpt shows
just the dependency lines in two task sections:

```md
## Task 1.1: Prepare input
- Depends on: none

## Task 1.2: Consume input
- Depends on: 1.1
```

The DAG is derived from the plan and task checkboxes, not a new source of
authority. For multitask work, present the ASCII DAG, a task table, and the next
front by default. The standalone DAG can also inspect a supported marked plan as
an unqualified diagnostic: it has no current guard or confirmed holds and is not
an Apply fallback or a usable qualified batch. The same command renders the
historical view on the explicitly unqualified legacy Apply route:

```sh
python3 -B "<bundle>/scripts/task_dag.py" --change "<change-dir>"
python3 -B "<bundle>/scripts/task_dag.py" --change "<change-dir>" --format mermaid
```

The generator writes to stdout only by default; it does not update the plan,
checkboxes, or other files. On resumption, recompute from the current sources;
show the view again only if dependencies, checkbox state, or the next front
changed. A missing dependency line in a
legacy plan means unknown, not `none`; a declaration inside an HTML comment
does not count. The legacy DAG also reads described task checkboxes with up to
three leading spaces; marked plans still require top-level task checkboxes.
A checked `[x]` records task state, not acceptance, authorization, or proof of
safe parallelism. Even independent graph nodes can conflict over files or other
resources: check those conflicts and grants separately before dispatch. In the
ASCII table, `checked` means marked with consistent declared predecessors;
`ready` means an open checkbox with all declared ancestors consistently marked;
`blocked` means a predecessor is unsatisfied; `unknown` means no declaration;
`inconsistent` means marked despite an unsatisfied predecessor. In the legacy
view, `Next front` lists all `ready` IDs and makes no resource claim. `[~]`
neither proves execution nor releases a successor.

For qualified marked plans, `Dependency ready` shows all ready IDs. `Declared conflicts`
reports shared write paths (including a declared path and its descendants) and
shared resource IDs across tasks, separately from DAG edges. `Next front` is a
deterministic batch: exclude confirmed holds, rule blocks and their consumers,
reserve all `[~]` claims, then consider remaining ready IDs in numeric
order and skip any that collide with a reservation or a selected ID. Mermaid
reports the same batch and collisions as comments, never as edges. The batch
covers declared conflicts only. Read the plan and check actual inputs, claims,
and grants before dispatch. Both tools use regular UTF-8 artifacts of at most
4 MiB each and refuse symlinked artifacts and special files.

## Migration from v1

Version 2 changes the verification format and adds the guard. Preserve existing
consumer artifacts and history; do not overwrite or delete them automatically.
With owner authorization, update the bundle and migrate active change task IDs,
plan evidence and verification into the v2 format, then run preflight afresh.
Do not reinterpret old empty or absent FAIL checkboxes as PASS. Installation and
upgrade actions are outside this guidance and require their own authorization.
Earlier v2 string-only manifests and result-only test records must migrate to
the explicit final-state entries and outcome fields above.
