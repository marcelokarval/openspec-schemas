## Context

This is a proposed extension to the optional Portable Bridge distribution.
The [pilot observations](brainstorm.md) motivate the design; they are not
qualification evidence. Local development sources are not the installed
2.2.0 guard. The latter governs **planning this change**. A consumer must
identify the actual bundle, scripts, source pins and supported contract
versions, not infer compatibility from `VERSION`. The existing
[v1 CLI](../../../bridge/cli.py) takes a single change and a numeric task;
[v1 packets](../../../bridge/projection.py) are bounded structural views.
Neither interface should have to interpret a composite ID as a local one.

## Goals / Non-Goals

**Goals:** preserve one editable checklist per participant; explain cross-plan
constraints at task and output granularity; make stale views unusable; give
qualified hosts one read-only handoff. Provide reproducible offline tests
and separately scoped field evidence.

**Non-goals:** autonomous discovery of all directories, multi-repository
transactions, remote execution, automatic changes to a plan, global locks,
model assignment, ETA estimates, a second scheduler or a new acceptance
authority. Do not install an adapter, modify native policy or turn planning
artifacts into dispatch grants.

## Decisions

All decisions below are proposed by the Bridge designer for maintainer
review. The [proposal](proposal.md) links each rule's defining delta.

### D1 — Composition boundary and input (BR-MC-MAP)

Prefer an optional module in `bridge/coordination/` over a private fork per
consumer (drift) or a native-only graph (host lock-in). Keep the bundle
standalone. A trusted caller explicitly selects the project and map, normally
`openspec/coordination/integration.json` in the **consumer**, not a mandatory
file in every project. One map describes a closed set of at least two active
managed changes under one resolved root. No automatic membership, arbitrary
paths to plans, imports, code, commands, grants or acceptance in the map.

Example of the proposed complete map shape, with illustrative IDs:

```json
{
  "version": 1,
  "participants": ["identity", "ledger"],
  "required": [
    {"from":"identity/1.1","output":"sessions","to":"ledger/1.1"}
  ],
  "conditional": [
    {"from":"identity/1.2","output":"limits","to":"ledger/1.2","condition":"use-limits"}
  ],
  "holds": [
    {"task":"ledger/1.3","reason":"renew review","owner":"ledger-owner","resolution":"review-2"}
  ],
  "reads": {"ledger/1.1":["contracts/session.json"]},
  "resources": {"identity/1.1":["db:main"]}
}
```

Use canonical OpenSpec change IDs and literal local task IDs, joined by
one slash for display and carried separately in records. Require every key,
allow empty collections, reject duplicate keys, unknown fields, malformed
or repeated entries and conflicting edge definitions. Use existing exact
path/resource grammars. Reads and resources can only add constraints.
Conditional decisions are separate owner records keyed by condition and map
digest; a resolution references evidence, not a command. Missing read sets
are unknown, not a declaration of no reads; an explicit empty list declares
none. Diagnostic composition is possible with gaps, concurrent admission is not.

### D2 — Trusted capture (BR-MC-CAPTURE)

Use an owner-bound source adapter to resolve root, repository/checkout,
base, managed change identity, artifact owner, schema origin, pinned bundle
and supported APIs. Call each reviewed guard's marked planning capture
with required coverage and skills, reusing its task model, local edges,
rule holds and reservations. No Markdown reparse or project-selected Python.
Support the reviewed 2.2 marked reader and development reader via separate
tested bindings. Do not synthesize missing role records or v2 metadata.
Older unqualified inputs remain available only through their existing route.

Capture a stable vector: identity and phase, participant artifact hashes
and modes, local guard snapshots, source pins, map bytes, normalized claims,
decisions and holds, reservation generation, acceptance references and proof
digests. Use SHA-256 over `bridge.multichange.v1` + NUL + compact sorted-key
ASCII JSON, no floats; sort sets by literal ID, keep ordered fields ordered.
Bind owner decisions to the input revision they concern, **not** to a digest
containing themselves. Bind subsequent hold confirmation to the resulting
phase snapshot. Capture twice around composition and compare all inputs;
reacquire independently on reuse and before native consumption. A detected
change, failed guard, missing participant or unknown origin yields no front.
This detects observed drift, not atomicity or undetectable change-and-revert.
Without host protection of the checked generation through reservation, allow
diagnostics only. Submitted JSON can rehearse structure, never attest origin.

### D3 — Edges (BR-MC-EDGES)

Join local `Depends on`/`Needs` with map edges by qualified producer, exact
`Produces` and consumer. Reject self-links, unresolved IDs, output mismatch
and any cycle in the union including all conditional links, even those now
excluded. Report a deterministic witness. This conservative choice forgoes
mutually exclusive cycles rather than depending on an unverified predicate.
Resolve a valid owner decision as `required` or `excluded`; missing, expired,
contradictory or unproven decisions become `unknown`, holding the consumer.
Never use a condition as executable logic. A known exclusion removes only
that edge from the active graph. Keep conflict pairs out of cycle checks.

### D4 — Output usability (BR-MC-PROOF)

Start with local rule, semantic, progress, review and decision holds plus
map holds. A consistent checked producer must match its `accepted_outputs`
record (output, artifact reference and digest), current candidate, producer
identity and independent acceptance source. Recheck revoked and superseded
proofs. Distinguish invalid structural records (reject) from unavailable
or withdrawn proof (hold). A checked node with unresolved ancestry cannot
supply usable evidence. Propagate causes through active edges in topological
order, recording root blocker, path, resolver and resumption condition.
Keep unrelated work visible. Never modify a checkbox or infer human consent.

Planning does not produce a candidate digest. For planning eligibility only,
an independent owner binding must reacquire the producer's current candidate
identity and compare it to the accepted identity over the same scope and
base. Without this binding hold the consumer, not the producer's unrelated
peers. At preflight require the fresh member candidate to match that identity
again. A mismatch invalidates the selection and requires new planning.

### D5 — Contention and presentation (BR-MC-CLAIMS, BR-MC-VIEW)

Use the existing graph and projection primitives, adding qualified keys and
typed conflicts **before** front selection. Preserve local restrictions:
recompose with applicable holds through the local projector; never filter an
old batch into a new one. For exact paths and segment ancestors, WW and RW
conflict; RR does not. Equal exclusive resources conflict. Reserve `[~]`
and live claims even for held owners. Reject ambiguous path aliases; a task
with unknown reads can only be suggested alone with no other active claim.
An existing unknown reservation prevents concurrent selection. A coarser
host may serialize further, never broaden the result.

For each member derive a separate in-memory v1 canonical view. Union verified
external blockers (including unsatisfied incoming edges) into `decision_holds`
by literal local ID without replacing local reasons. Use that same view for
selection and packet regeneration. Bind its v1 digest separately from the
original guard snapshot in the global vector. Recompute the overlay from
sources, never from caller edits or contention. A locally displaced alternative
can now produce a packet without changing v1 or writing back to the member.

Return distinct dependency-ready, held, conflict and front sets. Use stable
qualified ID order for greedy compatible selection within the eligible local
fronts; cap by available slots if supplied (zero means none). Retain reasons
for skipped tasks. For advisory waves simulate completion of successive
fronts only in memory, honoring holds and fixed reservations; stop on no
progress. Longest pending chain counts unchecked nodes, including blocked
ones, on active dependency edges only; break equal lengths by lexicographically
smallest ID sequence. This is not elapsed time or priority. JSON, ASCII and
escaped Mermaid are views of one model, not three selection algorithms.

For each simulated wave assume success **and acceptance** only for the
outputs of that wave. Recompute outstanding edges and overlays in the
simulation. Never clear a pre-existing proof gap on a checked output, an
unknown condition or another independent hold. Only the actual front, never
a forecast, is eligible for preflight selection.

### D6 — Query and handoff (BR-MC-QUERY, BR-MC-PACKET)

Add a sibling `python3 -B -m bridge.coordination` entry point in the optional
source distribution. Keep `bin/bridge` v1 and its schema strict. One bounded
UTF-8 JSON request on stdin, closed versioned fields `version`, `operation`,
`scope`, `inputs`, optional `snapshot`, `format` (JSON default) and `selection`.
Scope names a trusted binding, never a filesystem resolver supplied in JSON.
CLI rehearsal uses supplied normalized data only. Trusted in-process callers
provide the acquisition and proof callbacks out of band. Cap input and output
at 16 MiB each, 64 participants, 4096 tasks, 16384 dependency edges and
65536 reported conflict pairs; reject overflow without partial selection.
Maintain stricter local limits. Reject duplicate keys, unsupported versions
and non-finite numbers. Return phase, decision, bounded reason codes/IDs,
snapshot, provenance, qualification and `execution_authorized: false`.
Nonzero exit for invalid, stale, blocked handoff or unavailable operations;
a valid diagnostic may report holds and an empty front with exit zero.

| Operation | Required input and result |
| --- | --- |
| `global-planning` | Capture and validate all participants and map; return planning snapshot and diagnostics, no dispatch. |
| `global-project` | Require current phase snapshot and owner-confirmed holds for it; render D5 or refuse stale/unconfirmed input. |
| `global-preflight` | Require a fresh planning snapshot and selected qualified task/role pairs. Run every participant's preflight on the same explicit base with both flags and own manifest; issue a distinct preflight snapshot. Confirm holds again for this snapshot and reproject before producing handoff records. |
| `global-audit` | Compare current observations to a supplied snapshot and its bound vector; explain drift, unresolved conditions, missing evidence and conflicting claims without a usable front. |

Use two preflight calls: the first returns the captured phase ID only, the
second supplies that ID and matching confirmations, recaptures and checks
the selection as a subset of the current front. No substitution of tasks.
Wrap freshly regenerated unmodified local role packets with global snapshot,
member snapshot, qualified ID, role, external accepted outputs, claims and
reasons. Preserve local byte budgets and read-only reviewer/QA roles. Refuse
if local projection cannot reproduce the packet. Never feed the wrapper to a
v1 parser or run a proof command embedded in a record.

### D7 — Host boundary (BR-MC-NATIVE, BR-MC-HOSTS)

OmO via Senpi is the first translation target. Produce data for a separately
bound `native_wave` consumer: reversible qualified-to-native ID mapping,
snapshot, satisfied inputs and conservative path/resource claims. Validate
the existing session/mandate binding and reservation generation at use; do
not invoke a tool, issue grants or bypass the native selector. When the host
has no typed reads, reserve their union with writes as exclusive. Missing
bindings or insufficient capacity hold the handoff. Native freeze, review,
QA, rejection, correction and acceptance remain native. A native receipt is
an input for independent reconciliation, not automatic completion.

An unknown read set is advisory-only even on an idle host. Version 1 requires
an owner declaration, recapture and fresh preflight before handoff; it does
not define a whole-checkout isolation exception.

Report query, translation, reservation and effect observation separately
per host, version, placement and operation for OmO, OpenCode, Codex, Hermes,
AGY and DSH. Test each supported transport or return an explicit unsupported
result. Offline conformance is not live qualification.

## Risks / Trade-offs

Incomplete maps can hide real product dependencies. Require owner review of
the participant list, reads and policy before handoff. Conservative unknowns
may reduce throughput; expose the missing input instead of guessing. Worst
case pair counts grow quadratically; stop at D6 limits and measure sparse
and dense cases. Keep artifacts and sensitive session contents out of public
diagnostics. Equal hashes do not prove trust or authorship.

## Migration Plan

1. Pin the source interfaces and obtain a sanitized pilot mapping with owner
   permission. Derive a neutral two-change fixture without product literals.
2. Implement D1–D7 under TDD. Compare the legacy and optional routes; no
   default change. Turn off composition by omitting the optional query, not
   by dropping dependencies from a governed execution.
3. Compare a freshly identified Karval Nexus revision with its own query and
   then a second independent project. Reconcile identities, edges, blocker
   causes, conflicts, chain and waves; label stricter evidence differences.
   Measure timing, memory and packet size with the same inputs and record
   limits. Preserve actual receipts separately from sanitized test fixtures.
4. Publish no claim beyond the tested scope. Prepare paired English/zh-TW
   guidance for producer and consumer, candidate review, Verify, retrospective
   and repeat Verify. Rollback withdraws affected packets and requires new
   planning; never silently resume a stale selection.

## Open Questions

| Gate | Affected tasks and decision owner | Required before resumption |
| --- | --- | --- |
| G1 | All; maintainer | Review proposed deltas and approve applicable decisions. Separately authorize Apply. Reconfirm the source base, coverage and ownership of local inputs from `portable-bridge`; its unfinished cutover is not a dependency. |
| G2 | 1.2 and consumers; source owner | Pin actual reviewed bundle and portable interfaces, including supported capture shapes; withhold incompatible readers rather than guess from 2.2.0. |
| G3 | 4.1–4.2; host owners | Supply approved binding contracts and capability evidence. Live routes stay unavailable until independently qualified; no external installation here. |
| G4 | 5.1 and downstream field claims; product owners | Identify and authorize both read-only pilot comparisons, exact revisions and redaction. A neutral fixture alone cannot close this gate. |

The builder may choose internal types and indexing within these boundaries.
Any new write scope or host effect requires replanning, not a permissive
interpretation of a missing decision.
