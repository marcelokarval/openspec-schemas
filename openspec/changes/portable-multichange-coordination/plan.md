# Portable multi-change coordination — implementation plan

Bridge task contract: 1
Bridge skill contract: 1
Bridge rule contract: 1

**Goal:** explain and recheck cross-change readiness without creating an
execution authority or another editable tracker. [Tasks](tasks.md) alone
tracks progress. Its section links identify the normative delta for each ID.

**Architecture:** [D1–D7 and gates G1–G4](design.md) propose an optional
Python 3.12 standard-library package in `bridge/coordination/` and an
independent query entry point. The [observations](brainstorm.md) are not
test oracles. Preserve the installed planning bundle, checkout guard, v1
CLI, product trees, existing checklists and host settings. No new runtime,
installation, history, dispatch, migration, publication or release.

**Skill mapping and observed invocation:** for this proposal I resolved
`brainstorming` and `writing-plans` to the global skills of those names,
loaded their SKILL.md files and applied their decision and plan exercises
through `openspec-propose`. The declarations below select future role
requirements, not evidence of use. Revalidate exact registrations on the
target before handing off; stop on absent, stale or substituted bindings.

## Execution and review protocol

G1 applies to every task. All decisions are **proposed**. Approval of one
does not release another. Require the relevant decision owner, updated
readiness, separate Apply authority, qualified inputs and reservations.
Recheck `openspec validate portable-multichange-coordination --strict` and
the resolved `bridge_guard.py planning` with `--repo` at this root,
`--change` at this directory, `--require-skills --require-coverage`.
Reconcile owner holds against that exact phase snapshot before projecting.
Repeat with the approved base and real manifest at preflight. Ownership
of untracked inputs from `portable-bridge` is not implied. Reconcile their
digests, mode and applicable dispositions or stop; review source changes
before any rebase of the plan. The final JSON is planned local coverage,
not that manifest. Add evidence-backed dispositions as outputs appear.
The inventory does not include Verify, retrospective or external projects.

For **each ID** below, use its `Check` file and the following steps:

1. Read the linked delta and D-section with the exact `Needs` results.
   Reconfirm writer, reader, runtime and fixture isolation. Reserve before
   editing. `none` for resources means no dedicated shared service beyond
   the file claims; scratch fixtures are private. Stop on a scope conflict.
2. In the named test file add `test_<scenario_suffix>` for each pair
   (drop `AC-MC-`, lowercase, hyphens to underscores). Assert the positive
   control and the named contrast, including reason, exit and absence of
   side effects where relevant. Use the [offline sandbox](../../../tests/README.md#offline-sandbox-regression)
   verbatim, appending `,"-p","<Check>"` after `"-v"` inside its `execv`
   array with the literal filename. This is the RED and GREEN command.
   First observe the missing behavior as an assertion mismatch, not an
   import error, bad invocation or namespace failure. Stop if isolation fails.
3. Implement only the signature and policy below in the named files, repeat
   the identical focused command to green, refactor and rerun. Record actual
   command, expected and observed mismatch, completion, counts, exit and
   typed RED/GREEN outcomes per ID, plus `policy_test` evidence per pair.
   No observations, review identities or acceptance are asserted here.
4. Freeze exact candidate, inputs and receipts. A fresh reviewer other than
   author or executor checks design and implementation; independent QA
   reruns contrasts on those bytes. Neither writes production files. Collect
   reviewer, QA, result, gaps and owner acceptance before releasing claims
   or marking progress. A changed candidate invalidates dependent evidence.
5. At integration run the full sandbox recipe, the prescribed Basedpyright
   version and project checks, plus explicit checking of `bridge/coordination`
   under the same strict settings. Require zero errors and warnings. Run
   strict validation and guard candidate/verify with both flags on the
   approved base, capture Verify, retrospective and repeat Verify on the
   same candidate. Do not count an offline pass as a live observation.

**Interfaces:** signatures below are Python boundaries in the named module.
Each capitalized result is an immutable record defined by its producer.
`Binding` is the out-of-band owner adapter of D2 defined by 1.2; `Registry`
is the read-only set of managed identities under one trusted root from D1.
`Selection` is an ordered tuple of unique qualified task/role pairs;
`Confirmations` binds owner, member holds and phase ID, not a boolean.
Use closed validated records rather than passing raw mappings downstream.
Return bounded typed reasons for refusals, never a partial handoff.

**Review focus:** aliasing a registered participant (1.1), first-member
drift (1.2), reusing acceptance across candidates (2.1), replacing the
overlay after selection (3.1), and a version match at the wrong placement
(4.2). Test one changed condition against the same good fixture in each.

## Task 1.1: Register the explicit composition boundary

- Depends on: none
- Needs: none
Rule scenario: BR-MC-MAP => AC-MC-NAMES
Rule scenario: BR-MC-MAP => AC-MC-INVALID
Rule scenario: BR-MC-MAP => AC-MC-LEGACY
Rule readiness: blocked
- Outcome: A closed map schema and reader identify participating plans without discovery or mutation.
- Owner/resolver: Bridge maintainer and project registry owner
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D1 map example, registered identities and a no-map v1 request
- Produces: integration-map
- Write paths: bridge/coordination/__init__.py, bridge/coordination/mapping.py, bridge/coordination/map.schema.json, tests/test_mc_map.py
- Exclusions: bridge/cli.py, superpowers-bridge
- Shared resources: none
- Acceptance: Distinguish alpha/1.1 from beta/1.1, reject duplicate JSON keys and two aliases of one registered root, and preserve the old no-map result.
- Check: test_mc_map.py
- Stop: Unapproved membership semantics or unresolved checkout identity
- Resume: Registry owner confirms the canonical set and maintainer approves D1

Implement `parse_map(raw: bytes, registry: Registry) -> IntegrationMap`
in mapping.py. Pin the exact D1 example and its empty optional collections
in tests; compare schema fields to the reader. Keep package import inert.

## Task 1.2: Bind two-pass participant capture

- Depends on: 1.1
- Needs: 1.1 => integration-map
Rule scenario: BR-MC-CAPTURE => AC-MC-STABLE
Rule scenario: BR-MC-CAPTURE => AC-MC-DRIFT
Rule scenario: BR-MC-CAPTURE => AC-MC-ORIGIN
Rule readiness: blocked
- Outcome: Reviewed readers supply a reproducible member vector, rejecting changed or unqualified observations.
- Owner/resolver: Source owner for G2 and Bridge maintainer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D2, 2.2 and development guard identities, phase, base, required flags and owner callbacks
- Produces: phase-capture
- Write paths: bridge/coordination/capture.py, tests/test_mc_capture.py
- Exclusions: superpowers-bridge, bridge/components.json
- Shared resources: none
- Acceptance: Permutation preserves the ID; a first-member edit during the last read yields stale_snapshot; wrong script bytes or failed guard yields no usable capture.
- Check: test_mc_capture.py
- Stop: G2 unresolved, scripts disagree on required shape or acquisition is incomplete
- Resume: Pin both approved interfaces, verify real marked fixtures separately and repeat the capture

Define `capture(binding: Binding, phase: str) -> Capture` and
`seal(before: Capture, after: Capture, overlays: tuple[bytes, ...]) -> Snapshot`.
Re-read the map in each capture. Compare all D2 inputs bracketing composition;
seal ordered overlay digests with the vector. Test both reviewed sources via
owner-approved fixtures without importing project-controlled code.

## Task 1.3: Compose validated output edges

- Depends on: 1.2
- Needs: 1.2 => phase-capture
Rule scenario: BR-MC-EDGES => AC-MC-BRANCH
Rule scenario: BR-MC-EDGES => AC-MC-UNKNOWN
Rule scenario: BR-MC-EDGES => AC-MC-MISMATCH
Rule scenario: BR-MC-EDGES => AC-MC-CYCLE
Rule readiness: blocked
- Outcome: A qualified DAG separates active, excluded and unknown dependencies with stable diagnostics.
- Owner/resolver: Project decision owner and graph maintainer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D3, approved condition records keyed by map revision and local parsed Needs
- Produces: dependency-graph
- Write paths: bridge/coordination/edges.py, tests/test_mc_edges.py
- Exclusions: superpowers-bridge, bridge/planning.py
- Shared resources: none
- Acceptance: Require then exclude one exact edge; hold unknown consumers, reject wrong outputs and return a closed directed witness even for an excluded back edge.
- Check: test_mc_edges.py
- Stop: Conditional ownership, exact output grammar or cycle policy unsettled
- Resume: Approve D3 and reproduce the three condition states on one graph

Implement `compose(source: Capture) -> Graph`. Check the union before
pruning; retain unknown links as potential links with a hold, not as
proven required links in active chain counts. Sort witness traversal by ID.

## Task 2.1: Reconcile independent acceptance

- Depends on: 1.3
- Needs: 1.3 => dependency-graph
Rule scenario: BR-MC-PROOF => AC-MC-USABLE
Rule scenario: BR-MC-PROOF => AC-MC-REVOKED
Rule scenario: BR-MC-PROOF => AC-MC-SUBSTITUTE
Rule scenario: BR-MC-PROOF => AC-MC-CURRENCY
Rule readiness: blocked
- Outcome: One accepted output can serve multiple consumers only while its whole ancestry remains usable.
- Owner/resolver: Candidate and independent acceptance owners
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D4, captured acceptance and revocation records, owner candidate identity and local holds
- Produces: proof-state
- Write paths: bridge/coordination/proof.py, tests/test_mc_proof.py
- Exclusions: bridge/projection.py, superpowers-bridge
- Shared resources: none
- Acceptance: Contrast valid fan-out with revoked ancestry, missing current identity, changed preflight candidate and invalid digest; preserve every checkbox.
- Check: test_mc_proof.py
- Stop: No approved scope comparison, authority binding or revocation semantics
- Resume: Approve D4 and confirm the comparison scope for both phases

Implement `reconcile(graph: Graph, source: Capture) -> ProofState`.
Test a three-member chain plus an unrelated task. Return causal paths and
per-member additive blockers; do not forge historical acceptance on replay.

## Task 2.2: Compute contention independently of precedence

- Depends on: 1.2
- Needs: 1.2 => phase-capture
Rule scenario: BR-MC-CLAIMS => AC-MC-READ
Rule scenario: BR-MC-CLAIMS => AC-MC-CONTEND
Rule scenario: BR-MC-CLAIMS => AC-MC-RESERVE
Rule readiness: blocked
- Outcome: Typed conflict pairs and reservations explain which otherwise ready tasks cannot coexist.
- Owner/resolver: Reservation owner and Bridge maintainer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D5 exact path grammar, local and additional claims, reservation generation
- Produces: claim-index
- Write paths: bridge/coordination/claims.py, tests/test_mc_claims.py
- Exclusions: superpowers-bridge, bridge/projection.py
- Shared resources: none
- Acceptance: Test RR, RW, WW, segment versus string prefix, equal resources, held marked claims and unknown versus explicit empty reads.
- Check: test_mc_claims.py
- Stop: Unresolved alias or inability to preserve reservations
- Resume: Approve the D5 conflict table and verify reservation provenance

Implement `index_claims(source: Capture) -> ClaimIndex`. Preserve every
reason per unordered pair and count the pair only once. Reject excess
before materializing a result beyond D6 limits.

## Task 2.3: Render one advisory model

- Depends on: 2.1, 2.2
- Needs: 2.1 => proof-state
- Needs: 2.2 => claim-index
Rule scenario: BR-MC-VIEW => AC-MC-CHAIN
Rule scenario: BR-MC-VIEW => AC-MC-FRONT
Rule scenario: BR-MC-VIEW => AC-MC-RENDER
Rule scenario: BR-MC-VIEW => AC-MC-FORECAST
Rule readiness: blocked
- Outcome: Deterministic projection separates real eligibility, contention, advisory waves and chain length.
- Owner/resolver: Bridge projection maintainer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D5, qualified graph, source vector, capacity and local projector
- Produces: global-view
- Write paths: bridge/coordination/views.py, tests/test_mc_views.py
- Exclusions: bridge/projection.py, superpowers-bridge
- Shared resources: none
- Acceptance: Confirm tie-breaking, capacity zero and one, promoted alternative, escaped view equivalence and a two-wave forecast that cannot satisfy a live edge.
- Check: test_mc_views.py
- Stop: Local projector cannot reproduce additive holds or simulations leak to live evidence
- Resume: Approve D5 and demonstrate reproducible overlay bytes and separate simulation state

Implement `project(graph: Graph, proof: ProofState, claims: ClaimIndex, slots: int | None) -> View`
and `render(view: View, fmt: str) -> str`.
Use the graph's bound member records and preserve the real overlay bytes.
Check a blocked longer chain against a shorter available one in all formats.

## Task 3.1: Bind packets to preflight and selection

- Depends on: 2.3
- Needs: 2.3 => global-view
Rule scenario: BR-MC-PACKET => AC-MC-WRAP
Rule scenario: BR-MC-PACKET => AC-MC-PHASE
Rule scenario: BR-MC-PACKET => AC-MC-PACKET
Rule scenario: BR-MC-PACKET => AC-MC-OVERLAY
Rule readiness: blocked
- Outcome: Two-step preflight reproduces every selected unmodified local packet or refuses the complete request.
- Owner/resolver: Preflight and packet maintainers
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D6, member manifests, current base, owner confirmations, role bindings, budgets and v1 handler
- Produces: bound-packets
- Write paths: bridge/coordination/packets.py, tests/test_mc_packets.py
- Exclusions: bridge/projection.py, bridge/packet.schema.json
- Shared resources: none
- Acceptance: Reject stale confirmation, one failed member, edited overlay, changed selection or wrong role and budget; reproduce the promoted alternative with empty reviewer and QA writes.
- Check: test_mc_packets.py
- Stop: Missing member preflight, unreviewed role binding or no reproducible v1 view
- Resume: Approve D6 packet binding, renew all inputs and confirm holds for the new phase

Implement `prepare(binding: Binding, planning: Snapshot, selected: Selection) -> Challenge`
and `wrap(binding: Binding, challenge: Challenge, confirmed: Confirmations) -> PacketSet`.
Bind ordered selection and planning identity
into the challenge with the new preflight vector. Recompute and compare
before calling `bridge.projection.handle_project` on each derived view.
Only the second step can return wrappers. Never run a packet's commands.

## Task 3.2: Expose the bounded query surface

- Depends on: 3.1
- Needs: 3.1 => bound-packets
Rule scenario: BR-MC-QUERY => AC-MC-AUDIT
Rule scenario: BR-MC-QUERY => AC-MC-REHEARSE
Rule scenario: BR-MC-QUERY => AC-MC-LIMIT
Rule readiness: blocked
- Outcome: Four read-only operations share one versioned decoder and separate structural rehearsal from bound observation.
- Owner/resolver: Portable interface maintainer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D6 envelope and limits, source binding, v1 no-map control
- Produces: query-api
- Write paths: bridge/coordination/query.py, bridge/coordination/__main__.py, bridge/coordination/query.schema.json, tests/test_mc_query.py
- Exclusions: bridge/cli.py, bin/bridge, bridge/envelope.schema.json
- Shared resources: none
- Acceptance: Exercise each operation through the module and bound handler; check stale audit, no trust override, all five exact ceilings and one-over, bounded diagnostics and unchanged inputs.
- Check: test_mc_query.py
- Stop: Envelope permits delegated authority, unchecked allocations or ambiguous status
- Resume: Approve D6 query semantics and verify schema/decoder agreement

Implement `dispatch(raw: bytes, binding: Binding | None = None) -> Reply`
in query.py. Bound stdin reads to 16 MiB plus one byte. Exercise
`python3 -B -m bridge.coordination` inside the sandbox with no binding;
compare exit, JSON decision and unchanged files. Check 64/65 participants,
4096/4097 tasks, 16384/16385 edges, 65536/65537 pairs and both byte caps
in isolation. Audit may explain a stale vector, never return a batch.

## Task 4.1: Translate without operating the host

- Depends on: 3.2
- Needs: 3.2 => query-api
Rule scenario: BR-MC-NATIVE => AC-MC-NATIVE
Rule scenario: BR-MC-NATIVE => AC-MC-DENY
Rule scenario: BR-MC-NATIVE => AC-MC-RECEIPT
Rule scenario: BR-MC-NATIVE => AC-MC-UNDECLARED
Rule readiness: blocked
- Outcome: A pure translation preserves qualified identity and claims and cannot grant, reserve or accept.
- Owner/resolver: OmO binding owner for G3
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D7, approved OmO contract, current bound query result, host generation and selector observations
- Produces: native-data
- Write paths: bridge/coordination/native.py, tests/test_mc_native.py
- Exclusions: docs/bridge/omo.md, superpowers-bridge
- Shared resources: none
- Acceptance: Round-trip equal local IDs, enforce conservative exclusive claims, refuse stale capacity or mandate and undeclared reads even idle, and observe zero host calls or inferred acceptance.
- Check: test_mc_native.py
- Stop: Unconfirmed G3 bindings, non-reversible mapping or host cannot protect the checked generation
- Resume: Approve the scoped translation contract and replay positive and refused bindings without dispatch

Implement `translate(packets: PacketSet, binding: Binding) -> NativeData`.
Keep a one-to-one table of qualified IDs and host-compatible IDs, validate
round trips and preserve role write ceilings. Test native refusal and a
completion-only receipt against an unchanged acceptance source. Do not
load an extension or invoke `native_wave`.

## Task 4.2: Bound capability claims by host and placement

- Depends on: 4.1
- Needs: 4.1 => native-data
Rule scenario: BR-MC-HOSTS => AC-MC-MATRIX
Rule scenario: BR-MC-HOSTS => AC-MC-PLACEMENT
Rule readiness: blocked
- Outcome: Each host has independent operation-level observations or an explicit unavailable result.
- Owner/resolver: Host owners for G3 and qualification maintainer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: D7 placement matrix, approved scoped adapter contracts and redacted fixture receipts
- Produces: capability-matrix
- Write paths: bridge/coordination/hosts.py, tests/test_mc_hosts.py
- Exclusions: bridge/qualification.py, docs/bridge/omo.md
- Shared resources: none
- Acceptance: Cover OmO via Senpi, OpenCode, Codex, Hermes, AGY and DSH across all four operation classes; change only placement or version and require no inherited support.
- Check: test_mc_hosts.py
- Stop: G3 scope unclear or any positive claim lacks replayable evidence for that combination
- Resume: Bind the exact evidence or record explicit unavailability without promoting offline results

Implement `qualify(observations: tuple[Observation, ...]) -> Matrix`.
Key rows by host, version, placement and operation. Independently assert
query, translation, reservation and effect observation; exercise a partial
route for each host and prove missing routes cannot select a live fallback.

## Task 5.1: Compare against independent graphs

- Depends on: 3.2
- Needs: 3.2 => query-api
Rule scenario: BR-MC-PILOT => AC-MC-PARITY
Rule scenario: BR-MC-PILOT => AC-MC-NEUTRAL
Rule scenario: BR-MC-PILOT => AC-MC-GAP
Rule readiness: blocked
- Outcome: A neutral comparator explains exact structural and evidence differences across two independent consumers.
- Owner/resolver: Project owners for G4 and independent comparison reviewer
- Skills executor: global:test-driven-development
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: Migration step 3, neutral fixture, approved redacted read-only observations, revisions and independent expected graphs
- Produces: comparison-report
- Write paths: bridge/coordination/comparison.py, tests/test_mc_comparison.py
- Exclusions: docs/validation, superpowers-bridge
- Shared resources: field:comparison
- Acceptance: Detect swapped endpoints with equal counts, explain stricter holds, reproduce neutral names and compare both real projects; missing evidence must prevent field qualification.
- Check: test_mc_comparison.py
- Stop: G4 unresolved, private inputs required, revision drift or unmatched structural and readiness differences
- Resume: Obtain fresh owner-approved read-only observations at identified revisions and reconcile every discrepancy

Implement `compare(reference: ReferenceGraph, actual: View) -> Difference`.
Use hand-derived neutral expectations with equal-sized wrong graphs first.
Then compare each consumer to its own independently obtained graph using
an explicit bijection. Include claims, decisions, blocker paths, front,
chain and waves. Keep authorized observation receipts with their owners,
not in fixtures. Historical counts are context, not required constants.
Passing negative tests alone cannot close this task.

## Task 5.2: Prove reversible optional adoption

- Depends on: 4.2, 5.1
- Needs: 4.2 => capability-matrix
- Needs: 5.1 => comparison-report
Rule scenario: BR-MC-ADOPT => AC-MC-BASELINE
Rule scenario: BR-MC-ADOPT => AC-MC-WITHDRAW
Rule readiness: blocked
- Outcome: Reproducible distribution checks and paired guides delimit optional use and withdrawal.
- Owner/resolver: Distribution maintainer and bilingual documentation reviewer
- Skills executor: global:test-driven-development, global:project-documentation
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: Migration steps 3 and 4, standalone and v1 controls, reviewed candidate and scoped observations
- Produces: adoption-evidence
- Write paths: tests/test_mc_adoption.py, docs/bridge/guide.md, docs/bridge/guide.zh-TW.md, docs/bridge/coordination.md, docs/bridge/coordination.zh-TW.md
- Exclusions: superpowers-bridge, bin/bridge, docs/validation
- Shared resources: benchmark:local
- Acceptance: Both guides reach equivalent runnable examples; standalone and v1 controls pass, sparse and dense costs are measured, and withdrawal invalidates old wrappers without a fallback.
- Check: test_mc_adoption.py
- Stop: Missing project observations, guide drift, incompatible controls or unexplained limit failure
- Resume: Reconcile upstream evidence, correct the owning task and repeat the frozen-candidate comparison

Test both language links and extract the same map and query examples;
first show the missing documented route, then write and exercise the paired
setup, diagnostic, qualification and withdrawal instructions. Compare
no-map legacy results with the approved base. In isolated subprocesses
record workload sizes, repeat count, monotonic duration, peak RSS and packet
bytes for sparse and dense graphs and their first overflow. Remove only the
fixture binding, verify refusal of the prior packet and leave real installs
untouched. Report measured costs, not an assumed speedup.

## Candidate coverage

```json
{
  "version": 1,
  "slices": [{
    "id": "optional-coordination",
    "task_ids": ["1.1","1.2","1.3","2.1","2.2","2.3","3.1","3.2","4.1","4.2","5.1","5.2"],
    "inventory": [
      {"path":"bridge/coordination","kind":"directory"},
      {"path":"bridge/cli.py","kind":"file"},
      {"path":"bridge/projection.py","kind":"file"},
      {"path":"bridge/planning.py","kind":"file"},
      {"path":"bridge/qualification.py","kind":"file"},
      {"path":"bridge/components.json","kind":"file"},
      {"path":"bridge/packet.schema.json","kind":"file"},
      {"path":"bridge/envelope.schema.json","kind":"file"},
      {"path":"bin/bridge","kind":"file"},
      {"path":"superpowers-bridge/scripts/task_dag.py","kind":"file"},
      {"path":"superpowers-bridge/scripts/bridge_guard.py","kind":"file"},
      {"path":"superpowers-bridge/scripts/rule_contract.py","kind":"file"},
      {"path":"superpowers-bridge/scripts/skill_contract.py","kind":"file"},
      {"path":"superpowers-bridge/scripts/candidate_coverage.py","kind":"file"},
      {"path":"superpowers-bridge/schema.yaml","kind":"file"},
      {"path":"superpowers-bridge/source-versions.json","kind":"file"},
      {"path":"pyrightconfig.json","kind":"file"},
      {"path":"tests/README.md","kind":"file"},
      {"path":"tests/test_mc_map.py","kind":"file"},
      {"path":"tests/test_mc_capture.py","kind":"file"},
      {"path":"tests/test_mc_edges.py","kind":"file"},
      {"path":"tests/test_mc_proof.py","kind":"file"},
      {"path":"tests/test_mc_claims.py","kind":"file"},
      {"path":"tests/test_mc_views.py","kind":"file"},
      {"path":"tests/test_mc_packets.py","kind":"file"},
      {"path":"tests/test_mc_query.py","kind":"file"},
      {"path":"tests/test_mc_native.py","kind":"file"},
      {"path":"tests/test_mc_hosts.py","kind":"file"},
      {"path":"tests/test_mc_comparison.py","kind":"file"},
      {"path":"tests/test_mc_adoption.py","kind":"file"},
      {"path":"docs/bridge/omo.md","kind":"file"},
      {"path":"docs/bridge/guide.md","kind":"file"},
      {"path":"docs/bridge/guide.zh-TW.md","kind":"file"},
      {"path":"docs/bridge/coordination.md","kind":"file"},
      {"path":"docs/bridge/coordination.zh-TW.md","kind":"file"}
    ],
    "required_inputs": [
      "bridge/cli.py","bridge/projection.py","bridge/planning.py","bridge/qualification.py",
      "bridge/components.json","bridge/packet.schema.json","bridge/envelope.schema.json","bin/bridge",
      "superpowers-bridge/scripts/task_dag.py","superpowers-bridge/scripts/bridge_guard.py",
      "superpowers-bridge/scripts/rule_contract.py","superpowers-bridge/scripts/skill_contract.py",
      "superpowers-bridge/scripts/candidate_coverage.py","superpowers-bridge/schema.yaml",
      "superpowers-bridge/source-versions.json","pyrightconfig.json","tests/README.md","docs/bridge/omo.md",
      "openspec/changes/portable-multichange-coordination/brainstorm.md",
      "openspec/changes/portable-multichange-coordination/proposal.md",
      "openspec/changes/portable-multichange-coordination/design.md"
    ],
    "outputs": [
      {"path":"bridge/coordination/__init__.py","state":"present"},
      {"path":"bridge/coordination/mapping.py","state":"present"},
      {"path":"bridge/coordination/map.schema.json","state":"present"},
      {"path":"bridge/coordination/capture.py","state":"present"},
      {"path":"bridge/coordination/edges.py","state":"present"},
      {"path":"bridge/coordination/proof.py","state":"present"},
      {"path":"bridge/coordination/claims.py","state":"present"},
      {"path":"bridge/coordination/views.py","state":"present"},
      {"path":"bridge/coordination/packets.py","state":"present"},
      {"path":"bridge/coordination/query.py","state":"present"},
      {"path":"bridge/coordination/__main__.py","state":"present"},
      {"path":"bridge/coordination/query.schema.json","state":"present"},
      {"path":"bridge/coordination/native.py","state":"present"},
      {"path":"bridge/coordination/hosts.py","state":"present"},
      {"path":"bridge/coordination/comparison.py","state":"present"},
      {"path":"tests/test_mc_map.py","state":"present"},
      {"path":"tests/test_mc_capture.py","state":"present"},
      {"path":"tests/test_mc_edges.py","state":"present"},
      {"path":"tests/test_mc_proof.py","state":"present"},
      {"path":"tests/test_mc_claims.py","state":"present"},
      {"path":"tests/test_mc_views.py","state":"present"},
      {"path":"tests/test_mc_packets.py","state":"present"},
      {"path":"tests/test_mc_query.py","state":"present"},
      {"path":"tests/test_mc_native.py","state":"present"},
      {"path":"tests/test_mc_hosts.py","state":"present"},
      {"path":"tests/test_mc_comparison.py","state":"present"},
      {"path":"tests/test_mc_adoption.py","state":"present"},
      {"path":"docs/bridge/guide.md","state":"present"},
      {"path":"docs/bridge/guide.zh-TW.md","state":"present"},
      {"path":"docs/bridge/coordination.md","state":"present"},
      {"path":"docs/bridge/coordination.zh-TW.md","state":"present"}
    ],
    "exclusions": []
  }]
}
```
