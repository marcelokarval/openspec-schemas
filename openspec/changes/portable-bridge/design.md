## Context

Planning baseline, 2026-12-27: `main` at `1cee710` (2.1), feature `e36884bdf62fdee593e7de479a0cc78d28e6f065` (2.2), local `fb6b83b` with `engineering-stack` and `bin/stack-check`. Earlier comparison: 20/20 installed bundle files matched the feature commit, not necessarily its dirty checkout. The stack comparison found 9 differing files out of 69 plus 14 additional files and a different launcher. The worktree also contains a guard experiment, untracked receipt tests and pilot material. Recount before integration; these observations are not an import list.

The [2.2 contract](../../../superpowers-bridge/README.md) pins documents, not observed use. The [pilot](../../../docs/validation/2026-11-26-piloto-regras/adoption-summary.md) covered authoring, fresh consumption and editorial controls, not end-to-end execution. The six deltas follow the [spec template](../../../superpowers-bridge/templates/spec.md).

### Reference for this change · 2026-12-27

- Owner: the fork maintainer. OpenSpec 2.4.2 resolved the repository root and `openspec/changes/portable-bridge/` in repo-local mode. Both the [project default](../../config.yaml) and the winning [change metadata](.openspec.yaml) select `superpowers-bridge`. Check `schemaName` and `changeRoot` in `openspec status --change portable-bridge --json`, not the engine fallback `planningHome.defaultSchema`.
- `openspec schema which superpowers-bridge` resolved the **user** bundle, release **2.2.0**, schema version **2**. Its 20 files matched the complete `superpowers-bridge/` tree `c7c4744146ce512b28720eca6f4571ad3e92cf5e` at the feature commit above, byte for byte. The [review pins](../../../superpowers-bridge/source-versions.json) target OpenSpec 2.4.1 and Superpowers v7.1.0; they are not runtime observations.
- Recheck the resolved file set and bytes against that tree before reuse. Run planning and projection with `scripts/bridge_guard.py` from that resolved bundle only. The checkout guard differs and is a development candidate, not the authority for its own review. On drift, stop for maintainer reconciliation rather than switching validators.
- [Tasks](tasks.md) and [contracts](plan.md) moved together. Historical or independent designs in `docs/superpowers/` are not a mirror. Recompute the planning snapshot at the resolved location; a receipt from the old directory cannot bind holds here.

## Goals / Non-Goals

Make a task portable across model, session and host without losing its evidence requirements. Keep the schema installable on its own. Do not replace upstream engines, build a scheduler, encode machine trust in project files or promise universal interception. `3.0` is a working target, not a release or a mandated incompatibility.

## Decisions

The maintainer's approval on 2026-12-27 is the source for the **target behavior** of the `BR-*` rules in the six deltas. It supersedes direct movement of the library. File layout, profile keys and fixtures below are implementation design choices. Runtime truth, execution grants, model availability and actual test outcomes cannot be inferred from this record.

### D1 · Single source and lifecycle

The principal harness interprets intent; the Bridge qualifies its route. Superpowers supplies methods, OpenSpec manages registered changes, the portable core checks invariants, the host owns permissions and dispatch. No special pilot name, session title or UI is required. Gates are predicates, not 30 mandatory model calls:

| Gates | Required result | Consumer |
| --- | --- | --- |
| G00–05 | 00 mandate; 01 route; 02 authoritative context; 03 unknowns; 04 acceptance contrasts; 05 decisions and brainstorm | Planner |
| G06–12 | 06 brainstorm; 07 proposal; 08 design; 09 specs; 10 rule/scenario coverage; 11 task index; 12 microcontracts | Author and validator |
| G13–17 | 13 resize independently reviewable units; 14 DAG and contention; 15 skills; 16 model profiles; 17 host compatibility | Resolver |
| G18–21 | 18 structural checks; 19 semantic checks; 20 independent review; 21 clean-session consumption | Planning handoff; **stop here** |
| G22–25 | 22 fresh grant and preflight; 23 actual delivery; 24 tests before behavior changes; 25 observed evidence | Authorized executor only |
| G26–29 | 26 freeze candidate; 27 independent review and QA; 28 verify; 29 retrospective then verify same candidate again | Independent acceptance |

The planner investigates, drafts acceptance before design, records decisions, produces the artifact graph, resizes after seeing the full plan, routes by role, validates semantics and structure, projects conflicts and obtains independent review. Follow the actual [schema graph](../../../superpowers-bridge/schema.yaml): brainstorm feeds proposal and design, proposal feeds specs, design and specs feed tasks, then plan. Gates constrain handoff, not graph edges. Graph availability of verify/retrospective never proves post-apply work.

#### Artifact identity at G02 and G18–21

The maintainer chose native ownership for this change. The following checks are **future requirements**, applied manually here, not features of the 2.2 directory guard. Artifact mode is independent of intent route, planner operation and whether the bundle is installed without adapters.

| Artifact mode | Before authoring (G02) | At handoff (G18–21) |
| --- | --- | --- |
| `openspec-managed` | For project changes, use native discovery and status to bind the real root, change ID and directory, resolved schema and origin, reference bundle version and immutable pin, artifact owner, output paths and sole progress index. | Rediscover and compare the binding. Require native listing, planning status and strict validation plus marked Bridge planning with coverage and skills on the same files. A fresh reader must recover the same ID, rules and holds. |
| `standalone` | Require an explicit, permitted documentary scope, named owner and single source. Do not require or create an OpenSpec root. | Recheck ownership and report applicable structural results only. No claim of native integration or eligibility for Apply. |
| `import` | Identify an existing source and owner, freeze its inputs and compare IDs and progress with the proposed destination. Require permission for any transfer and a resolved managed destination before moving. | Remain pending until one editable destination replaces the source, references and progress reconcile, and a new managed binding and both validations pass. Recompute the snapshot and reconfirm holds. No automatic execution. |

For this reference, check `applyRequires: [plan]` and `done` for `plan` and all its prerequisites: `brainstorm`, `proposal`, `design`, `specs` and `tasks`. OpenSpec 2.4.2 reported `isPlanningComplete: false` with all six done, `verify` ready and `retrospective` blocked. Preserve that native status separately. Neither manufacture post-implementation artifacts to change it nor treat the six artifacts as execution permission.

Check for competing editable sources at both boundaries. An unknown owner, competing tracker or unresolved identity stops the affected operation. The maintainer must resolve the conflict and repeat the check; never create a second queue, infer a fallback from a missing root or promote the development candidate by name alone.

### D2 · Configuration and layers

Keep `schema: superpowers-bridge` in a consuming project's `openspec/config.yaml` separate from Bridge preferences. Diagnose the winner: explicit override, change metadata, project default, engine default. Never silently rewrite an existing change. Future Bridge preferences: packaged defaults → user `~/.config/openspec/bridge.yaml` → user-selected host profile → project `openspec/bridge.yaml` → change overrides. Last permitted preference wins; policy constraints intersect, denies win, human locks cannot be overridden. Paths, credentials, runtime inventory and grants are not project preferences. Resolve a logical location via a trusted user mapping only.

Illustrative global input for the future validator, not active configuration:

```yaml
version: 1
bridge:
  schema: superpowers-bridge
  language: pt-BR
  artifacts:
    mode: openspec-managed
    standalone: {allowed: true, require_explicit_selection: true}
    import: {allowed: true, require_revalidation: true}
    duplication: {allow_parallel_editable_sources: false}
workflow: {classification: native, planning: adaptive, planning_review: independent}
skills:
  sources: [{id: global, location: user.skills_repository, catalog: user.skills_catalog, trust: pinned}]
  discovery: {strategy: hybrid, languages: [pt-BR, en]}
  selection: {allow_none: true, require_rationale: true, allow_emergent_discovery: true}
  context: {preload: essential, resolve_on_demand: true}
models:
  profiles:
    discovery: {preferred: "terra#high"}
    planning: {preferred: "sol#high"}
    implementation: {preferred: "sol#medium"}
    review: {preferred: "sol#high", independent: true}
    challenge: {preferred: "astra#medium", trigger: material_uncertainty}
    qa: {preferred: "terra#high"}
gates: {structural_validation: required, semantic_validation: required, candidate_integrity: required}
harnesses:
  omo: {adapter: senpi, capabilities: discover, enforcement: qualified}
  opencode: {adapter: opencode, capabilities: discover, enforcement: qualified}
  codex: {adapter: codex, capabilities: discover, enforcement: qualified}
evidence: {observe_model: when_available, bind_candidate: true, prohibit_self_attestation_only: true}
updates: {channel: stable, check: weekly, promotion: reviewed}
```

### D3 · Contract boundaries

Keep existing schema, bundle version, task/rule/skill markers and versioned interface envelopes distinct. The [plan](plan.md) extends v1 declarations with a named profile tuple, operation scope, test target and explicit rule links. Profile defaults expand per ID; a portable validator must read them without interpreting prose. `tasks.md` owns progress. `Needs` binds exactly one upstream `Produces` per edge. Derived role packets and DAGs never become writable plans. Only an authorized owner can release holds. Repeat planning on changed inputs.

The core lives under `bridge/`; the bundle must not import it for existing checks. Adapter-specific discovery, events and proof stay under `adapters/`. The external catalog implements the lookup contract. Portable tests use deterministic fixture providers; an unavailable host is **unqualified**, never passed by fixture. The [local test policy](../../../tests/README.md) applies to implementation checks.

**2026-12-28 · External evidence amendment.** The coordinator, not a workspace field, selects an authorized operation from the accepted role packet. The guard supplies actual writes and validated rule pairs. Grade an executor's explicit scope and separately observed action and readback against independent expectations in the portable callback. The structural report is not the live channel; do not change the installed reference or relax its policy tests. Keep external targets, grants and raw proofs private. See [3.3](plan.md#task-33-reconcile-independent-evidence).

**2026-12-29 · External library compatibility.** Extend 2.2 in the source
bundle only. A single operator-owned `~/.config/openspec/bridge-library-root`
selects a HOME-relative checkout, not a skills directory, role or trust
grant. The independent catalog installer may explicitly select that same
checkout; it does not provision Bridge policy or replace an existing unit.
Both defaults remain unchanged. No activation or replacement of the reference.

**2026-12-30 · Phase T, local delivery amendment.** Keep the standalone
bundle independent of the optional core. Export all tasks from one
validated planning capture. Use a caller-supplied repository key, literal
change and task IDs for identity; keep raw plan revision, structural
snapshot and a domain-versioned digest of normalized technical inputs
separate. Change in a producer invalidates dependent evidence even when a
consumer's own fields do not change. A repository key is not authentication.
The test consumer, not the schema, owns the closed classification map,
bindings, cancellation and reconciliation. Size work by outcome, not by
test step. No operational writes.

Fingerprint v1 uses SHA-256 over a version-tagged compact UTF-8 JSON object
with sorted keys, deterministic ordering of sets and preserved ordered
values. Bind each task's literal ID, parsed outcome, owner, inputs, output,
parents and Needs, writes, exclusions, resources, role skills, acceptance,
stop/resume, evidence mode, applicable profile/check/trace data, validated
rule pairs, holds and applicable rule source identity. Use parser-normalized
values. Exclude presentation, narrative outside fields, checkbox state,
location and whole-plan revision. Bind source changes conservatively where
the guard has only aggregate provenance; disclose that granularity.

For Verify, keep the existing embedding boundary: the trusted host
provides independent expectations, observations and replay custody to a
supported first/final verifier. Do not load callbacks or trust settings
from the target. Introduce explicit observational proof for investigation,
independent review and QA only; bind the structural record to the actual
observed result and unchanged scope. No implicit fallback from a missing
edit, no waiver of policy tests. Keep behavioral, characterization and
external operation paths distinct. Offline fixtures cannot certify a host.
The reference still governs this change; product-wide Verify remains held
while 5.5/5.6 are open.

Phase T handoff: [3.6](plan.md#task-36-verify-independent-observational-outcomes)
extends the guard's evidence boundary and carries the validated rule pairs
in its planning capture. [3.5](plan.md#task-35-export-a-validated-whole-plan-contract)
consumes that capture without reopening the Markdown. The coordinator
updates coverage dispositions and the sole checklist after each acceptance;
the ordered delivery boundary here is independent of those changing hashes.

### D4 · Reconciliation of documentation

| Current entry → future owner | Required reconciliation and proof |
| --- | --- |
| Root READMEs, roadmap pair, `CLAUDE.md` → 3.4 | Distinguish standalone and integrated installs; resolve both locales from fresh entry to the same current instructions. |
| Bundle README pair, schema, templates and adopter fragments → 1.3, 3.4 | Remove competing legacy-only instructions for new plans; validate legacy and marked examples including both flags. |
| `mk-master-planner` and harness-local rules → 1.1, 4.1–4.7 | Publish the common semantics and native mapping; replacing private consumer instructions requires a separate scoped grant. |
| Local stack, registry, service and watchers → 0.1, 2.1–2.3, 5.3–5.6 | Compare source, installer and live consumers; rehearse both successful replacement and interrupted transition. |

Do not rewrite historical evidence. The root guides now describe this fork's own adoption. Bundle instructions, baseline specifications and upstream projects remain unchanged in this planning delivery.

## Risks / Trade-offs

Treat model choice as a preference unless explicitly required. Validate receipt provenance, not the agent's self-description. A plugin can transform arguments after another plugin checks them; downgrade unobservable operations. Use independent expected results, not outputs generated by the system under test. Preserving a small discovery surface may break direct consumers: map and test each before switching.

## Migration Plan

First reconcile, preserve legacy entry points, then introduce additive contracts, portable sources, projection and qualified host bindings. Only after rehearsal and separate authorization follow [the adoption rule](specs/bridge-adoption/spec.md) in order. No other phase moves the library. Archive, release, service changes and deletion are not implicit in any step.

## Open Questions

Operational inputs, not permission to guess: the operator must confirm the effective remote, eligible change set, merge revision, private exclusions, service window and retention decision. The adapter owner must supply version-specific evidence before raising any capability level. The repository owner must resolve ownership of divergent files before porting them. Missing inputs hold only affected work; see [stop/resume by ID](plan.md). The operator subsequently requested execution of all 27 tasks, including G22 and the remaining gates. This does not establish any of those technical facts or constitute acceptance.
