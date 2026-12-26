# Implementation plan

Bridge task contract: 1
Bridge skill contract: 1
<!-- Only for material rules: add the following marker as a plain line alongside the task marker. Omit it and all rule fields otherwise. -->
<!-- Bridge rule contract: 1 -->

**Goal:** <!-- goal -->
**Architecture:** <!-- decisions -->
**Skill mapping and observed invocation:** <!-- evidence -->

## Task 1.1: <!-- stable tasks.md ID -->

- Depends on: none
- Needs: none

<!-- Only inside a materially linked task: write one bare line per distinct rule/scenario pair and exactly one readiness line for the task. Cover every local rule scenario. -->
<!-- Rule scenario: BR-LIMIT => AC-OVER -->
<!-- Rule readiness: ready -->
<!-- Choose blocked if any linked decision is proposed or blocked, or a material input is missing. Name the resolver and resume condition below. Ready does not authorize execution. -->

<!-- Use exactly one top-level dependency line per task: `- Depends on: none` or `- Depends on: 1.1, 1.2`. IDs must refer to tasks; absence in a legacy plan is unknown, not none. Dependencies alone do not establish safe parallelism. -->
<!-- Planning: keep the marker and fill one microcontract per executable tasks.md ID. For non-root tasks, replace Needs: none with one Needs: ID => output-id line per dependency; copy that task's exact Produces identifier. -->
- Outcome: <!-- What can a reviewer accept independently? -->
- Owner/resolver: <!-- Who owns this outcome or resolves a material open decision? -->
<!-- For each role replace the placeholder with global:relative/path, comma-space separated, or none with a rationale in the mapping above. -->
- Skills executor: <required>
- Skills reviewer: <required>
- Skills qa: <required>
- Inputs: <!-- Required inputs other than Needs, or none -->
- Produces: <!-- One exact output identifier; Outcome describes what it delivers -->
- Write paths: <!-- Exact repo-relative paths separated by commas, or none -->
- Exclusions: <!-- Exact repo-relative paths this task must not write, or none -->
- Shared resources: <!-- Identifiers separated by commas (e.g. db:test or port:8080), or none -->
<!-- Only for a test-only task covering unchanged baseline behavior, with no linked rule scenario: uncomment the next line and limit Write paths to exact, exclusive test/fixture files. Keep RED/GREEN for any behavior change. -->
<!-- - Test evidence: characterization -->
<!-- Planning rejects exact or nested overlap involving a characterization path, even before a manifest exists. -->
- Acceptance: <!-- What check on the same candidate proves the outcome? -->
- Stop: <!-- What condition blocks this task? -->
- Resume: <!-- What prerequisite or evidence permits resuming this task? -->

<!-- Execution: record actual outcomes only after observing them. For declared characterization only, replace the RED/GREEN notes below with the same command and observed passes against the explicit Git base and candidate, using identical tests and fixtures. -->
- RED command and observed failure: <!-- evidence -->
- GREEN command and observed result: <!-- evidence -->
- Typed evidence outcomes: RED expected_failure; GREEN passed.
<!-- Prefer execution records with completion, counts, exit code and the expected assertion mismatch for RED. Write domain observations separately. -->
- Review candidate identity and reviewer: <!-- evidence -->
- Remaining gaps: <!-- none or blockers -->

<!-- For a 2.1 plan replace every example path and ID with the approved scope. The example assumes an update to an already tracked output, not a new addition. -->
<!-- Inventory is read authority, not a write claim; outputs must match exact task write paths. -->
<!-- Include mandatory unchanged read-only inputs and justified exclusions. -->
<!-- Canonical inputs already bound by the guard need no duplicate manifest entry. -->
<!-- Planning checks declaration structure only; it does not qualify inventory or ownership. For preflight, candidate and verify every declared exclusion must have exactly one matching excluded disposition, with no unmatched excluded disposition. The exclusion reason alone is insufficient. Bind the disposition to current authorized owner evidence and the explicit base; never invent evidence. An unresolved result blocks qualification. -->
<!-- Put dispositions inside their slice. In the resolved bundle see scripts/candidate_coverage.py, parse_scope for the exact fields, kinds and constraints, and inventory_fingerprint for base, state, mode and ownership validation. For excluded, provide path, kind="excluded", evidence_id, base, before, sha256=null and mode; use actual authorized evidence and observed state, not example values. -->
<!-- A new output may be absent at preflight but need an addition disposition after creation; resolve any other uncertain ownership or rename with the appropriate evidence-backed disposition. -->
<!-- Run OpenSpec validate <change-id> --strict for delta grammar and Bridge planning --change <change-dir> for the plan contract; add --require-coverage for 2.1, not implicitly for marked pre-2.1 plans. Add --repo <repo> for rule references or to resolve guard-bound canonical inputs outside inventory. Neither validator replaces the other. -->
<!-- For a successful marked planning receipt use bridge_guard.py project --phase planning --change <change-dir> --snapshot <id> --holds-for <id> --format ascii, with the same --repo and --require-coverage selections as planning; use --format mermaid for Mermaid. -->
<!-- Reconcile the authorized owner's current holds for this change, phase and snapshot: pass one --hold <task-id> per hold, or none only after confirmed empty. Without current confirmation, or on any failure or uncertainty, publish no usable batch. -->

## Candidate coverage

```json
{"version":1,"slices":[{"id":"slice-1","task_ids":["1.1"],"inventory":[{"path":"src","kind":"directory"}],"required_inputs":["src/input.txt"],"outputs":[{"path":"src/output.txt","state":"present"}],"exclusions":[]}]}
```
