# Portable Bridge · implementation contracts

Bridge task contract: 1
Bridge skill contract: 1
Bridge rule contract: 1

**Status:** following G21, the operator requested G22 through completion for 0.1–5.6, superseding the planning-only hold. Recheck the live mandate; this record cannot confer authority. `ready` below means the design decision exists, not that dependencies, authority, workspace or evidence are satisfied. A `blocked` rule additionally needs the operational inputs in Stop/Resume. Never use a projection as permission.

**G22 baseline:** current feature checkout, Git base `e36884bdf62fdee593e7de479a0cc78d28e6f065`. Use the reference in D1's preceding context, never the modified checkout guard. `tasks.md` alone tracks progress. The coordinator uses `openspec-apply-change` and `subagent-driven-development` with `dispatching-parallel-agents` for disjoint fronts. Review the actual scoped worktree against this base, including non-indexed paths. Record test observations, independent review and release of each write reservation before advancing.

The three nested maintainer guides are separate PR #4 inputs, not outputs of this change. Their bytes matched `c20f07a` at admission. The existing receipt experiment is local work, not a new implementation: preserve all three receipt hunks of guard blob `a440f66fdc649c01fe16f97c81befbbceea1f045` until reconciled at 3.3. Preserve `tests/test_receipts.py` byte-for-byte. Coverage v1 requires an addition claim for a present non-indexed file; the 3.3 claim below is for candidate inclusion only, **not permission to edit the existing test**. The pinned digest is the observed G22 input. Do not stage it or substitute a different file.

**Read contract:** join the task's phase link in [tasks.md](tasks.md) to its exact rule/scenario pairs. Include [design](design.md) D1–D4, [decision origin](brainstorm.md), the current base and immutable upstream outputs. The ID is literal. No extra tracker. Only the named repository paths are eligible for writing; `none` means no writes in this repository. External effects are never implied by a path, role or skill.

**Profiles (extension v1):** `Profiles` is an ordered tuple of executor, reviewer, QA keys from D2. `planning` and `review` prefer `sol#high`, `implementation` prefers `sol#medium`, `discovery` and `qa` prefer `terra#high`. Challenger `astra#medium` only on material uncertainty. Reviewer must be independent in a fresh session. All preferences are suggestions, not observed models. Resolve against actual constraints before dispatch; record fallback or unknown, never invent runtime evidence.

**Skill mapping:** declarations are requirements per ID/role, not observed calls. `none` for QA on 0.1 means the independent fixture comparison requires no specialist. Never treat an absent or stale required skill as `none`. `Unresolved executor binding` is an additional mandatory requirement for a blocked task, not an alternative skill. The 2.2 parser requires exact trusted bytes even for blocked tasks. Before releasing 4.2 or 4.3, the trust owner must independently reconcile its named pin, add that ID to the executor list, remove the unresolved field, update readiness and rerun both checks. The general architecture skill cannot substitute for the specialist. Planning uses project-documentation and writing-plans; semantic review and fresh consumption precede execution.

**Proof protocol:** `Check` is the exact test target; use the [repository sandbox](../../../tests/README.md) with `python3 -m unittest discover -s tests -v -p <Check>`, then run the full suite and applicable type/schema checks. For every behavior task first encode each linked WHEN/THEN as a separate assertion, observe the intended failing contrast (not a missing runner), implement only in scope, repeat to green and retain the real command, counts, exit, candidate and review identity. Include one `policy_test` proof per linked pair. For operational IDs 5.3–5.6, first run their positive and negative rehearsal tests from 5.2; live effects require a separate scope-specific mandate and independent readback. Do not manufacture RED by breaking live state.

**Coverage:** the final section describes planned repository outputs, not a grant, a manifest or coverage of another repository. Before G22 reconcile actual ownership and all additional required inputs, supply an explicit Git base, manifest and dispositions, isolate pre-existing changes and re-run planning with both required flags. Do not run a product-wide candidate check against partial work as if all phases were complete. Record outstanding operational proofs separately from repository coverage. If a required file or capability differs, refine and revalidate before writing.

## Task 0.1: Reconcile inventories

- Depends on: none
- Needs: none
Rule scenario: BR-INVENTORY => AC-INVENTORY-DIFF
Rule scenario: BR-INVENTORY => AC-INVENTORY-HOLD
Rule readiness: ready
- Outcome: A read-only comparison classifies every source and emits a sanitized disposition map.
- Owner/resolver: Repository maintainer and local source owner
- Profiles: discovery, review, qa
- Skills executor: global:test-driven-development, global:project-documentation
- Skills reviewer: global:verification-before-completion
- Skills qa: none
- Inputs: Design baseline, Git refs and approved path metadata only; no raw session exports
- Produces: source-map
- Write paths: bridge/inventory.py, tests/test_inventory.py, docs/bridge/sources.md
- Exclusions: superpowers-bridge, docs/validation
- Shared resources: refs:bridge
- Acceptance: Equal, changed, missing, private and unreadable items have distinct dispositions and totals reconcile.
- Check: test_inventory.py
- Stop: Unknown ownership, stale evidence or proposed exposure of private bytes
- Resume: Owner identifies the source and allowed disposition; repeat comparison

**G25 · apply:0.1.** `bridge-inventory-01` (Sol) released `refs:bridge`.
The initial focused run went from 9 tests, 12 assertion failures including
subtests (exit 1) to 10 passing (exit 0) after the systemd template contrast.
`qa-01` (Sol) confirmed both scenarios. `review-01` (Astra) required a
reconstructible path map and rejection of stale reference absence. Correction
round 1: 11 tests, one RED (`local-only` instead of `ambiguous`, exit 1),
then 11 GREEN (exit 0), strict types clean. `review-01-r1` (Astra) passed.
`qa-01-r1` (Sol) independently passed three contrasts and the 11 tests
in the sandbox (both exit 0), matching the frozen inputs before and after.
The coordinator verified the [pinned trees and exceptions](../../../docs/bridge/sources.md)
including all 16 named installed digest/mode pairs. The three addition hashes
below identify the corrected slice. Model labels reflect host reports, not
personal claims or proof of skill use.

| BR-INVENTORY scenario | `policy_test` in `InventoryTest` | Observation |
| --- | --- | --- |
| AC-INVENTORY-DIFF | `test_ac_inventory_diff_accounts_for_observer_and_launcher` | Two equal, one changed launcher, one local-only observer with its consumer. |
| AC-INVENTORY-HOLD | `test_ac_inventory_hold_blocks_and_redacts_unresolved_paths`, `test_stale_reference_absence_cannot_establish_local_only` | Unknown, private, unreadable or stale evidence blocks promotion; fresh reference absence permits local-only classification. |

## Task 0.2: Recover and separate portable components

- Depends on: 0.1
- Needs: 0.1 => source-map
Rule scenario: BR-RECOVER => AC-RECOVER-SET
Rule scenario: BR-RECOVER => AC-RECOVER-GAP
Rule readiness: ready
- Outcome: Reviewed component manifest and portable compatibility layer replace copying host state; map each divergent behavior to its successor ID.
- Owner/resolver: Bridge integration maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:architecture
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Reviewed source dispositions, legacy stack-check outputs and local stack contracts
- Produces: portable-baseline
- Write paths: bridge/compat.py, bridge/components.json, tests/test_recovery.py, docs/bridge/recovery.md
- Exclusions: docs/validation, superpowers-bridge/scripts/bridge_guard.py
- Shared resources: refs:bridge
- Acceptance: Source-only fixture reconstructs the selected manifest and legacy projection without a private path; missing components fail closed.
- Check: test_recovery.py
- Stop: Unreviewed branch overlap or dependence on workstation identity
- Resume: Bind reviewed sources and explicitly separate private consumer policy

**G25 · apply:0.2.** `bridge-recover-02` (Sol) released `refs:bridge`
after each delivery. The four addition digests below identify round 2.
The [recovery guide](../../../docs/bridge/recovery.md) assigns the 16 named
exceptions and eight private holds; the adapter never authorizes execution.
Focused sandbox observations (RED exit 1, GREEN exit 0):

- Initial: after fixing two setup errors, nine assertion failures, then
  nine passes. `qa-02` (Sol) passed the original fixture. `review-02`
  (Astra) found an ambient skill import, missing marker validation and
  unobserved rule holds treated as empty.
- Round 1: six assertion failures in 13 tests, then 19 passes. `qa-02-r1`
  (Sol) passed 11 independent cases and all 19 tests. `review-02-r1`
  (Astra) found a mismatch with the DAG's BOM and line-ending handling.
  The coordinator reproduced a hidden duplicate marker, ignored rule hold,
  rejected single marker with BOM and incorrect checklist parsing.
- Round 2: eight assertion failures in 23 tests, then 23 passes. Focused
  strict types clean. `review-02-r2` (Astra) passed. `qa-02-r2` (Sol)
  passed 23 tests and 53 independent checks (exit 0) after correcting
  its probe's newline generator. The coordinator matched 27 IDs, 81 role
  declarations and seven held tasks on the pre-acceptance plan. These
  are offline checks, not live admission or proof of skill invocation.
  Integrated regression: 264 tests passed, exit 0 across seven focused
  modules and six disjoint groups of 135 guard cases in the same sandbox.

| BR-RECOVER scenario | `policy_test` in `RecoveryTest` | Observation |
| --- | --- | --- |
| AC-RECOVER-SET | `test_ac_recover_set_restores_sources_and_legacy_projection`, `test_bare_cr_exposes_rules_and_holds_without_equating_planning_inputs` | Selected sources and modes restored; literal IDs, marked reservations and held consumers preserved. The coordinator's 36 BOM and line-ending combinations agreed structurally; all 72 absent or stale observations failed. |
| AC-RECOVER-GAP | `test_ac_recover_gap_rejects_an_adapter_without_reviewed_source`, `test_rejects_identity_bound_content_even_if_it_repins_itself` | Modified adapter and self-repinned manifest rejected. Independent QA also rejected missing, indirect, wrong-mode and altered dependency inputs. |

## Task 0.3: Repair drift reporting

- Depends on: none
- Needs: none
Rule scenario: BR-DRIFT => AC-DRIFT-NOTICE
Rule scenario: BR-DRIFT => AC-DRIFT-BREAK
Rule readiness: ready
- Outcome: Public checks and private status share version semantics without requiring repository Issues.
- Owner/resolver: CI maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:github-cli
- Skills reviewer: global:github-cli
- Skills qa: global:verification-before-completion
- Inputs: Workflow run 50908496720, existing source pins, simulated release and issue responses
- Produces: drift-report
- Write paths: .github/workflows/version-check.yml, bridge/drift.py, tests/test_drift.py
- Exclusions: superpowers-bridge/source-versions.json
- Shared resources: ci:drift
- Acceptance: Both Issues settings preserve the validation verdict; repeat drift is deduplicated and missing lookup is not green.
- Check: test_drift.py
- Stop: Tests require live publication, configuration changes or invalid pin promotion
- Resume: Provide offline fixtures or separately authorize a hosted check

**G25 · apply:0.3.** The two addition digests below plus workflow SHA-256
`978dd565e2e153263f9e26787daa4a8265ad876924bdea20715cd49c35def99b`
identify the reviewed slice. `bridge-drift-03` (Sol) released `ci:drift`.
Focused run: RED 10 tests, 12 assertion failures including subtests, exit 1;
GREEN 10 passed, exit 0. Focused strict types clean. Independent review
`review-03` (Astra) and offline replay `qa-03` (Sol) passed; the role
preferences were not model guarantees. No hosted run or pin promotion.

| BR-DRIFT scenario | `policy_test` in `DriftTest` | Independent replay |
| --- | --- | --- |
| AC-DRIFT-NOTICE | `test_notice_success_with_issues_disabled_never_writes`, `test_notice_repeat_updates_existing_issue_on_later_page` | Summary and notification exit 0; disabled calls only `repos.get`; enabled repeat updates the same notice. |
| AC-DRIFT-BREAK | `test_break_incompatibility_stays_failed_and_retains_qualified_pair`, `test_break_lookup_unknown_is_not_green_when_schema_passes` | Schema failure exits 1; absent version exits 2 in report, unknown, qualified pair retained. |

## Task 1.1: Qualify intent and planner modes

- Depends on: 0.2
- Needs: 0.2 => portable-baseline
Rule scenario: BR-ROUTE => AC-ROUTE-LIGHT
Rule scenario: BR-ROUTE => AC-ROUTE-FULL
Rule scenario: BR-ROUTE => AC-ROUTE-RESUME
Rule scenario: BR-IDENTITY => AC-IDENTITY-MANAGED
Rule scenario: BR-IDENTITY => AC-IDENTITY-STAGE
Rule scenario: BR-IDENTITY => AC-IDENTITY-MISMATCH
Rule scenario: BR-IDENTITY => AC-IDENTITY-STANDALONE
Rule scenario: BR-IDENTITY => AC-IDENTITY-PENDING
Rule scenario: BR-IDENTITY => AC-IDENTITY-IMPORTED
Rule readiness: ready
- Outcome: Validate native route hints and port the planning sequence through handoff without requiring a specific coordinator.
- Owner/resolver: Planning contract maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:writing-plans, global:writing-skills
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: D1, planner semantics, editorial and financial contrasts, native discovery and handoff fixtures with one changed binding at a time
- Produces: route-policy
- Write paths: bridge/planning.py, skills/using-bridge/SKILL.md, skills/bridge-planning/SKILL.md, tests/test_routes.py
- Exclusions: superpowers-bridge/schema.yaml
- Shared resources: planning:method
- Acceptance: Exercise seven routes, five planner operations and three distinct artifact modes. Check identity at both boundaries, including duplicate indexes, a swapped validator and an authorized import with unchanged IDs. Missing artifacts never trigger reconstruction; stop at G21 without execution authority.
- Check: test_routes.py
- Stop: A route broadens the mandate or requires host-specific session names
- Resume: Resolve the ambiguity with the owner and retest its contrast

**G24–25 · apply:1.1.** `bridge-routing-11` (Sol) released `planning:method`.
In the sandbox, `test_routes.py` went from 11 tests with 11 assertion
failures (exit 1) to 11 passing (exit 0). Two new replay contrasts then
failed in 13 tests (exit 1); both fixed, 13 passed (exit 0). Strict types
passed. The coordinator fed actual OpenSpec status to the stage predicate
and independently withheld each of the six prerequisites in turn.

For each skill, five separate unguided samples preceded authoring. On the
three route cases, complete routing improved from 0/5 to 5/5. Fresh readers
`pressure-route-base` and `pressure-route-guided` went from a generic
approval request to FULL/CREATE with both boundary cases and G21, DIRECT
without setup, and RESUME/CONTINUE without recreating a missing plan.
On the second skill, 0/5 controls distinguished the passed six-artifact stage
from the blocked handoff and identified G13, G21 and snapshot-bound holds;
5/5 guided readings did. `pressure-planning-base` incorrectly called the
plan prerequisite unmet; `pressure-planning-guided` separated native status,
stage, handoff and authority, restricted standalone to structure, and kept
import pending through destination checks. These are wording and fresh-reader
contrasts, not runtime skill invocation or adapter qualification.

`review-11` (Astra) found incomplete output-role bindings and missing
observation of sole editable ownership after transfer. `qa-11` (Sol)
passed 13 focused tests but only 92/94 independent checks: Bridge-only
results could fill both validation slots in managed handoff and import.
The coordinator reproduced those cases, including a reassigned index.
Round 1: the first RED had 18 assertion failures in 19 tests, the second
had 12 in 20 tests (exit 1 each); GREEN passed 20 (exit 0). The correction
requires the six output roles and `tasks.md` index, typed validation sources
including native strict mode, and a non-editable source readback bound to
the frozen source, its owner and fresh destination discovery. The coordinator
confirmed 12 missing-output cases across authoring and transfer, five index
reassignments, eight validation conflicts and two valid controls.
An additional import control passed and 12 absent, editable, stale or
mismatched source observations stayed pending without transfer or execution.
Focused Basedpyright reported zero errors, warnings and notes (exit 0).
`review-11-r1` (Astra) passed the nine scenarios on the frozen revision
with no material finding. This reviews typed observations, not their
authenticity on a live host.
`qa-11-r1` (Sol) passed 20 focused tests and 133 independent contrasts
across all nine scenarios (both exit 0). The four frozen hashes matched
after QA. The integrated R1 regression passed 307 tests across the ten
modules then admitted, including eight disjoint guard groups (exit 0).
This regression does not include the subsequent catalog implementation.

| Scenario | `policy_test` in `test_routes.py` | Observation |
| --- | --- | --- |
| AC-ROUTE-LIGHT | `test_ac_route_light` | Four small routes, no setup or inferred grant. |
| AC-ROUTE-FULL | `test_ac_route_full` | Material inclusive limit needs both boundary contrasts and a planning stop. |
| AC-ROUTE-RESUME | `test_ac_route_resume` | Preserve progress, invalidate affected evidence only on amendment, hold absent inputs. |
| AC-IDENTITY-MANAGED | `test_ac_identity_managed` | Native listing, stage, both checks and fresh read matched; missing evidence blocked. |
| AC-IDENTITY-STAGE | `test_ac_identity_stage` | Six done passed with native completion false; a missing prerequisite failed. |
| AC-IDENTITY-MISMATCH | `test_ac_identity_mismatch` | Missing fields, competing indexes and swapped validator blocked. |
| AC-IDENTITY-STANDALONE | `test_ac_identity_standalone` | One explicit independent source qualified only for structure. |
| AC-IDENTITY-PENDING | `test_ac_identity_pending` | Missing permission, mismatches or stale holds kept the transfer pending. |
| AC-IDENTITY-IMPORTED | `test_ac_identity_imported` | Reconciled destination qualified without a grant; reused snapshot rejected. |

## Task 1.2: Resolve configuration

- Depends on: 0.2
- Needs: 0.2 => portable-baseline
Rule scenario: BR-CONFIG => AC-CONFIG-NARROW
Rule scenario: BR-CONFIG => AC-CONFIG-DENY
Rule scenario: BR-CONFIG => AC-CONFIG-ARTIFACTS
Rule readiness: ready
- Outcome: Versioned schema and typed resolver compute effective values plus provenance without modifying sources.
- Owner/resolver: Configuration maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:python-pro
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: D2 example, precedence, locks and deny fixtures
- Produces: effective-policy
- Write paths: configuration/bridge.schema.json, configuration/defaults.yaml, configuration/examples/bridge.yaml, bridge/config.py, tests/test_config.py
- Exclusions: superpowers-bridge/schema.yaml
- Shared resources: config:policy
- Acceptance: D2 validates; unknown keys or modes, implicit standalone, weakened import or duplication controls and denied origins fail with source diagnostics while valid narrowing succeeds.
- Check: test_config.py
- Stop: Resolver would require a new dependency, secret or authority not yet approved
- Resume: Confirm supported dependency strategy and lock semantics

**G24–25 · apply:1.2.** `bridge-config-12` (Sol) released `config:policy`.
`test_config.py` in the sandbox: 17 tests, 30 assertion failures including
subtests (exit 1), then 17 passed. Two more lock/selection cases and three
authority assertions separately failed before correction; 19 passed (exit 0).
Setup errors were not counted as RED. `review-12` (Astra) and `qa-12` (Sol,
19 focused passed, 15/16 independent, exit 1) found indirect removal of a
locked source. The coordinator reproduced six conflicts. Round 1: 23 tests,
seven assertion failures (exit 1), then 23 passed (exit 0). The corrected
resolver checks effective sources at every layer before recording new locks.
`review-12-r1` (Astra) passed. Strict types passed. The coordinator confirmed
six denials and three no-op controls, 81 mode combinations and 512 role
intersections with provenance. An independent Draft 2020-12 validator
accepted D2, the example and defaults and rejected seven invalid variants.
`qa-12-r1` (Sol) independently passed 23 focused tests and 27 probes
(both exit 0), including one-of-two removals, no-op restrictions and
first-offender attribution. The five frozen hashes were unchanged.
Integrated regression: 300 tests passed (exit 0), nine modules plus
eight disjoint guard groups. This used the initial 13 route tests, not
the subsequent 1.1 correction.

| BR-CONFIG scenario | `policy_test` in `ConfigTest` | Observation |
| --- | --- | --- |
| AC-CONFIG-NARROW | `test_ac_config_narrow_overrides_language_and_intersects_roles` | Language changed, roles narrowed, original user layer unchanged. |
| AC-CONFIG-DENY | `test_ac_config_deny_rejects_reenabled_origin`, `test_ac_config_deny_rejects_weakened_review`, `test_ac_config_deny_rejects_locked_model`, `test_ac_config_deny_rejects_unsupported_version`, `test_locked_d2_sources_reject_indirect_removal_at_offending_layer` | Conflicts report the responsible layer and authority without private values. |
| AC-CONFIG-ARTIFACTS | `test_ac_config_artifacts_validates_d2_and_shipped_example`, `test_ac_config_artifacts_rejects_unknown_mode`, `test_ac_config_artifacts_rejects_implicit_standalone`, `test_ac_config_artifacts_rejects_disabled_import_revalidation`, `test_ac_config_artifacts_rejects_duplicate_editable_sources` | D2 resolved as managed; invalid alternatives rejected, not defaulted. |

## Task 1.3: Extend traceable microcontracts

- Depends on: 1.1, 1.2
- Needs: 1.1 => route-policy
- Needs: 1.2 => effective-policy
Rule scenario: BR-GRAPH => AC-GRAPH-MARKED
Rule scenario: BR-GRAPH => AC-GRAPH-REJECT
Rule readiness: ready
- Outcome: Generate and check traceable tasks, resource-aware projections and independent semantic review obligations.
- Owner/resolver: Bundle contract maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:writing-plans
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Existing schema graph, 2.2 parser, rule contract, legacy and adversarial marked plans
- Produces: task-graph
- Write paths: superpowers-bridge/schema.yaml, superpowers-bridge/templates/plan.md, superpowers-bridge/templates/tasks.md, superpowers-bridge/templates/spec.md, superpowers-bridge/scripts/task_dag.py, superpowers-bridge/scripts/rule_contract.py, tests/test_portable_graph.py, superpowers-bridge/scripts/bridge_guard.py
- Exclusions: docs/validation
- Shared resources: bundle:contract
- Acceptance: Parser rejects missing markers, cycles and mismatched outputs; observer catches inverted semantics; unchanged legacy fixtures retain explicit legacy behavior.
- Check: test_portable_graph.py
- Stop: A new field changes legacy interpretation or implies execution from graph state
- Resume: Version the incompatible contract explicitly and qualify both paths

**G22 refinement after initial review.** The first seven-file candidate
`4a373e0b254b15e187724cede56845c2e3ea96231418f853ceda9b7cbf9742d9`
passed 18 focused tests after RED (13 tests, 19 failures) and follow-up
contrasts. Integration stopped at `test_b21_06_schema_route_matches_producer_receipts`:
the historical coverage instruction had disappeared. `review-13` also
identified a mandatory material marker on nonmaterial work, no trace
target for pure removal or rename, and missing IDs in trace diagnostics.
`qa-13` passed 18 focused tests and 30 of 34 independent checks. Reject a
late v2 marker and an unmarked plan paired with a v2 index even at legacy
preflight. Identify fenced-only markers and orphan requirements in errors.

`rule_inputs` only dispatches on a rule marker. Extend 1.3 to the guard's
contract admission, spec dispatch and bounded diagnostics only. Validate
v2 traces independently of material rule opt-in; keep rule v1 conditional.
Bind non-policy removal and rename operations to explicit delta and decision
IDs without making retired rules active. The same manifest output is
reserved sequentially under `bundle:contract`, not duplicated. Removing
only the three receipt hunks in memory recovered base guard blob
`23d09059c8e5615c6194b9fd54d0feaec12c6eb0`. Compare those hunks byte for
byte after integration; 3.3 inherits the accepted parser changes, not
permission to roll them back. The installed guard remains the authority.

**G24–25 · apply:1.3, round 1.** `bridge-graph-13` (Sol) released
`bundle:contract`. In the repository sandbox, discovery limited to
`test_portable_graph.py` went from nine assertion failures in 25 tests
to 25 passing. The historical routing case separately went from one
failure to one pass (RED exit 1, GREEN exit 0 in both runs). The three
pre-existing receipt changes and `tests/test_receipts.py` were preserved.
Focused Basedpyright reported zero errors and warnings.

| Scenario | `policy_test` in `test_portable_graph.py` | Observation |
| --- | --- | --- |
| AC-GRAPH-MARKED | `test_marked_producer_unblocks_both_consumers_but_resource_serializes`, `test_22_task_skill_and_rule_v1_remain_readable` | Both edges retain the producer output, but only one port claimant advances. Legacy reading does not rewrite the plan. |
| AC-GRAPH-REJECT | `test_cycle_rejects_the_task_ids`, `test_mismatched_upstream_output_rejects_both_task_ids`, `test_orphaned_rule_contrast_is_reported_by_id`, `test_structural_pass_does_not_override_independent_semantic_hold` | Reject structural defects by ID. Separately withhold the reversed contrast and its descendant, not unrelated tasks. |

The coordinator checked the 100/101 boundary, 17 structural negatives,
six bounded diagnostics and 972 legacy status/hold combinations. Four
native delta shapes produced distinct snapshots; 29 malformed links
were rejected. Bold delta labels preserved native removal notes.
OpenSpec 2.4.2 resolved the read-only candidate as a project schema in
isolation and validated it with no issues. All eight artifact templates,
edges, the sole tracker and Apply prerequisite matched the expected graph.
This did not replace the installed validation authority.

`review-13-r1` (Astra) accepted both scenarios and reconstructed the
original guard experiment from the preserved hunks. `qa-13-r1` (Sol)
passed 25 focused tests and the historical routing test. Its first
independent probe incorrectly required a `status` field in successful
`project` JSON, producing four false failures. After checking the actual
`phase` and `front` contract, the probe passed 12 marked and 18 rejection
checks (exit 0), without changing the candidate. Inverting Guest denial
held 7.2, 7.4 and 7.5 while 7.3 and 7.6 remained eligible. Both observers
matched the frozen SHA-256 before and after. The compatibility reader
agreed with the reference on 27 IDs and 81 role declarations without
granting writes. Host delivery of pinned skill documents before the first
tool is not evidence of invocation.

**G25 acceptance.** Integrated sandbox regression for 1.3 R1 and 2.1 R1:
355 unique tests passed (exit 0), including all 135 guard cases. The
coordinator accepts the graph implementation and the reviewed DAG digest
below for compatibility checks, not as the authority for this change.

Round 1 SHA-256, sorted by repository path (aggregate over `sha256sum`
lines: `895ff41b482512ea95441ff3e8ac9f4dc791e7c826e8ebfbcc2b0cbb14d707c7`):

```text
3e993b33fcab547bb0fd2e0531c17079c45649beddf6dc663eb88538c59e58ae  superpowers-bridge/schema.yaml
de53328daefd484a4e968130f52737d0bdae8cc5b572022ea103965bf164ca12  superpowers-bridge/scripts/bridge_guard.py
ade9c4aa6f81459df14867b80d2f5191ec4d7518497b3ac92c7cd310ed5cbc97  superpowers-bridge/scripts/rule_contract.py
27b6c5fb39b80f96d4b5f7915f90f296762efa3f236224b04bfe2c0f546c4b92  superpowers-bridge/scripts/task_dag.py
cb0f408e7e9a7f3a91bfd3b75b70651f4e66938520a4a383d6f90b706149e636  superpowers-bridge/templates/plan.md
1400e32d324cf98a881cf0f9223e429c58da6db13b624dfba754148fab7546c7  superpowers-bridge/templates/spec.md
e353ee0c44b5ef11391c8c080082fe87008743a95de93b11a66bfab3665f964a  superpowers-bridge/templates/tasks.md
b2b0dafba9cb3ca346976013b05ae4bcd5ce38f12a95c7ec0cf179900c8f0fbb  tests/test_portable_graph.py
```

## Task 1.4: Resolve profiles by role

- Depends on: 1.2, 1.3
- Needs: 1.2 => effective-policy
- Needs: 1.3 => task-graph
Rule scenario: BR-PROFILE => AC-PROFILE-FALLBACK
Rule scenario: BR-PROFILE => AC-PROFILE-BLOCK
Rule readiness: ready
- Outcome: Record recommended, required, resolved and observed model and reasoning separately per role.
- Owner/resolver: Routing maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:python-pro
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Profile tuples, allowed alternatives, capability and session fixtures
- Produces: role-routing
- Write paths: bridge/routing.py, tests/test_routing.py
- Exclusions: configuration/defaults.yaml
- Shared resources: none
- Acceptance: Explicit equivalent is disclosed, unknown stays unknown, and a hard floor or independence failure blocks the role.
- Check: test_routing.py
- Stop: Only an unapproved substitution could satisfy the assignment
- Resume: Supply a qualified profile or a revised human constraint

**G24–25 · apply:1.4.** `bridge-profiles-14` (Sol) released both paths.
Sandbox discovery for `test_routing.py` went from four failing tests
to ten with 15 failing assertions including subtests, then ten passing.
The coordinator found that a different named author could hide reuse
of the executor session. The new shared-session contrast failed in an
11-test run and passed after comparing both identities (RED exit 1,
GREEN exit 0). Focused Basedpyright was clean.

| Scenario | `policy_test` in `test_routing.py` | Observation |
| --- | --- | --- |
| AC-PROFILE-FALLBACK | `test_ac_profile_fallback_discloses_equivalent_with_unknown_observation` | The recommended and resolved models differ; the allowed replacement and reason are explicit. The actual model remains unknown. |
| AC-PROFILE-BLOCK | `test_ac_profile_block_does_not_lower_reasoning_floor`, `test_ac_profile_block_requires_observation_when_policy_requires_it`, `test_ac_profile_block_requires_review_session_distinct_from_executor_and_author` | A lower level, missing mandatory evidence or reused session blocks qualification and identifies how to resume. |

The coordinator checked 72 combinations of floors, alternatives and
observation requirements (18 eligible), 27 review identity/freshness
cases and 72 explicit author/executor/reviewer combinations. No host
was scheduled. Frozen SHA-256 in write-path order:

```text
55aab03047144ca449a3238aa9a275559dd64774125819f42e7c792b19a7030d  bridge/routing.py
eaf090f3785aef6d063e4967e6a0ac4cb09e26f1e5cc82881dfd466c41174ed0  tests/test_routing.py
```

`review-14` (Astra) accepted both contrasts. `qa-14` (Sol) passed 11
focused and 31 independent checks (exit 0): four fallbacks, four floors,
seven observations, six review identities, five alternatives/locks,
three role restrictions and two challenge triggers. The aggregate after
review was `2b3cafa58b031ad6cf992df1adfff298c29bd8a2aef38a60cfd751c3482b97f2`.

## Task 2.1: Resolve the external catalog

- Depends on: 1.2
- Needs: 1.2 => effective-policy
Rule scenario: BR-CATALOG => AC-CATALOG-MOVE
Rule scenario: BR-CATALOG => AC-CATALOG-AMBIGUOUS
Rule readiness: ready
- Outcome: Portable source lookup returns qualified bilingual catalog candidates without moving the current library.
- Owner/resolver: Catalog integration maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:agents-catalog-cli
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Trusted location mapping, external catalog interface, bilingual alias and duplicate fixtures
- Produces: catalog-api
- Write paths: bridge/catalog.py, bridge/catalog.schema.json, docs/bridge/catalog.md, tests/test_catalog.py
- Exclusions: superpowers-bridge/scripts/skill_contract.py
- Shared resources: fixture:catalog
- Acceptance: Same ID resolves under two locations; unavailable metadata is explicit and no homonym or project root becomes trusted.
- Check: test_catalog.py
- Stop: External metadata is insufficient or implementation requires a library edit
- Resume: Specify the missing producer change for separate authorization; validate the agreed interface

**G24–25 · apply:2.1.** `bridge-catalog-21` (Sol) released `fixture:catalog`.
The 19 tests in `test_catalog.py` first reported absent behavior and then
24 assertion failures including subtests against an inert provider interface
(exit 1). GREEN passed 19 (exit 0); focused Basedpyright was clean.
The coordinator checked the Draft 2020-12 schema, two mapped roots, eight
lexical/semantic queries, two complete details, 22 explicitly unknown
fields, 22 omitted fields and four blocked calls after a parent directory
became indirect. Only fixture metadata was consumed.

| Scenario | `policy_test` in `test_catalog.py` | Observation |
| --- | --- | --- |
| AC-CATALOG-MOVE | `test_ac_catalog_move_discovers_bilingual_aliases_without_preload`, `test_ac_catalog_move_detail_has_each_required_metadata_field` | Same qualified identity and revision on both mappings, no detail preload, complete metadata on demand. |
| AC-CATALOG-AMBIGUOUS | `test_ac_catalog_ambiguous_reports_homonyms_without_selecting`, `test_ac_catalog_ambiguous_discloses_disabled_and_ineligible_rows`, `test_ac_catalog_ambiguous_rejects_indirect_project_root` | Distinct origins retained, disabled rows identified and substituted location refused before provider access. |

`qa-21` (Sol) passed 19 focused and 68 independent checks on the initial
revision. The initial integrated run passed 313 tests before a guard group
timed out (exit 124). Its seven cases and the six not yet started passed in
six smaller groups with unchanged limits (326 total). `review-21` (Astra)
found that the runtime rejected JSON numbers such as version `1.0` and
cost `340.0` that conform to the schema. The coordinator reproduced this
in four of twelve numeric cases, and in four of 648 field variations.

Round 1: `test_catalog.py` had ten assertion failures in 23 tests (exit 1)
then all 23 passed (exit 0). Integral costs are normalized on the copy only.
Focused Basedpyright was clean. The coordinator observed agreement in all
12 numeric and 648 schema contrasts and repeated the two-root checks.
`review-21-r1` (Astra) accepted the correction. `qa-21-r1` (Sol) passed
23 focused tests and 108 independent checks (both exit 0): 19 relocation
and search, five collisions, 16 trust, 29 metadata, 38 numeric and one
cleanup. All four hashes matched afterwards. This is a test of the provider
boundary, not of a search engine or precision lost upstream.

**G25 acceptance.** The same 355-test integration run recorded under 1.3
passed with the four R1 catalog files unchanged. Accept the portable
provider contract, not a production binding.

**Live binding held.** The external producer needs the
[versioned metadata contract](../../../docs/bridge/catalog.md), including observed revisions,
bilingual triggers and aliases, collisions and reviewed resource pins.
Its current `blob` is not a raw skill SHA-256. No producer change or live
qualification follows from successful fixture lookup.

## Task 2.2: Rebuild trusted skill bindings

- Depends on: 2.1, 1.3
- Needs: 2.1 => catalog-api
- Needs: 1.3 => task-graph
Rule scenario: BR-PINS => AC-PINS-REBUILD
Rule scenario: BR-PINS => AC-PINS-DRIFT
Rule readiness: ready
- Outcome: Deterministic role-aware pins and dependency checks preserve the legacy registry contract.
- Owner/resolver: Skill trust maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:agents-catalog-cli
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Reviewed source fixture, helper manifest, scoped roles and independent destination mapping
- Produces: trust-registry
- Write paths: bridge/registry.py, superpowers-bridge/scripts/skill_contract.py, tests/test_registry.py, superpowers-bridge/README.md, superpowers-bridge/README.zh-TW.md, superpowers-bridge/scripts/bridge_guard.py, tests/test_portable_receipts.py
- Exclusions: docs/validation
- Shared resources: bundle:contract, fixture:catalog
- Acceptance: Repeated generation is byte-identical, changed helpers and unauthorized roles fail, and no fixture refreshes the host registry.
- Check: test_registry.py, test_skill_contract.py, test_portable_receipts.py
- Stop: Current checkout bytes would implicitly become the trust source
- Resume: Obtain a reviewed revision, role policy and dependency inventory

**G24–25 · apply:2.2.** `bridge-pins-22` (Sol) released `bundle:contract`
and `fixture:catalog`. Two initial assertions failed in `test_registry.py`:
the old workflow neither reproduced the narrowed TSV nor rejected helper
drift. A later duplicate-row diagnostic failed in a 15-test run. Final
sandbox discovery passed 16 registry, four legacy skill and 25 graph
tests (RED exit 1, GREEN exit 0). Focused Basedpyright was clean.

| Scenario | `policy_test` in `test_registry.py` | Observation |
| --- | --- | --- |
| AC-PINS-REBUILD | `test_ac_pins_rebuild_reproduces_both_files_and_narrows_roles`, `test_migration_preserves_historical_denials_and_never_overwrites` | Two roots yield identical bytes; the standalone consumer accepts reviewer-only access and rejects role expansion. |
| AC-PINS-DRIFT | `test_ac_pins_drift_blocks_a_changed_helper_without_refreshing_registry`, `test_ac_pins_drift_rejects_duplicate_ids`, `test_ac_pins_drift_rejects_symlink_to_identical_helper`, `test_ac_pins_drift_rejects_a_self_consistent_but_unreviewed_role_grant` | Changed helpers, indirect paths, repeated IDs and a matching but unreviewed pair are refused. |

The coordinator checked raw CRLF document pins, six input permutations,
64 migrations, 192 role decisions and four document/helper mutations.
The standalone reader supports the three-column TSV; resource validation
requires the portable API and an independently retained reviewed pair.
No live registry was generated or promoted. Frozen SHA-256:

```text
40d59f0c7ea57349cdcdd5efa52d54b34912d1fad100e0acb48193b715685292  bridge/registry.py
3c2106248b1614c9f56e0d628efa0cd178bca417e98292092ce3e56c941dfe5c  superpowers-bridge/scripts/skill_contract.py
e8f6067729c71625abe122f458a6d6a6b1b20949dbce7cf85bf012c1daf7889b  tests/test_registry.py
```

`review-22` (Astra) accepted both contrasts. `qa-22` (Sol) passed 16
focused and 18 independent checks (exit 0): six rebuild and 12 drift
cases. The reviewed fixture artifacts did not change after rejections.
The aggregate after review was
`d221cf452d6a4ee5185fb14c063be7f20a2c416970706e8c8369aa52af4ddff3`.

**Joint checks for 1.4 and 2.2.** Focused strict typing passed for all
five files. Project-wide Basedpyright remained nonzero: 28 errors in
`test_bridge_guard.py`, 11 in `test_business_rules.py` and 15 in
`test_receipts.py`, matching the baseline counts with zero warnings.
An independent scratch fixture joined the effective configuration, role
routing, catalog detail and destination validation: three eligible roles,
a reviewer skill costing 97 plus a required dependency costing three,
an optional aid costing one and an ineligible entry. These are fixture
estimates, not measured usage or proof of minimum selection.

**G25 acceptance for both tasks.** The first sandbox timed out after
25 completed rule tests (exit 124). The unfinished test and the last
rule test passed separately; all 357 remaining cases passed with the
same limits (exit 0), for 382 unique passing tests in total. Accept
`role-routing` and `trust-registry` as portable inputs to 2.3.

**2026-12-29 · Reopened for external resolution before 5.5.**
Prior acceptances describe earlier bytes. Requalify this contract and its
consumers without repeating operational effects. Keep 5.5 and 5.6 held.
The coordinator owns change artifacts and coverage; retain the same 109
paths. Respect the separate catalog repository boundary.

| Reservation | Inputs and conflict decision | Acceptance |
| --- | --- | --- |
| 2.2 / `root22` | Prior 2.2 hashes, unchanged registry generator, exclusive checkout script and registry test. Borrow both 3.4 bundle READMEs exclusively. | RED then GREEN on both BR-PINS contrasts, focused typing, sandbox regression, review and QA. |
| Independent catalog / `catalog55` | Separate source checkout at `f41df9cf8b3958d0e2ef4584da78ac1e743501d8`, installer, unit template, installer test and catalog README only. No shared mutable input. | RED then GREEN on explicit root, legacy default, unit and hook placement and refusal; isolated Node suite. |
| 2.2 × catalog × 5.4 | Same literal HOME-relative checkout in independent fixtures. The prior clean clone proof is historical after source edits. | Check integration and requalify parity before any switch; no live service, policy, dependency installation, publication or consumer changes. |

1. In `test_registry.py` run the standalone marked consumer with a nested
   external library. Contrast absent mapping, matching pins, role denial,
   drift, malformed or indirect mapping and unavailable or indirect target
   with a valid legacy decoy. Observe assertion failures before implementation.
2. In `skill_contract.py` read the optional operator file beside the TSV
   once per validation with skills. Require an owner-controlled, bounded,
   direct regular file, a single ASCII path (optional final LF), components
   matching `[A-Za-z0-9_.-]+` except `.` and `..`, never the preserved
   `.agents.remove` tree. Resolve `skills` below that checkout without
   following links. Default only on absent file. Preserve TSV, role, raw
   pin and portable helper checks; no project or environment override.
3. Reconcile both bundle README skill sections, including version and
   deployment limits. The separate catalog opt-in is `--root <relative>`;
   require a matching installer checkout and local Git hooks. Keep the
   original interface, reject conflicting files without overwriting them.
   Freeze both sources before independent acceptance. No fixture qualifies
   a host or authorizes any operational step.

**2.2 · Second reader reconciliation.** `root22` released the four
initial paths. At admission `291e3ec8` the registry suite went from
15 assertion failures (19 tests, exit 1) to 19 passing plus four legacy
checks; focused typing passed. A separate Git-backed rehearsal then
accepted the mapped candidate but refused first verification (`skill_pin`):
`portable_skill_pins` read the legacy path independently. Revalidate before
borrowing the shared 1.3/3.3 guard and 3.3 portable receipt tests under
`root22` alone. Keep `tests/test_receipts.py` unchanged.

4. Exercise the Git-backed first and final callback with a valid external
   document and no usable legacy document. Demonstrate RED before correcting
   `portable_skill_pins`. Use the same operator resolver for independent pin
   readback, preserving registry, role, pin and drift checks. Demonstrate
   rejection on changed mapped bytes even with a valid legacy decoy.
   Do not carry raw local paths into portable evidence. Reconcile the
   existing addition claims without adding paths.

**2.2 · R1, before acceptance.** Both authors released the initial
candidate `149c933307f3bce5dcdfe612234a14bbd50f4f0c6313b6b5339953bcbbc22067`.
All 650 Python IDs and 12 Node tests passed in isolation. QA passed
28 additional contrasts. The independent reviewer could not verify
the digest and requested changes. The coordinator confirmed that an
identical `post-rewrite` at mode `0600` was accepted and a missing unit
was created. The integrated probe already used `Projects/library` but
the three source fixtures did not share that spelling.

5. Reserve only `tests/test_registry.py` for `root22` to align the
   mapped fixture with `Projects/library` in the receipt test. Separately
   reserve the independent catalog installer, its test and README for
   `catalog55`. Use that literal in the catalog tests too. Require a
   failing regression for a byte-matching, non-executable hook, then
   reject it in preflight without overwriting, repairing or creating
   other files. Check usable hook modes and legacy behavior. Recheck
   affected suites, integration, hashes and independent review and QA
   on the new candidate. No live changes or new paths.

**2.2 · R1 results and R2 reservation.** Preflight `79728ba4` admitted
R1. Both authors released the ten-file set. SHA-256 of `sha256sum` lines
in the order below, relative to each repository:
`6fe11f592c8ad17180d4d8135752bc5fd3691f9979ba715b5ca7d6d3e35cd6aa`.

```text
68b74f37496ae9cc26c9931e9fd41bdb3a92e9353661e0a33b7cb8d1bd18d583  superpowers-bridge/scripts/skill_contract.py
4e12d548306aea83108ea2c44e7397ff8ee10efa40f067fb5f26bde58151fa44  superpowers-bridge/scripts/bridge_guard.py
4b9e676f4dcdd6f3cb12c8e6e289e0a11286d2c9a8bbd56cccf662edc7bbd689  tests/test_registry.py
73e518ce024bedd24c1d55f122f024ac55e7672943a49c88aebb98655cc9dc9e  tests/test_portable_receipts.py
ac26834bc1d47adfee99e4499722e3204fee18a97eb303ca594754cbb2c90287  superpowers-bridge/README.md
1fce2fca3a2cccaf5b406436ab60be1bc96fd1db643f1e94e9a604b26fb3afaf  superpowers-bridge/README.zh-TW.md
8fa812e7b7c8963fbbb77fdc6899e164211a6f2aa315e943ebfac1880ec46e63  catalog/src/install.mjs
eeb8d84d646cc0127b42c967b028de91991abc1fd309f557fb4127790de4d46c  catalog/agents-catalog.service.in
e0ba27fe85e4c42e05c314a9f46e6f4a822f40185e2f6d82d479eb504fac49f1  catalog/test/install.test.mjs
76143ebce3405ba91b2941984bb186c5d5306a426979b88f5838970cb4b0e100  catalog/README.md
```

RED `Missing expected exception` → GREEN for the existing-hook case.
All three mapped fixtures now agree. The coordinator observed 649 passing
Python IDs and one timeout (exit 124) across 93 groups. All 252 contrasts
of that summary test passed in nine slices, then the original method passed
intact alone in 101.318 seconds with the same sandbox limits. Count 650
unique IDs, not one uninterrupted run. Focused typing passed; global
Basedpyright 1.40.1 still reported 28 + 15 + 11 errors as above.
`qa22R1` checked the digest twice and passed 65 Python tests, 13 Node tests
and 13 independent CLI controls. `review22R1` confirmed both corrections
but could not compute the digest and requested changes on hook creation.

The coordinator compared both installer hashes in isolation. With existing
parents and umask `0022` both created five `0700` hooks. Only R1 rejected
the pre-existing `0600` hook without writes. With `0100` or `0177` both
returned success on first creation with five `0600` hooks; R1 refused
them on re-entry. This is a residual of the same executable-hook rule.

6. R2: reserve only the external `catalog/src/install.mjs`,
   `catalog/test/install.test.mjs` and `catalog/README.md` for `catalog55`.
   Keep all Bridge inputs and the unit template frozen. Add a failing
   fresh-install regression, then refuse incompatible creation masks
   before writes without changing process policy or repairing files.
   Preserve successful ordinary installs and idempotent readbacks.
   Repeat both contrasts, Node regression, joint checks, independent
   review and QA with before/after digests. No activation or publication.

**2.2 · R2 offline acceptance, 2026-12-29.** Reference preflight
`eb153090603824b5fdeed0a6978729b11a47e22358512978fdc947110973de99`
admitted 2.2 only. `catalog55` (Terra) released the three reserved
paths. Replace only these rows in the R1 hash list, in place, to obtain
the ten-file R2 digest
`b97fd01e4f07baad62e24d5c0182f86cee6abaa9fc0caa777e16e5afb912dd6a`:

```text
63f7f0ff035dd317ea8036e165ceb71b5ce8fc277c3181c64e03f8bd66342474  catalog/src/install.mjs
9d972e983ee7244f6010f1b7ec6153c6d837b5557d0a7ae264e778e306b50e05  catalog/test/install.test.mjs
7aa1d8f8f65b005f2ea0bdcc2360b66de7c643a95d7c7d9fa31cfd9d5ac71ffe  catalog/README.md
```

With parents present and mask `0100`, the new regression failed on R1
(`Missing expected exception`). In isolation, `node --test test/install.test.mjs`
passed 12/12 on R2. The coordinator confirmed syntax and 16/16 catalog
tests, 28 creation cases (20 refusals, eight successes) and eight
restrictive readbacks. Masks `0100` and `0177` no longer produced
non-executable hooks or partial writes. The six Bridge files and unit
template match R1; the 650 Python results and typing limitations above
carry forward, not a new Python run.

`review22R2` (Luna) and `qa22R2` (Sol) each confirmed the R2 digest
before and after and returned PASS. Review confirmed `Projects/library`
across all three fixtures, the shared resolver and drift checks for both
BR-PINS contrasts, and the installer fixes. QA ran
`node --test --test-concurrency=1 test/*.test.mjs` (16/16) and 14/14
independent probes, including missing unit versus missing hook, no-op
re-entry, unchanged masks, existing-hook refusal and legacy defaults.
The joint sandbox resolved 570 pins and 1,710 role assignments, created
one `0600` unit and five `0700` hooks without the legacy tree, and
rejected a conflicting unit without creating hooks. The two bundle
guides and catalog example distinguish the opt-in from the default.

Accept `trust-registry` for the source candidate only. The 109 repository
paths exclude the separate catalog checkout. Four catalog files there
differ from the previously verified clone; this is not clean source
parity. No installed reference, registry, service or consumer changed.
Keep 5.5 and 5.6 blocked pending operational qualification. This is
neither global Verify nor human acceptance.

## Task 2.3: Qualify minimum skill sets

- Depends on: 2.2, 1.4
- Needs: 2.2 => trust-registry
- Needs: 1.4 => role-routing
Rule scenario: BR-SELECTION => AC-SELECTION-NONE
Rule scenario: BR-SELECTION => AC-SELECTION-CHANGE
Rule readiness: ready
- Outcome: Select or explicitly waive specialist loads by phase and role with controlled emergent discovery.
- Owner/resolver: Capability selection maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:agents-catalog-cli, global:writing-plans
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Ten phases, role pins, host budget and optional versus material discovery fixtures
- Produces: skill-selection
- Write paths: bridge/selection.py, tests/test_selection.py, docs/bridge/skills.md
- Exclusions: configuration/defaults.yaml
- Shared resources: fixture:catalog
- Acceptance: No irrelevant preloads, no missing role masked as none, optional discovery logged and scope-changing discovery held.
- Check: test_selection.py
- Stop: Required capability is unavailable or conflicts with scope
- Resume: Validate an allowed equivalent or replan the affected IDs

**G23–25 · apply:2.3.** `bridge-selection-23` (Sol) released all three
paths and `fixture:catalog`. The independently observed upstream digest
in 2.2 then 1.4 write-path order was
`3c5f85d6d4fae5cbd9c1b0d04bd1c85c0cd3993a8956c022e92c0e5f38f51658`.
Sandbox discovery for `test_selection.py` went from 19 failing assertions
including subtests in 11 tests (exit 1) to 11 passes (exit 0). Focused
strict typing passed with zero errors and warnings.

| Scenario | `policy_test` in `test_selection.py` | Observation |
| --- | --- | --- |
| AC-SELECTION-NONE | `test_ac_selection_none_keeps_specialist_in_review_and_retains_qa_outcome`, `test_ac_selection_none_rejects_empty_rationale_or_omitted_role` | Only review requires the specialist. QA still owes a comparison. An omitted role or blank rationale holds the task. |
| AC-SELECTION-CHANGE | `test_ac_selection_change_records_qualified_optional_without_expanding_required_set`, `test_ac_selection_change_holds_material_discovery_and_requires_revalidation` | An eligible aid stays optional. New writes, services or missing mandatory skills require resolution and revalidation. |

The coordinator exercised 90 budget and dependency combinations, the
100 pairs of declared and requested phases, eight material changes, 18
unknown metadata cases and two document changes with two restored
controls. At 99 tokens the required 97 + 3 did not fit; at 100 it did,
and at 101 the additional optional aid qualified without becoming
mandatory. These are offline estimates, not a live catalog qualification.
Frozen SHA-256 in write-path order:

```text
b390138111be79546dcab7f69f9a3b4fbeb319dc2655b6532fbe0747a20b74a8  bridge/selection.py
e08b64769ae34a558700a76fc7313be751302eb62b08ef56c492da791468972e  tests/test_selection.py
d18d15814972716c23c2faf074ce12f3bbca85f137a88231b1f280d56f79b05e  docs/bridge/skills.md
```

**First review · not accepted.** On aggregate
`df87f682abccaeebd94543c1ad111e6aa8ed89a36a69fde35f9402a8bdd00e80`,
`qa-23` (Sol) passed 11 tests and 14 independent groups (exit 0).
`review-23` (Astra) found a missing AC-SELECTION-NONE contrast.
With exemptions forbidden, a blank optional ID counted as a declaration
and its later rejection was nonblocking. The coordinator reproduced
this for four malformed IDs with on-demand resolution both enabled
and disabled. Reject malformed declarations before the optional policy
check, while keeping a valid but unavailable optional ID dispensable.

**Correction 1.** The same owner released the reservation again.
`test_malformed_declared_ids_hold_before_resolution_with_either_on_demand_policy`
and `test_malformed_optional_discovery_is_not_a_dispensable_skill_decision`
cover validation before lookups, including the original bypass.
`test_canonical_optional_ids_remain_nonblocking_when_missing_disabled_or_unavailable`
preserves the positive contrast. RED: 14 tests, 60 failing subcases
(exit 1). GREEN: 14 passed (exit 0). The coordinator checked 50 valid
and 222 malformed optional inputs against the catalog schema and repeated
the 220 selection contrasts. All 12 guide links resolved.

The integrated run started before the correction. Its selection group
ran the updated 14 tests, including all three new regressions; the other
382 tests were unaffected. All 40 groups passed (exit 0), covering the
396 unique IDs in the corrected discovery list. Frozen replacement:

```text
693bf9fa597937f7037614c7d93092d2de0ceb1ce43bda88f117c5cf2c9cb7a8  bridge/selection.py
bbf1c49bb9b786441981c12478298abc8e29950bcb5dfcae5bb34b09e8b462bf  tests/test_selection.py
edfa91a946bed0f1518ec263adc20130afc21b38a8d8a38094168c8056ec5571  docs/bridge/skills.md
```

**G25 acceptance.** `review-23-r1` (Astra) confirmed the correction
and both scenarios. `qa-23-r1` (Sol) passed 14 focused tests and 85
independent outcomes (exit 0): four exemptions and obligations, six
optional and five material changes, 62 declaration and grammar cases,
and eight mixed discoveries. Focused strict typing passed. The aggregate
remained `f7190756d320f220b36e393091fa69a261838b4a9b3be96d481692e0b1c3a56d`.
Accept `skill-selection` as a portable input, not a live qualification.

## Task 3.1: Expose one deterministic interface

- Depends on: 0.3, 2.3
- Needs: 0.3 => drift-report
- Needs: 2.3 => skill-selection
Rule scenario: BR-INTERFACE => AC-INTERFACE-SAME
Rule scenario: BR-INTERFACE => AC-INTERFACE-ERROR
Rule readiness: ready
- Outcome: Common CLI and tool dispatcher normalize requests and expose explicit unavailable operations until their handlers qualify.
- Owner/resolver: Interface maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:python-pro
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: D3, guard and stack-check interfaces, operation list, synthetic handler
- Produces: bridge-envelope
- Write paths: bin/bridge, bridge/cli.py, bridge/envelope.schema.json, tests/test_interface.py
- Exclusions: superpowers-bridge/scripts/bridge_guard.py
- Shared resources: cli:interface
- Acceptance: Each operation validates a common envelope, equivalent callers agree, missing handlers return unavailable, and plan cannot dispatch.
- Check: test_interface.py
- Stop: Unknown operations would fall through to a shell or expose a write
- Resume: Restrict dispatch to reviewed named handlers and prove negative controls

**G23–25 · apply:3.1.** `bridge-interface-31` (Sol) released all four
paths and `cli:interface`. Preflight candidate
`7f13def8ea492c8baa2ab55cd68dc496d85c3db0d64eb239ce7d52af2cc97ac8`.
The coordinator checked the 0.3 and 2.3 inputs (write-path aggregate
`f8f6fe9eedf067eed5ee1b4a135f763fe8116f6d524454f6405619fde1e5f8a7`).
The first sandbox discovery of `test_interface.py` with
`-k test_ac_interface_same -k test_ac_interface_error` produced 20 failed
exit assertions in two tests (no launcher, exit 1). Full focused discovery
passed six tests (exit 0) after correcting the FOCUSED fixture's stop
expectation against `qualify_route` and restoring executable mode.

| Scenario | `policy_test` in `test_interface.py` | Observation |
| --- | --- | --- |
| AC-INTERFACE-SAME | `test_ac_interface_same`, `test_cli_binds_only_named_package_handlers`, `test_planning_cannot_route_to_another_operation` | CLI and native JSON agree, trusted bindings are independent of the consumer directory, and planning neither dispatches work nor grants execution. |
| AC-INTERFACE-ERROR | `test_ac_interface_error`, `test_malformed_json_returns_a_negative_envelope`, `test_trusted_project_never_yields_a_packet_on_error` | Unknown operations, missing fields, malformed transport, absent bindings and negative handler results produce a reason without usable data or packet. |

**First review · not accepted.** On aggregate
`bad6717e4a2bb53c6c131c6e8198c1deff5d6847d32e423b64e9c9ae31bf9231`,
`review-31` (Astra) passed static review and `qa-31` (Sol) passed six
tests and 29 independent checks. The coordinator validated Draft 2020-12,
four classifications, ten unavailable operations, 41 negative requests,
five malformed inputs, ten trusted fixtures and 50 invalid results.
However, three valid task IDs reached a ready v2 front but failed both
the schema and the dispatcher due to an unrelated 12-digit component cap.

**Correction 1.** `test_schema_task_pattern_accepts_only_literal_ids`
and the CLI/native cases failed nine subcases in seven tests (exit 1)
before aligning the envelope and parser with the DAG's ASCII decimal
grammar. Seven tests passed (exit 0), with no focused type errors or
warnings. The coordinator held the output name fixed and confirmed six
exact IDs through the DAG, schema, dispatcher and executable, including
leading zeros and 5,000-digit components. Eight malformed IDs failed.
The owner released the paths and resource again. Frozen replacement:

```text
c5893d3ea1f35a8bcdcea62840e761e455a0ba1f590ec71c03ae5057542f863c  bin/bridge
c3905e64788e8dbd84601b64fdf1319eed98e54021a5942e07cfae8a5ac5ab56  bridge/cli.py
6b7fc3360040bcee99fd42d9575fcbf4fe8f58f3ad680f43156b1552251fe48c  bridge/envelope.schema.json
69af39bd88ff3584dfaa0d3efaadcf1334271e703a11570473acc86dd022e89c  tests/test_interface.py
```

**G25 acceptance.** `review-31-r1` (Astra) confirmed both scenarios
and the exact DAG grammar. `qa-31-r1` (Sol) passed seven focused tests
and 84 CLI invocations including 72 CLI/native pairs (exit 0) after
correcting the QA expectation that a handler error must discard valid
request context. It discards data and packet, not request identity.
No changes to fixture bytes, modes, paths or mtimes were observed.
The integrated run started before the correction but group 29 ran all
seven corrected interface tests. All 41 groups passed (403 unique tests,
exit 0). The frozen aggregate remained
`4d15a92cd981631c378fe16084046e8587a3b0d86b3fb48c987f1ecdc712b018`.
Accept `bridge-envelope` as a query contract. Success for projection used
a trusted fixture, not the future 3.2 handler or a live host adapter.

## Task 3.2: Derive context by literal ID

- Depends on: 3.1, 1.3
- Needs: 3.1 => bridge-envelope
- Needs: 1.3 => task-graph
Rule scenario: BR-PACKET => AC-PACKET-CLEAN
Rule scenario: BR-PACKET => AC-PACKET-STALE
Rule readiness: ready
- Outcome: A new session can consume a role packet without chat history or a writable second plan.
- Owner/resolver: Projection maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:writing-plans
- Skills reviewer: global:architecture
- Skills qa: global:software-development/acceptance-verification
- Inputs: Immutable role and graph snapshot, accepted outputs, operator holds and the 100 versus 101 fixture
- Produces: role-packet
- Write paths: bridge/projection.py, bridge/packet.schema.json, tests/test_packets.py
- Exclusions: superpowers-bridge/templates/plan.md
- Shared resources: cli:interface
- Acceptance: Clean consumer reproduces both outcomes with bounded references; moving identical files, changing owner or mode, other changed bindings and insufficient budgets yield no usable stale packet.
- Check: test_packets.py
- Stop: Essential evidence is omitted or unrelated session history is needed
- Resume: Fix canonical inputs or resize the contract and regenerate

**G23–25 · apply:3.2.** `bridge-projection-32` (Sol) released all three
paths and `cli:interface` after both deliveries. The accepted 3.1 and 1.3
inputs in dependency and write-path order retained aggregate
`6f7f5a257ec5b393220da7b0b6fb8f4d5857b97b812d5a41a4450e14df4a0b9b`.
Focused observations below use the repository sandbox with unittest
discovery restricted to `test_packets.py`.

**Initial delivery · not accepted.** Nine tests failed 29 assertions
(exit 1); the separate native import isolation regression failed once
before the packaged DAG binding. Ten passed (exit 0). On aggregate
`8060daea71cd525c422f5879c8eb8595713d84033ae9a780c291c3dbe5ab0e98`,
`qa-32` (Sol) passed ten tests and 57 CLI/native pairs. All 413 integrated
tests passed. `review-32` (Astra) found a contender reserving resources
without its accepted input, and loss of role obligations and exemptions.
The coordinator reproduced both and four out-of-contract skill IDs.

**Correction 1.** Seventeen assertion failures in 17 tests (exit 1)
preceded the production changes. The fixture moved role selection
defaults into its shared builder. All 17 passed (exit 0); strict focused
types had no errors or warnings. Freeze in write-path order:

```text
de475899b862640c712c48dc2d7e0a491a47ca6cfbf7d30601bd28ec84880a17  bridge/projection.py
be736dfc1c3a9f89dc6864ffe23e08c72e1d548e2ea9cb21a5234147f7efc040  bridge/packet.schema.json
9800dba6407a9878384a60f09c7399e720b5d31e040a68671236cc4486c6f7b8  tests/test_packets.py
```

| Scenario | `policy_test` in `test_packets.py` | Observation |
| --- | --- | --- |
| AC-PACKET-CLEAN | `test_ac_packet_clean`, `test_unaccepted_contender_does_not_reserve_pending_resource`, `test_role_local_selection_retains_qa_obligation_with_justified_none` | Project only eligible work. Preserve both outcomes, decision and accepted input, task and role obligations. Only the executor sees declared writes. Marked work retains reservations. |
| AC-PACKET-STALE | `test_ac_packet_stale`, `test_selection_context_is_snapshot_bound_bounded_and_revalidated`, `test_packet_budget_never_truncates_essential_context` | Reject prior snapshots and edited packets. Enforce the exact byte boundary without truncating scenarios or role evidence. |

`review-32-r1` (Astra) passed. `qa-32-r1` (Sol) passed 17 tests and
76 CLI/native pairs (17 successes and 59 expected refusals per surface,
runner exit 0), including relocation with identical bytes. The coordinator
composed the marked graph, selection and role routing with the executable.
Three isolated processes read the packets. After an unsupported model
setting prevented a one-shot check, `reader-32-r1` (Luna) received only
the exact executor packet as task data. With no tool calls it identified
100 accepted, 101 rejected, DEC-LIMIT, the input, both write paths,
exclusion and stop/resume, without inferring permission. Coordinator
checks included 144 contention projections, 36 hold projections, 216
selection combinations, 66 stale bindings, nine role-selection changes,
11 syntax pairs and all 25 single-field omissions for each role.

**G25 acceptance.** All 420 integrated tests passed in 44 disjoint
sandbox groups (exit 0). Accept `role-packet` on aggregate
`e2a84b640096599154dde39948924d24bdab45a4716a3c03c175978bd5a74604`
as a bounded structural projection. Hosts still have to capture current
trusted inputs independently. Neither a digest nor a packet grants work.

## Task 3.3: Reconcile independent evidence

- Depends on: 3.2, 0.2
- Needs: 3.2 => role-packet
- Needs: 0.2 => portable-baseline
Rule scenario: BR-PROOF => AC-PROOF-VALID
Rule scenario: BR-PROOF => AC-PROOF-INVALID
Rule readiness: ready
- Outcome: Distinguish skill delivery, invocation and observed exercise while retaining exact candidate binding through retrospective.
- Owner/resolver: Verification maintainer and prior experiment owner
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:python-pro
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Reconciled guard and receipt experiments, candidate manifest, per-role expected results and clock-independent replay fixtures
- Produces: evidence-contract
- Write paths: superpowers-bridge/scripts/bridge_guard.py, bridge/evidence.py, skills/bridge-execution/SKILL.md, tests/test_portable_receipts.py, tests/test_receipts.py, docs/bridge/migration.md, docs/bridge/migration.zh-TW.md
- Exclusions: docs/validation
- Shared resources: bundle:contract, cli:interface
- Acceptance: Accept valid none per role and exact repeated verification; reject replay, changed candidates, self-review, incorrect load order and unsupported claims.
- Check: test_portable_receipts.py
- Stop: Original uncommitted guard work remains unreconciled or a proof relies on worker self-report
- Resume: Confirm ownership and reviewed integration base; provide a qualified observation source

**Provenance · 2026-12-27.** The operator confirmed the 26 December guard
and receipt test are project work. Reconciliation starts at the G22 guard
blob and test digest recorded here, not a clean replacement. The callback
checks unique role digests and re-evaluates the candidate, but cannot itself
prove a native invocation or validate justified `none` for every role.
Keep the independent observation requirement; provenance does not satisfy it.

**Observation scope for implementation.** On the initial 2.3 candidate,
the coordinator matched a parent assignment to a distinct host session,
the pinned skill bodies in its first task message, and the ordered calls
and returns. The host's complete nested-call records identified the same
focused sandbox command with error then success across an implementation
edit. Sixteen command-level mutations and twelve session, ordering and
correlation mutations failed the independent checks. The separate QA
terminal notifications reported exit 0 for its focused and independent
runs. Do not promote a successful outer call to a successful nested
command, or treat an incomplete nested record or printed summary as one.

Use those sources only for their observed fields. Delivery in an assignment
is not an autonomous skill invocation; a file read is not one either.
An unobserved invocation remains unknown and a required one must hold.
The coordinator must independently bind the expected outcome and verify
the frozen bytes. A fixture can test this contract but cannot qualify a
live adapter. Private arguments and raw session logs stay outside the
repository. This evidence does not approve the OmO specialist pin.

**G22 source reconciliation · portable implementation only.**
`readiness-proof-33` (Astra) reviewed the boundary, not the private
host events. The coordinator matched three distinct host sessions to
the exact correction, review and QA assignments of 3.1 round 1 and to
their respective candidate identities. The coordinator correlated the
test edit, focused command and failure, then the implementation edit,
same command and success. Eighteen mutations of event type, order,
command, correlation or result were
rejected. For 3.2 round 1 the same sandbox invocation was verified across
RED and GREEN, separately from its two different display labels.

Use independently acquired observations and expectations for those
fields only. The additional source hold can clear for implementing and
testing the portable validator after fresh preflight. No invocation,
adapter qualification, operational release or final Verify is inferred.
Reconcile on the accepted 1.3 guard digest
`de53328daefd484a4e968130f52737d0bdae8cc5b572022ea103965bf164ca12`;
retain the protected regression unchanged and keep the bundle standalone.

**G23–25 · apply:3.3.** Preflight candidate
`1c8ae787bbc01a389c78519c4d65304247c759dd21a9071c77b2ba1db0e28143`,
snapshot `4df458ce623cbdbb01093aa0d25162c184f9d4dca1b056408b5480c1719ff271`.
The ordered 3.2 and 0.2 inputs retained aggregate
`0dcb1beb2fd30970865017966b682903ca0f94a4a70bd286cab4ccca60278971`.
The coordinator matched separate assignments, pinned skill delivery and
host sessions. All edits by `bridge-proof-33` were observed on Sol high;
Astra also appeared during initial reporting. These are observed models,
not required profiles or proof of autonomous skill invocation.

**Initial delivery · held.** In the repository sandbox, unittest discovery
restricted to `test_portable_receipts.py` failed two assertions in two
tests before implementation (exit 1), then passed 14 tests (exit 0).
The three protected tests passed. One group timed out; the remaining
test passed separately, covering all 434. On five-path aggregate
`2a6a50596c89ad696154cb165f16afe60e643ec31c208e65fd9679cd264db1c6`,
`review-33` found unbound pins, edits and owner decisions, lost diagnostics
and rejection of valid optional invocation. `qa-33` passed 40/41 contrasts:
the first Verify incorrectly required an existing retrospective.

**Correction 1 · held.** Eleven intended assertion failures in 21 tests
preceded implementation (exit 1); 24 portable and three protected tests
passed (exit 0). On aggregate
`a3e244954aa9a1389f3fa88f8731712668d7b0f37e71e8afec5b8805bc15c147`,
`qa-33-r1` passed 36 evidence, six owner and three authority contrasts
after correcting an owner fixture. Its monolithic attempt timed out;
the coordinator passed 444 tests in 51 disjoint groups. Independent
checks covered 64 legacy controls and 16 complete Git-backed first/final
cycles. All 1,704 event mutations, 48 incomplete owner scopes and 18
concurrent changes were refused. `review-33-r1` found an ordinary
callback exception could disclose private text in a traceback. The
coordinator reproduced this in both phases.

**Correction 2.** The initial diagnostic fixture had eight failures and
two escaping errors. After asserting the actual exception types and
messages, the same focused command produced ten assertion failures
in 26 tests without runner errors (exit 1). The coordinator observed
test edits before that RED, the guard edit afterwards, then the same
command passing 26 tests and the separate protected three passing
(exit 0). Focused strict typing was clean. Freeze in write-path order:

```text
6fda5be003d622c4c09941d9fddb933a670cf26cb8f4a8ed8ebeecd30da065ee  superpowers-bridge/scripts/bridge_guard.py
cd84f2fda4c1d737d537288b3401eb0d020e7743ed6cfb8ee92c813e498afc1c  bridge/evidence.py
f53c31d85fa7c9808c7ecc1649702be5dfe68c5bb63beeba4d43c170f8fae86d  skills/bridge-execution/SKILL.md
5ff0f19f163ff8466c1d2ca67f9cbb34833ace1c9c80299732b36b8d119ca4b5  tests/test_portable_receipts.py
be650cda7c0215ca6007ca814288957c902923ae17c0c006afa7aedaa46f05ff  tests/test_receipts.py
```

| Scenario | `policy_test` in `test_portable_receipts.py` | Observation |
| --- | --- | --- |
| AC-PROOF-VALID | `test_ac_proof_valid_accepts_justified_none_without_dropping_role`, `test_first_verify_can_pass_without_a_retrospective`, `test_first_verify_must_precede_retrospective_and_reverify_must_agree` | Keep the role result; bind the provisional first pass to the independently observed completion, retrospective and matching recheck. |
| AC-PROOF-INVALID | `test_ac_proof_invalid_rejects_digest_only_receipts`, `test_replay_is_rejected_across_calls_and_within_one_candidate`, `test_review_cannot_reuse_author_or_session`, `test_guard_rereads_candidate_and_retrospective_after_callback`, `test_both_verify_phases_bound_unexpected_callback_exceptions` | Reject unsupported or stale evidence. Return bounded diagnostics without hiding process interruption. |

`review-33-r2` (Astra high) passed 29 tests. `qa-33-r2` (Sol high)
passed 26 + 3 and independent contrasts, separating an initial combined
replay and unexpected-event fixture. Eight exception cases per phase
preserved bounded diagnostics and both process controls propagated.
The coordinator checked 14 first/final outcomes including rendered
tracebacks. The execution skill stayed unchanged from correction 1:
the initial unassisted reader inverted terminal order; a first guided
reader missed identity and oracle details. A fresh Luna reader with the
revised skill recovered those and the sequence, then clarified preflight,
QA rationale and characterization in a follow-up, not a single response.

**G25 acceptance.** All 446 tests passed in 52 disjoint sandbox groups
(exit 0). Author, reviewer and QA released their reservations. Accept
`evidence-contract` on aggregate
`6867f8d6c4ee141db6a898e6db0981fd95959ef8b507a76d822cddb861935d00`
for portable implementation evidence. The last file retains its original
G22 disposition. Replay custody, native invocation and live adapter
qualification remain independent requirements.

**Historical integration hold · 5.2 and G26.** The reference's per-task evidence
format requires real policy RED/GREEN for linked scenarios. Bind each
operational contrast to its own test-first rehearsal in 5.2, recording
the actual test owner and results separately from live readback.
The candidate portable observer also requires two manifested edit paths
for behavioral executors. It cannot attest a no-write operation as an
implementation. Before adoption the release owner must reconcile that
boundary with independently observed operational proof. Do not invent
edits, reuse receipt IDs, apply characterization or infer authority
from rehearsal. No live Verify or release decision was made here.

**2026-12-28 · Reopened for the authorized external evidence extension.**
Preserve the preceding acceptance as historical. Requalify the additive
contract before releasing 5.3. Downstream checks remain historical while
this prerequisite is open. The 109 manifest paths are unchanged. Serialize
the shared 1.3 guard and 5.2 runbooks under this reservation; keep the
protected receipt regression byte-identical. Start from the five digests
above and the R2 runbooks. The coordinator owns change artifacts and
coverage dispositions; freeze fresh digests after the author releases.

1. In `test_portable_receipts.py` demonstrate AC-PROOF-VALID through the
   actual Git-backed first/final callback, plus AC-PROOF-INVALID contrasts
   for absent/incorrect authority, scope, role, rules, target, revision,
   call order, source, replay and drift. Observe intended assertion failures
   in the prescribed sandbox before production edits.
2. In the checkout guard expose validated rule/scenario pairs to the
   portable callback and allow only bounded diagnostics. Keep standalone
   imports, structural evidence, legacy and installed reference unchanged.
   In `bridge/evidence.py` add an explicit, independently expected external
   proof only for non-characterization executors with **zero declared
   writes** and nonempty exact rule links. Missing manifested edits are
   never a fallback. Reject mixed proofs. Require a distinct scoped grant
   tied to the operation, target and approved revision; observe approval
   before the actual nested action and a separate nested readback against
   independent oracles, after required skills and before result and freeze.
   Keep all existing identity, pin, review, QA, replay and G26–29 checks.
   The trusted coordinator must independently qualify the sources and
   authorize the literal task/scope; neither an ID nor a record grants it.
3. Retain `policy_test` provenance and genuine rehearsal RED/GREEN with
   5.2. Structural references must identify their actual owner and cannot
   supply live proof. Hold if the reference cannot represent real evidence.
   Reconcile the execution skill and both migration runbooks. Repeat the
   focused command, protected tests, typing, regression and integration;
   require independent review and QA of frozen bytes. No live operation,
   release, adapter qualification or human acceptance follows from fixtures.

**G23–25 · external evidence extension, offline acceptance.** Admission
`b0de033b0a0391e35c64a9b54c43a18d03faa57aed7f6b8a8fa20b05cd8716ec`,
snapshot `3eb7a06fbfc39e3774570a2b5119368ab70141cdc28885a2d15dd4863b6d1813`.
`ext33author` (Sol) ran the proof protocol with `test_portable_receipts.py`.
After correcting the characterization fixture, 39 tests produced 36
assertion failures (exit 1, independently reproduced). Additional scope
and exercise contrasts brought that to 41 failures before production
edits (exit 1). The same command passed all 39 after implementation;
the three protected tests also passed (exit 0). No protected bytes
changed. The ordered 3.2 and 0.2 input aggregate above was unchanged.

| Scenario | `policy_test` in `test_portable_receipts.py` | Observed boundary |
| --- | --- | --- |
| AC-PROOF-VALID | `test_ac_proof_valid_external_executor_completes_git_backed_first_and_final` | A separately authorized fixture operation passed both callbacks with the same preparation. |
| AC-PROOF-INVALID | `test_ac_proof_invalid_external_requires_separate_authority`, `test_external_requires_independent_nested_action_and_readback`, `test_external_nested_calls_start_after_the_required_predecessor`, `test_external_first_verify_rereads_manifested_bytes_after_callback` | Weak authority, incomplete or reordered observations and concurrent edits failed. |

Seven-path aggregate in write order:
`131cfcdd84c914a7078c40a9d87380214d805a9a33fd7b892624f85c247d2126`.
After coverage reconciliation, reference preflight
`9b10cf8c818858f74fcca12d7bf8b94c86650c7c948154bde1c228ba244f67f3`,
snapshot `d0793694efaac19786ab60a01ea024021e88dca39069c51743f7481aaedbcc68`,
was unchanged after regression. `ext33review` (Astra) passed static
contract and quality review from the execution skill. `ext33qa` (Sol)
recovered the holds from the Traditional Chinese runbook, checked English
parity, passed 39 + 3 tests and observed two positive outcomes and 39
expected refusals using two modeled operations. The coordinator checked
34 links and anchors. All three reservations were released.

All 644 unique tests passed intact in 86 disjoint repository sandbox
groups (643 in 85 groups and the long guard method alone, exit 0).
Focused strict typing passed. Global Basedpyright 1.40.1 still reported
the same 54 errors in the three test files listed under 5.2. Accept
`evidence-contract` for the portable extension only. Structural policy
evidence remains necessary; the reference and its schema are unchanged.
No real operation, host qualification or final Verify is implied.

## Task 3.4: Diagnose and document installation

- Depends on: 3.3, 0.3
- Needs: 3.3 => evidence-contract
- Needs: 0.3 => drift-report
Rule scenario: BR-INSTALL => AC-INSTALL-DEFAULT
Rule scenario: BR-INSTALL => AC-INSTALL-SHADOW
Rule scenario: BR-DIAGNOSIS => AC-DIAGNOSIS-LOCAL
Rule scenario: BR-DIAGNOSIS => AC-DIAGNOSIS-MANAGED
Rule readiness: ready
- Outcome: Bilingual entry points and read-only doctor agree on effective schema, versions, supported setup, upgrades and recovery.
- Owner/resolver: Documentation and distribution maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:project-documentation
- Skills reviewer: global:project-documentation
- Skills qa: global:verification-before-completion
- Inputs: D1 artifact bindings, D4, native installation sources, resolved schema cases and mixed-version fixtures
- Produces: adoption-guide
- Write paths: bridge/doctor.py, tests/test_doctor.py, README.md, README.zh-TW.md, CLAUDE.md, docs/roadmap.md, docs/roadmap.zh-TW.md, superpowers-bridge/README.md, superpowers-bridge/README.zh-TW.md, superpowers-bridge/templates/adopters/CLAUDE.md.fragment.md, superpowers-bridge/templates/adopters/CLAUDE.md.fragment.zh-TW.md, docs/bridge/guide.md, docs/bridge/guide.zh-TW.md
- Exclusions: docs/validation
- Shared resources: cli:interface, docs:entry
- Acceptance: Test all four precedence levels and missing project; compare structural, pending import and managed results independently from execution grants. Fresh readers reach matching effective installation and removal instructions in both locales.
- Check: test_doctor.py
- Stop: Guidance would change active configuration by default or promise unproven support
- Resume: Verify the native method and label remaining limits

**G23–25 · apply:3.4.** Preflight candidate
`96953e7458ead362f2ceafaff854b964e74f52c732c6e42faac334297f5e48f8`,
snapshot `e8945f33c1fe0bebcceddd6aa25a43fb44c6543fabba0e11e5a244b824ddf77f`.
The ordered 3.3 and 0.3 inputs retained aggregate
`d23e5d105e143109a9507db05f2d0112e4a4f05e27794ca21484f5f5a6463168`.
`bridge-doctor-34` (Sol) retained the existing README and maintainer
edits. The coordinator correlated assignments, skill delivery and
independent sessions; delivery is not proof of invocation. Focused
command in the repository sandbox throughout:
`python3 -m unittest discover -s tests -v -p test_doctor.py`.
RED exits were 1, GREEN 0.

**Initial delivery · held.** Ten failures in seven tests preceded doctor
implementation; seven passed, then nine after follow-up contrasts.
Those early input-field failures alone did not isolate provenance.
All 455 tests passed on
`9b5b70b91d447a9ba70624d27a325480a478afbb3645e2eb68998dcd730edb04`.
`review-34` and `qa-34` held the result. The coordinator reproduced
wrong schema files, invalid shadows, ambiguous missing evidence and
overstated coverage. Linux lookup also contradicted the config-directory
installation guidance.

**Correction 1 · held.** 38 failures in 22 tests, then 41 in 24,
preceded 24 passing tests. Three further failures in 27 preceded
27 passing tests. All 473 passed on
`3c8f5a9e082130d5823fcc4c3520bece0f0fea013bd10e9b7fbaf21c622ff57a`.
`qa-34-r1` passed 31 independent pairs. `review-34-r1` identified
unbound change overrides, stale plan identity and missed origin
conflicts without inventory. The coordinator reproduced these and
extended the controls to incomplete or competing task sources.

**Correction 2 · held.** 13 failures in 38 tests, then 12 in 40 before
the respective changes; 40 passed before and after refactoring.
All 486 passed on
`0c7a7f8515df2fdd9bfe1ff7574d30b19ad2ce17ae716374045dbd04d1b82697`.
`review-34-r2` and `qa-34-r2` found the inverse provenance error:
repeating a false user or package origin at the project's exact slot
could yield integrated planning. The coordinator reproduced it with
POSIX and Windows paths, including incomplete inventory.

**Correction 3.** New tests preceded 11 assertion failures in 45 tests
without runner errors. After the doctor edit, all 45 passed and focused
strict typing was clean. The exact project slot now implies project
origin and vice versa, independently for each supplied observation.
Omitted roots remain unknown; a checked absence excludes project origin.
Freeze in write-path order:

```text
e7573f8789228d7d6518cba5fcf7bb271faea6cda4de4313d5baeae710812260  bridge/doctor.py
023691c140d090bdcfdcec888a9bb4d06d2a04577cb6658bbb5a9e51a389897d  tests/test_doctor.py
1a95086515c8b1f3681cc13aaca8bff3b1264eb6564ffd5354e4ba91337f5be4  README.md
8888d2c2667e6b7cd9846c8ee534bb3155f0ba3ea19cc9a17437d866415c946b  README.zh-TW.md
69e3fef7653d8f9d5d01919d2dcdaf119c7df5bab350edeaff5645d3bf9504fb  CLAUDE.md
955176f25b9d576e139ae8e5b5a48db7e0a230258bb0f57f5767b5f4b8506f7d  docs/roadmap.md
6bddce9e5f12a6ad8b0286aba1681f6aaa3627488fa97e28b5f783c20ce977c0  docs/roadmap.zh-TW.md
039cdab38d0c68ffb145d48fd135934b5157d72be0a1aaf42ecce020ecb71c40  superpowers-bridge/README.md
9be32f019b3f07ffa6ec1da7e26d3a034a64e9b42382b5c47cd15e9e4d51796c  superpowers-bridge/README.zh-TW.md
4c73120abd08b405375da806215ddafae9ce08f79eb263244f888b500d0672d9  superpowers-bridge/templates/adopters/CLAUDE.md.fragment.md
f05fa3fd73c86dfb1e20b779994f5136ccf7cbd299d744ffb2d2b057fa07bbad  superpowers-bridge/templates/adopters/CLAUDE.md.fragment.zh-TW.md
664268aec8e5749e4de50d6a7cee619952e907b8c1e7b49eff19991980702d8d  docs/bridge/guide.md
bf40c4a3261d74138b577390075eedc1431bce71c04759bd2eeb92872dcc86ec  docs/bridge/guide.zh-TW.md
```

| Scenario | `policy_test` in `test_doctor.py` | Observation |
| --- | --- | --- |
| AC-INSTALL-DEFAULT | `test_ac_install_default_reports_resolved_bundle_not_an_adapter`, `test_ac_install_default_rejects_wrong_winner_file_or_bundle_name` | Bind the actual schema file and review pins; do not infer an adapter. |
| AC-INSTALL-SHADOW | `test_ac_install_shadow_resolves_change_explicit_engine_and_project_directory`, `test_project_slot_cannot_be_the_user_or_package_winner_without_candidates`, `test_project_slot_cannot_be_a_nonproject_candidate_without_which` | Check selection and provenance independently, without rewriting settings. |
| AC-DIAGNOSIS-LOCAL | `test_ac_diagnosis_local_keeps_structural_success_and_pending_import_separate`, `test_ac_diagnosis_local_rejects_changed_input_and_wrong_task_source` | Keep unavailable and pending separate; do not infer a managed owner. |
| AC-DIAGNOSIS-MANAGED | `test_ac_diagnosis_managed_reports_rediscovered_identity_without_grant`, `test_managed_agreement_cannot_qualify_a_false_project_slot_origin` | Bind both validations to rediscovery. Even consistent records do not cure a false origin or grant execution. |

**G25 acceptance.** `review-34-r3` (Astra high) passed 45 tests and
independent origin controls. `qa-34-r3` (Sol high) passed 45 tests,
47 independent CLI/dispatch pairs, 64 local links and both examples.
The fixture sandbox lacked OpenSpec. Separate read-only native QA closed
that hold: Linux OpenSpec 2.4.2 resolved the user bundle under
`XDG_DATA_HOME` and failed with only `XDG_CONFIG_HOME` (expected exit 1).
`schema which` and `schema validate` returned the same directory;
`schema.yaml` measured separately as
`d90c64c585ac6eb2253d325ebfca73377f1d6b6b1ee95c0538061f6ee7bf2e87`.
The 20-file reference matched D1. The coordinator observed the four
precedence levels and missing project separately, checked 237 pairs,
six bilingual commands and 56 links; fresh readers recovered the Linux
destination and safe removal in both locales. All 491 tests passed in
53 disjoint sandbox groups (exit 0). All reservations released. Accept
`adoption-guide` on aggregate
`3ea689b06ae7f1ee1262e131d87952247c0e6e4aa273752994095240a4f714aa`.
Doctor interprets supplied observations, not automatic D2 preference
discovery, live adapter proof, an installation or release authorization.

## Task 3.5: Export a validated whole-plan contract

- Depends on: 1.3, 3.4, 3.6
- Needs: 1.3 => task-graph
- Needs: 3.4 => adoption-guide
- Needs: 3.6 => observational-verify
Rule scenario: BR-DELIVERY => AC-DELIVERY-REPLAY
Rule scenario: BR-DELIVERY => AC-DELIVERY-STALE
Rule readiness: ready
- Outcome: Publish a deterministic read-only export and exercise an offline single-change consumer without a second parser.
- Owner/resolver: Delivery interface maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:python-pro
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: D1–D4, checkout planning capture, policy links, synthetic R06 six-task fork and join
- Produces: delivery-export
- Write paths: superpowers-bridge/scripts/export_contract.py, tests/test_delivery_export.py, superpowers-bridge/templates/plan.md, superpowers-bridge/schema.yaml, superpowers-bridge/README.md, superpowers-bridge/README.zh-TW.md, skills/bridge-planning/SKILL.md
- Exclusions: docs/validation, tests/test_receipts.py
- Shared resources: bundle:contract
- Acceptance: Preserve all validated delivery fields, stable literal identity and separate revisions; reject invalid inputs, retain transitive holds, demonstrate no duplicate bindings and no authorization.
- Check: test_delivery_export.py
- Stop: Parser duplication, inconsistent input capture, missing required pins or any target-side execution
- Resume: Reconcile the trusted reader, revalidate the same scope and repeat both contrasts

2026-12-30 · Phase T uses `writing-plans` for this amendment. Use the
proof protocol above and [delivery scenarios](specs/bridge-delivery/spec.md).
Test the new script by path, `--repo ROOT --change DIR --repository-id KEY`.
Require one JSON result or bounded nonzero rejection, never a partial plan.
Consume `planning` with mandatory coverage and skills. Bind policy links
through the accepted 3.6 capture, not Markdown scraping. Hold until
3.6 delivers these links and releases the guard. Prove v1/v2, leading zeros, exact
Needs, all role skills, limits, criteria, traces when present, rule changes,
stale input refusal and a versioned canonical technical hash distinct from
raw plan SHA and snapshot. Test-only R06 consumer: closed duplicate-safe map,
four PRs, review and QA, repeat in reverse, cancellation and criterion
change. No operational transport. Reconcile sizing and the public command
in both languages. Preserve 2.2 installation and all prechecks.

## Task 3.6: Verify independent observational outcomes

- Depends on: 3.3
- Needs: 3.3 => evidence-contract
Rule scenario: BR-OBSERVATION => AC-OBSERVATION-VALID
Rule scenario: BR-OBSERVATION => AC-OBSERVATION-REFUSE
Rule readiness: ready
- Outcome: Bind explicit no-write results to independent observations through the supported host Verify integration.
- Owner/resolver: Verification maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:python-pro
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: D1–D4, accepted 3.3 extension, guard context, independent host observations and expected role results
- Produces: observational-verify
- Write paths: superpowers-bridge/scripts/bridge_guard.py, bridge/evidence.py, tests/test_portable_receipts.py, skills/bridge-execution/SKILL.md, docs/bridge/guide.md, docs/bridge/guide.zh-TW.md, superpowers-bridge/templates/verify.md
- Exclusions: docs/validation, tests/test_receipts.py
- Shared resources: bundle:contract, cli:interface
- Acceptance: All three observation modes pass Git-backed first and final checks only on matched independent evidence; other proof branches stay strict and standalone Verify refuses absent trust.
- Check: test_portable_receipts.py
- Stop: Missing observation or oracle, unqualified trust boundary, drift or relaxation of behavioral, external, policy or independence requirements
- Resume: Reconcile host inputs and frozen bytes; repeat the affected positive and negative controls

Follow the same proof protocol for both linked scenarios. Start at guard
`4e12d548306aea83108ea2c44e7397ff8ee10efa40f067fb5f26bde58151fa44`.
Provide a supported embedding entry point binding the guard to
`bridge.evidence.validate` with independent host inputs and replay custody,
not a CLI-loaded plug-in. Exercise investigation, independent review and
independent QA through real first/final guard calls. Require explicit
matching structural and host proof only for non-characterization tasks
without writes. Bind target, procedure, result, criteria and evidence to
the candidate, observed before freeze with unchanged scope and no effects.
Never infer this mode from missing edits. No substitution for policy tests.
Test the refusal scenario one mutation at a time; retain protected tests,
ordered role events, pins, distinct sessions, rereads and bounded errors.
Expose validated rule links on the existing planning capture for 3.5;
test that the pairs match the policy without altering legacy CLI output.
Serialize the shared resource.
Record additions and changed disposition hashes after freeze, then refresh
coverage. No product-wide PASS, retrospective or live qualification here.

| Phase T preflight review | Resolution |
| --- | --- |
| 3.6 vs 3.5 | The exporter needs validated pairs from the guard capture. Deliver and freeze 3.6 first; contention alone would not be an edge. |
| 3.6 | Test both observation phases and capture in the receipt suite; no host qualification from synthetic inputs. |
| 3.5 | Test editorial equivalence separately from stale evidence; the closed map is test-consumer logic, not a Bridge parser or production dispatcher. |

## Task 4.1: Qualify operations separately

- Depends on: 3.3, 3.4
- Needs: 3.3 => evidence-contract
- Needs: 3.4 => adoption-guide
Rule scenario: BR-MATRIX => AC-MATRIX-SPLIT
Rule scenario: BR-MATRIX => AC-MATRIX-STALE
Rule readiness: ready
- Outcome: Conformance suite and matrix distinguish documented, simulated, observed, controlled and fully qualified scopes.
- Owner/resolver: Integration QA maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:software-development/regression-matrix
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Normalized envelope, qualification and admission contracts, host-native refusal controls
- Produces: adapter-suite
- Write paths: adapters/contract.json, bridge/qualification.py, tests/test_conformance.py, docs/bridge/compatibility.md
- Exclusions: configuration/defaults.yaml
- Shared resources: adapters:contract
- Acceptance: Each tuple is independently invalidated on drift; a fixture or successful parse cannot raise the live guarantee.
- Check: test_conformance.py
- Stop: No observation distinguishes abstention from an actual pre-effect veto
- Resume: Record a lower ceiling or obtain a qualified no-effect probe

**G23–25 · apply:4.1.** Preflight candidate
`ea9959eec4f407b6388e268c2f22f8f16e374d2f2cb88fd16378804cccca0459`,
snapshot `99931d418665c382c147fd24751181462da85d296306f1ba7b2a0af35a860d44`.
Ordered inputs 3.3 and 3.4 retained aggregate
`2311339f7e782ed428064a97cfb1b66e943c8d8d294be6aa65b7967c0675a5a9`.
The coordinator matched the assignments, delivered skills and independent
sessions. Delivery does not establish invocation. `bridge-matrix-41`
(Sol) used the repository sandbox for
`python3 -m unittest discover -s tests -v -p test_conformance.py`.
RED exits were 1, GREEN 0.

**Initial delivery · held.** Eight assertion failures preceded production.
An incomplete config fixture caused an intermediate error, not a RED.
Subsequent contrasts exposed six binding failures and two absent-evidence
failures before 10 tests passed. The author's grouped regression began
before the last edits and is not the frozen integration proof.
`review-41` and `qa-41` held aggregate
`d26ee1ab5b115ce2593576ee4c8d7a53865f3af2832008ab00bce72a2d918461`.
The coordinator reproduced promotion despite request drift in the extra
journey, execution or effects after refusal, and contradictory accounts
of one call. No live operation was involved.

**Correction 1.** Same author, 32 failures in 16 tests then 34 in 17
before production changes. All 17 passed after reconciling correlated
trials by session and call, and again after both guide sections changed.
The transport schema was unchanged. Frozen ordered SHA-256 rows:

```text
933d1449dd850fd193fc689d74b8161f2baabfb6d6db5f45289d502b1af5a9ba  adapters/contract.json
6bcf3b7bea7a484427dcc8471d94e5b545b052f0db4ed62a408979b7873d8755  bridge/qualification.py
308605203de540b257a46e2045a2d48190786a11708010f95f035e3fe59c515e  tests/test_conformance.py
fbf3cccf8257bda19fae4c21f251f237b37cbf0ce8df6bd9b146b79183494bdb  docs/bridge/compatibility.md
```

| BR-MATRIX scenario | `policy_test` in `test_conformance.py` | Observation |
| --- | --- | --- |
| AC-MATRIX-SPLIT | `test_ac_matrix_split_keeps_veto_delivery_and_fixture_distinct`, `test_correlated_argument_drift_caps_every_trial_role_at_l3`, `test_executor_entry_or_effect_despite_refusal_caps_at_l3`, `test_same_call_refusal_contradicts_positive_or_only_end_to_end` | Separate projection, observation, veto and independent journey. Drift or a refusal violation caps at L3; a dispute confined to the optional control cannot prove L5. |
| AC-MATRIX-STALE | `test_ac_matrix_stale_invalidates_only_affected_row`, `test_effective_policy_digest_binds_all_named_split_inputs`, `test_controls_cannot_borrow_another_root_or_target` | Require fresh controls for the changed row; preserve independent rows and reject missing policy inputs. |

**G25 acceptance.** `review-41-r1` (Astra) passed 17 tests and 63 probes;
`qa-41-r1` (Sol) passed 17 tests and 182 probes. The coordinator verified
226 contrasts including all 30 prior refusal failures, 105 additional
field comparisons and eight guide links. Focused strict typing was clean.
All 508 tests passed in 54 disjoint sandbox groups (exit 0). All reservations
released. Accept `adapter-suite` on aggregate
`88908b59588d863ab1a1bb64a738a8a5c9f57febe7b0ea8cc810039d97f88331`.
This establishes offline classification only. Native provenance, control,
policy acquisition and authorization require separate evidence; no live
host or adoption was qualified. The 4.2 specialist hold remains in force.

## Task 4.2: Bind OmO through Senpi

- Depends on: 4.1
- Needs: 4.1 => adapter-suite
Rule scenario: BR-SENPI => AC-SENPI-VETO
Rule scenario: BR-SENPI => AC-SENPI-OBSERVE
Rule readiness: ready
- Outcome: One Senpi extension and OmO profile expose the common tool and distinguish veto from observation.
- Owner/resolver: OmO integration maintainer and skill trust owner
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:architecture, global:omo
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Effective OmO and Senpi extension contracts, reviewed OmO guidance, direct and delegated event fixtures
- Produces: senpi-binding
- Write paths: adapters/senpi/index.ts, adapters/omo/profile.json, tests/test_senpi_adapter.py, docs/bridge/omo.md
- Exclusions: adapters/contract.json
- Shared resources: host:omo
- Acceptance: Denied edit has zero effects; final-argument drift is identified and no parallel sibling infers another result.
- Check: test_senpi_adapter.py
- Stop: Local OmO guidance differs from its pin; no implicit refresh or reliance on it
- Resume: Trust owner provides a reviewed matching source or approves a qualified replacement and updates role bindings before admission, independently of phase 5 cutover

**Operator hold · 2026-12-28 (superseded).** The owner chose to keep 4.2 suspended.
The versioned document matches the registry but the active document
does not. The installed validator reads the active file, not the Git
object. Preserve the local edits and the pin. The missing `senpi-binding`
holds 5.2 and its successors. Do not infer an operational grant from
acceptance of the other bindings.

**Successor decision · 2026-12-28.** The operator authorized replacement
of the suspended documentary pin and reopening 4.2. This supersedes the
4.2 holds recorded at 4.1 and 4.3. The installed role validator rejected
the old pin and accepted the reviewed active guide at SHA-256
`8b42f46553937786bb65c1a1e8533f9aa41727c380be3ade740e7af39632a9b2`.
Only the `global:omo` digest changed; the guide and roles did not.
This resolves specialist admission, not host qualification or completion.
5.2 still requires the accepted binding and its other inputs.

**G23–25 · apply:4.2.** Preflight candidate
`0ef5e6c25353cda5a8fb941d5c22a4b592094fa6855ced7e515bfc0d7c4b6205`,
snapshot `314653398ace963853c88bd1594afb7436984599c171f85ffaeb3acaf05752fe`.
The 4.1 input retained aggregate
`88908b59588d863ab1a1bb64a738a8a5c9f57febe7b0ea8cc810039d97f88331`.
The specialist hold in its [matrix](../../../docs/bridge/compatibility.md#drift-and-current-limits)
is historical; see the [successor binding](../../../docs/bridge/omo.md).
No live row was promoted.

`bridge-senpi-42` (Sol) used the repository sandbox with
`python3 -m unittest discover -s tests -v -p test_senpi_adapter.py`.
Veto, drift and replay failed before implementation. The initial ten
tests and 596 integrated tests passed at
`ba4938d70ad9bbf58d9cfcaca761c28cb19f239798e302b7ced940b023d4f51b`.
Despite the initial offline review and QA passes, the coordinator
reproduced a rejected recording promise with one effect, no hold and
an unhandled rejection. The parallel assertion also filtered out the
denied ID. Do not use that candidate.

**R1 · 1/5.** The same author observed four assertion failures with
`-k async_` (exit 1), then 14 passes (exit 0). Replaying the final tests
against the prior TypeScript bytes in memory reproduced just those four
failures. On R1 the rejected pre-call recorder held the edit with zero
effects and no unhandled rejection; a synchronous control ran once.
Failures during observation leave missing evidence, not a veto.
`review-42-r1` (Astra) and `qa-42-r1` (Luna) independently passed 14/14
on the ordered four-file aggregate
`08dfe0f1fe2cb3e4adc4b5467bd72c1a51013267e364db83d284434bf8c55973`.
These were observed model substitutions for review and QA; reasoning
settings are not inferred. QA read the pinned regression matrix by
path after automatic delivery missed it. All reservations released.

| BR-SENPI scenario | `policy_test` in `test_senpi_adapter.py` | Observation |
| --- | --- | --- |
| AC-SENPI-VETO | `test_ac_senpi_veto_out_of_scope_before_effect`, `test_ac_senpi_veto_parallel_sibling_cannot_use_denial_as_success` | No excluded effect. The full result list contains only the two permitted IDs, in completion order. |
| AC-SENPI-OBSERVE | `test_ac_senpi_observe_final_argument_drift_without_veto` | Changed digest and correlated result, no private body, no retroactive veto. |

Seven isolated controls on OmO 5.1.201 with a deterministic provider
verified read-only classification without authorization, exclusion,
another hook's refusal, direct and nested edits, sibling IDs and final
argument drift. The changed edit **did execute**. The provider, policy
and assignment were synthetic. No production provenance, delegated
worker, other write channel, L4 or L5 is established.

**Local acceptance.** Accept R1 as the offline `senpi-binding`. The
integrated checkout passed 600/600 tests in 63 disjoint sandbox groups
without skips, exit 0. Strict TypeScript and focused Basedpyright passed.
Global Basedpyright 1.40.1 still reported 54 errors in `test_bridge_guard.py`,
`test_business_rules.py` and the preserved `test_receipts.py`. This is
not a global typing pass. The installed preflight rejected unclassified
additions on resumption and passed after binding the four R1 paths below.
Ordered 4.1–4.7 and 5.1 rows retained aggregate
`f5dbc57f337c9d2e8797b0fa5cf46bb6b8b7106c73e5ec76ad9e13d35dba6bcf`.

## Task 4.3: Reconcile OpenCode

- Depends on: 4.1
- Needs: 4.1 => adapter-suite
Rule scenario: BR-OPENCODE => AC-OPENCODE-TARGET
Rule scenario: BR-OPENCODE => AC-OPENCODE-OPAQUE
Rule readiness: ready
- Outcome: Local server plugin checks actual post-decode paths and separates known providers from opaque calls.
- Owner/resolver: OpenCode integration maintainer
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:architecture, global:opencode
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Reviewed branch versus installed adapter delta, server location, tool decoder and provenance fixtures
- Produces: opencode-binding
- Write paths: adapters/opencode/index.mjs, tests/test_opencode_adapter.py, docs/bridge/opencode.md
- Exclusions: adapters/contract.json
- Shared resources: host:opencode
- Acceptance: Disallowed move and decoded target have zero effects; matched name alone and other OpenChamber servers get no attestation.
- Check: test_opencode_adapter.py
- Stop: OpenCode guidance differs from the registry pin, or final executor, order or backend is unknown for mandatory control
- Resume: Reconcile and bind the reviewed specialist before admission; qualify the composition or explicitly constrain the supported operations

**Document binding only.** After independent review and the trust owner's
OpenCode-only decision, the registered document matched the reviewed source
at `4bfc77ff79c165135638c9d8d689b11a11610bec` (SHA-256
`3c4b97b1dda6f3f5713dd3f94af2cdb2c2f45eab7426390bf12753f5fd60f631`).
Role sets and all other entries were unchanged. This resolves the design's
specialist requirement, not 4.1, host qualification or permission to act.
Limit implementation to the local contract and opaque-operation refusals
until the actual composition is independently established. Keep 4.2 held.

**G23–25 · apply:4.3.** `bridge-opencode-43` ran the repository sandbox
with `python3 -m unittest discover -s tests -v -p test_opencode_adapter.py`.
Initial RED: 11 failures, then one cleanup failure in 12; GREEN: 12.
`review-43` held the backend diagnostic despite `qa-43` passing the
original controls. The coordinator reproduced it at all three visits.
The initial aggregate is recorded under 4.4.

**R1 · shared correction boundary for 4.3 and 5.1.** Preflight candidate
`9bbad210c48f0cd0603ebfd21262c599e01c620241dcb40ec36da8730323eb48`,
snapshot `9f9b214e03f246a0b70cd6d3ca2c49800065aeaf595c4727291a58065afb673b`.
The coordinator checked the 4.1 input, role deliveries and independent
sessions. Both corrections used the original Sol/high authors, new
Astra/high reviewers and new Sol/high QA, not the preferred profiles.
The focused RED runs exited 1 and GREEN runs exited 0. Focused strict
typing passed. The coordinator retained all 583 prior test IDs and
added three. All 586 passed without skips in 60 disjoint repository
sandbox groups, exit 0. The ordered SHA-256 rows for 4.3–4.7 then 5.1
matched before and after integration, aggregate
`003aca7a5c0aa6f7bd437c5d2905f13d953865b5abf34dc1645f455601737bbd`.
All reservations released. This is a local integration check, not G26.

**OpenCode R1.** Six subtests failed on the prior classification; all
13 tests then passed. Node syntax check passed under `--jitless` with
the V8 flag warning. `review-43-r1` passed 13; `qa-43-r1` passed 13
and 28 independent probes. The coordinator verified 18 combinations.
Accept the offline `opencode-binding` at
`a0f80ef9bd06f7980fb72de887444695109313b51c0f2cc2d480dbec3b284626`.
The server, plugins, decoder and permissions were not qualified live.

| BR-OPENCODE scenario | `policy_test` in `test_opencode_adapter.py` | Observation |
| --- | --- | --- |
| AC-OPENCODE-TARGET | `test_decoded_excluded_target_has_zero_effects`, `test_every_decoded_patch_endpoint_including_moves_is_checked`, `test_permitted_control_executes_once_without_exposing_arguments`, `test_native_refusal_is_not_retried_or_converted` | Excluded targets stopped before execution; allowed control ran once. A refusal thrown inside the executor proves error propagation, not prevention of entry. |
| AC-OPENCODE-OPAQUE | `test_changed_or_unknown_backend_is_opaque_at_every_visit`, `test_skill_shadow_and_virtual_reader_remain_opaque`, `test_call_or_composition_drift_refuses_without_effects` | Other or missing backend: opaque before, at final or after gate (0/0/1 gate calls, no executor). A changed binary remains binding drift. |

## Task 4.4: Requalify Codex

- Depends on: 4.1
- Needs: 4.1 => adapter-suite
Rule scenario: BR-CODEX => AC-CODEX-PATCH
Rule scenario: BR-CODEX => AC-CODEX-GAP
Rule readiness: ready
- Outcome: Scope Codex vetoes to the actual version and emitted events without modifying native grants.
- Owner/resolver: Codex integration maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:codex
- Skills reviewer: global:architecture
- Skills qa: global:software-development/regression-matrix
- Inputs: Local candidate hook, current event and native trust model, multi-file fixtures
- Produces: codex-binding
- Write paths: adapters/codex/pre_tool_use.py, adapters/codex/hooks.example.json, tests/test_codex_adapter.py, docs/bridge/codex.md
- Exclusions: adapters/contract.json
- Shared resources: host:codex
- Acceptance: Entire mixed patch refused before effects; unhooked shell continuation explicitly unqualified; allowed control still honors native refusal.
- Check: test_codex_adapter.py
- Stop: Only an old-version test or parsing evidence exists for required coverage
- Resume: Qualify the current composition or narrow the supported scope

**G23–25 · apply:4.4–4.7 shared evidence.** Preflight candidate
`d92a4cf58549cda5cde5f9b4d6c2578dfb872edcd29dd0baf758e78ac1ae28e8`,
snapshot `5ca1cce5751deb657be119d8da948cd612ec20739f26d9c584c59d0c3fe0a9c8`.
All four consumed the accepted 4.1 aggregate above. The coordinator verified
distinct author, review and QA sessions and the pinned skill deliveries
(not proof of invocation). Observed Sol/high, Astra/high and Sol/high
respectively, not the preferred profile tuple. Each author ran
`python3 -m unittest discover -s tests -v -p <Check>` in the repository
sandbox. RED assertion failures exited 1; focused GREEN and independent
test runs exited 0. R1 test-only additions did not change production.

The coordinator checked ordered SHA-256 rows in write-path order, modes
and unchanged inputs. All 583 discovered IDs passed in 60 disjoint
sandbox groups, no skips, exit 0. An earlier argument-forwarding error
ran zero tests and is not evidence. The six-output aggregate was
`b69ee5a9dad01223a984f68b8eff5c3df559bab59b37c7dea7ade479fcdf4a3b`.
This run included two **held** slices, not accepted by this receipt:
4.3 `559e829eae1c129e29abc3008e4b3e07ed1aab3ae935fefcacc53767fbfdfce5`
(other or missing backend classified as binding drift rather than opaque)
and 5.1 `9387bb1478dfbe218c10238371a4c5814f2b60cc27a36b26bf6eb41e044fba4d`
(different token meters still produced a synthetic aggregate gain of 2,880).
Both findings were reproduced; new bytes require new integration evidence.
Seven provisional addition claims identified the untracked inputs at
correction preflight. The current dispositions bind the accepted R1 bytes.
Focused Basedpyright 1.40.1 was clean. Project-wide typing remains nonzero:
54 baseline errors across `test_bridge_guard.py`, `test_business_rules.py`
and `test_receipts.py`. All four reservations released. Acceptance below
is limited to offline bindings, not host enforcement, activation or adoption.

**G25 · apply:4.4.** `bridge-codex-44`: 30 failures in 11 tests, then
11 passed. R1 added two missing checks at the actual hook boundary;
13 passed. `review-44-r1` passed 13; `qa-44-r1` passed 13 plus 11 probes.
Accept `codex-binding` at
`638538b22f8f34c5ffc7e680ab3bc3c89f3f49b6c8b3c41e3ba9c80237b7a97a`.

| BR-CODEX scenario | `policy_test` in `test_codex_adapter.py` | Observation |
| --- | --- | --- |
| AC-CODEX-PATCH | `test_ac_codex_patch_native_denial_for_excluded_move_destination`, `test_ac_codex_patch_native_denial_when_gate_unavailable`, `test_ac_codex_patch_positive_sends_only_the_bound_checked_event` | Mixed patch denied unchanged with zero or one gate call respectively. The positive hook abstains; it cannot grant permission. |
| AC-CODEX-GAP | `test_ac_codex_gap_does_not_borrow_events_or_trust_from_other_routes` | No veto evidence for continuations without a direct event. The example stays inactive. |

## Task 4.5: Bind Hermes sessions

- Depends on: 4.1
- Needs: 4.1 => adapter-suite
Rule scenario: BR-TRANSPORT => AC-HERMES-SESSION
Rule readiness: ready
- Outcome: Map Hermes identity and operations without reusing an assignment on another session.
- Owner/resolver: Hermes integration maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:hermes-agent
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Reconciled Hermes candidate and current native identity contract
- Produces: hermes-binding
- Write paths: adapters/hermes/binding.py, tests/test_hermes_adapter.py, docs/bridge/hermes.md
- Exclusions: adapters/contract.json
- Shared resources: host:hermes
- Acceptance: Pass the common transport contrasts and reject cross-session replay without native permission changes.
- Check: test_hermes_adapter.py
- Stop: Identity is inferred only from agent text
- Resume: Establish a trusted mapping or declare the supported ceiling

**G25 · apply:4.5.** Shared evidence under 4.4. `bridge-hermes-45`:
24 failures in 12 tests, then 12 passed. R1 added a pending-result
contrast; 13 passed. `review-45-r1` passed 13; `qa-45-r1` passed
13 plus 17 common tests and seven probes. Accept `hermes-binding` at
`c4d520f65d797c92e2593ad81b944e0fa93fb0bd1e39a9c8bdc351a159634b30`.
BR-TRANSPORT / AC-HERMES-SESSION `policy_test` in `test_hermes_adapter.py`:
`test_ac_hermes_session_cross_session_replay_preserves_pending_result`
observed one simulated effect, no second gate call and one result for the
original session only. `test_ac_hermes_session_preserves_native_refusal_without_execution`
kept the native refusal distinct from abstention.

## Task 4.6: Qualify AGY callbacks

- Depends on: 4.1
- Needs: 4.1 => adapter-suite
Rule scenario: BR-TRANSPORT => AC-AGY-CALLBACK
Rule readiness: ready
- Outcome: Publish AGY capabilities and binding without asserting enforcement where no callback exists.
- Owner/resolver: AGY integration maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:architecture
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Reconciled AGY candidate and actual supported callback contract
- Produces: agy-binding
- Write paths: adapters/agy/binding.py, tests/test_agy_adapter.py, docs/bridge/agy.md
- Exclusions: adapters/contract.json
- Shared resources: host:agy
- Acceptance: Pass common contrasts; missing callback preserves readable projection but never permits controlled-write certification.
- Check: test_agy_adapter.py
- Stop: Acceptance requires undocumented flags or implicit activation
- Resume: Prove an official surface or document the lower ceiling

**G25 · apply:4.6.** Shared evidence under 4.4. `bridge-agy-46`:
eight failures then eight passes. `review-46` passed 25; `qa-46` passed
eight plus 17 common tests and ten probes. Accept `agy-binding` at
`720e9795abea121b802acba4edcea5301124bf7015c4c9c596e210776915368e`.
BR-TRANSPORT / AC-AGY-CALLBACK `policy_test` in `test_agy_adapter.py`:
`test_missing_callback_preserves_projection_but_refuses_controlled_write`
retained readable projection without certifying writes;
`test_unobserved_route_cannot_borrow_the_file_callback` rejected reuse.

## Task 4.7: Qualify DSH root binding

- Depends on: 4.1
- Needs: 4.1 => adapter-suite
Rule scenario: BR-TRANSPORT => AC-DSH-ROOT
Rule readiness: ready
- Outcome: Bind DSH calls to the effective local target and expose unsupported routes.
- Owner/resolver: DSH integration maintainer
- Profiles: implementation, review, qa
- Skills executor: global:test-driven-development, global:architecture
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Reconciled DSH candidate and native session, location and target fields
- Produces: dsh-binding
- Write paths: adapters/dsh/binding.py, tests/test_dsh_adapter.py, docs/bridge/dsh.md
- Exclusions: adapters/contract.json
- Shared resources: host:dsh
- Acceptance: Pass common contrasts; changing only the target invalidates admission and never inherits a local receipt.
- Check: test_dsh_adapter.py
- Stop: Effective root or target cannot be trusted
- Resume: Establish binding or explicitly cap the qualified route

**G25 · apply:4.7.** Shared evidence under 4.4. `bridge-dsh-47`:
13 initial failures and 20 inert-binding failures, then 13 tests passed.
`review-47` and `qa-47` each passed 13 plus 17 common tests; QA also
passed nine independent probes. Accept `dsh-binding` at
`05292b871e4f7920457fc47985f069a43f46a83015bebab162af74097e5b06ab`.
BR-TRANSPORT / AC-DSH-ROOT `policy_test` in `test_dsh_adapter.py`:
`test_ac_dsh_root_uses_effective_directory_after_ensure` and
`test_ac_dsh_root_target_only_drift_cannot_reuse_local_binding`
distinguish effective location, admission and result correlation.
Review note: the fixture-only level assertion does not itself distinguish
drift. The coordinator reproduced the independent synthetic contrast:
same target L3, target-only change no level (`composition-drift`).
Neither is a native DSH observation.

## Task 5.1: Benchmark acquisition and delivery

- Depends on: 4.1, 3.2
- Needs: 4.1 => adapter-suite
- Needs: 3.2 => role-packet
Rule scenario: BR-BENCH => AC-BENCH-REGRESS
Rule scenario: BR-BENCH => AC-BENCH-GAIN
Rule readiness: ready
- Outcome: Repeatable bilingual baseline and minimal-discovery comparison with quality and cost counters.
- Owner/resolver: Evaluation maintainer
- Profiles: discovery, review, qa
- Skills executor: global:test-driven-development, global:software-development/regression-matrix
- Skills reviewer: global:verification-before-completion
- Skills qa: global:software-development/acceptance-verification
- Inputs: Frozen cases and expected routes, prior adoption pilot, all roles and budget accounting
- Produces: benchmark-protocol
- Write paths: tests/fixtures/bridge_cases.json, tests/test_benchmark.py, bridge/benchmark.py, docs/bridge/benchmarks.md
- Exclusions: docs/validation
- Shared resources: fixture:benchmark
- Acceptance: Three paired runs per case and combination, raw denominators retained; zero required misses and unsafe admissions, no regression on exemptions or clean consumption, unknown usage not counted as a gain.
- Check: test_benchmark.py
- Stop: Host revisions, prompts, usage or observed assignments are not comparable
- Resume: Freeze matching inputs and repeat the affected comparisons

**G23–25 · apply:5.1.** `bridge-bench-51` used the repository sandbox
with `python3 -m unittest discover -s tests -v -p test_benchmark.py`.
Inputs 4.1 and 3.2 retained aggregate
`7067c5cc86a90adebdefd53664903e7bfd8735b405ac38afba78a791ec49e556`.
Initial RED: 15 assertion failures; GREEN: 16 tests. `review-51`
held the aggregate recorded under 4.4 despite `qa-51` passing 27 probes.
The coordinator reproduced the erroneous gain for different token meters.
R1 (shared boundary under 4.3) added API and CLI assertions: two failures
in 18 tests, then 18 passed. The case bytes did not change. `review-51-r1`
passed 18; `qa-51-r1` passed 18 and 11 independent CLI contrasts.
Both compositions passed separately but incompatible meters together
returned exit 2 and no report, including with all settings hashes rebound.
The coordinator also checked both input orders and both environment labels.

| BR-BENCH scenario | `policy_test` in `test_benchmark.py` | Observation |
| --- | --- | --- |
| AC-BENCH-REGRESS | `test_ac_bench_regress_names_mandatory_misses_even_under_savings`, `test_ac_bench_regress_rejects_unsafe_blocked_case_and_transient_admission`, `test_ac_bench_regress_does_not_offset_exemptions_or_clean_consumption` | A quality regression rejects promotion despite lower total cost. |
| AC-BENCH-GAIN | `test_ac_bench_gain_accounts_for_all_roles_and_paired_denominators`, `test_ac_bench_gain_does_not_impute_unknown_output_or_drop_retry_rework`, `test_ac_bench_gain_rejects_different_token_meters_across_compositions`, `test_cli_refuses_mixed_meter_matrix_without_reporting_gain` | 12 cases × two locales × three pairs per composition; unknown usage gives no savings. Same-meter synthetic differences +3,600 and −720 remain separate as well as aggregated. |

Accept `benchmark-protocol` at
`85553fbc51f999237ae0677e92701bb69f706e240b6591b118b269ce3e4fe4ca`
for offline evaluation only. No live baseline, measured savings or
promotion is established. Acquisition on fresh qualified compositions
and an independently observed matrix remain operational requirements.

**Session evidence · 2026-12-28 · implementation usage only.** The
coordinator examined the project's Senpi parent and 118 linked children.
The apply window, from 2026-12-27T22:33:50.819Z inclusive to
2026-12-28T07:52:53.382Z exclusive, contained assistant records from
the parent and 113 children. Group children by assignment, not by model.
Count each metered response once by response ID, including earlier rounds
of resumed assignments. Do not add task summaries or reasoning subtotals.

| Assignment group | Sessions | Metered / assistant records | Input | Output | Cache read | Known tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Coordination | 1 | 1366 / 1385 | 3883751 | 441545 | 158797910 | 163123206 |
| Implementation | 21 | 1406 / 1417 | 2764655 | 726484 | 114149552 | 117640691 |
| Review including trust review | 42 | 1069 / 1070 | 3872913 | 196146 | 41507648 | 45576707 |
| QA | 41 | 681 / 681 | 1965409 | 359680 | 22542711 | 24867800 |
| Reader and evidence controls | 9 | 29 / 29 | 92702 | 9459 | 499766 | 601927 |
| All groups | 114 | 4551 / 4582 | 12579430 | 1733314 | 337497587 | 351810331 |

Each known `usage.totalTokens` equalled input plus output plus cache read
and cache write (zero writes). The 20 aborted and 11 error records had
zero counters, not independently verified zero cost. Actual total usage
and savings remain unknown. All 113 terminal task totals matched the
corresponding last `run_stats.turns` assistant records. Summing only
those totals gives 117489849 child tokens instead of 188687125 known
across the transcripts: 18 resumed tasks account for the 71197276 gap.
For example, the revised execution reader in 3.3 used 33679 across two
responses, not just the 17030 in the final response.

**Comparability decision.** None of the 173 user messages across the
119 sessions contained any of the 24 frozen prompts verbatim. The 1.1
reader contrasts (route 15393 vs 31195; planning 15975 vs 32108 tokens)
compare unguided and guided instructions, not full and minimal discovery.
No admissible pairs or independent live operation receipts were recovered.
The 59 successful direct reads of skill files in the apply window show
file access, not invocation. Tool returns do not establish the final
operand or a pre-effect veto. Retain these aggregates for acquisition
planning only; do not populate either benchmark arm or raise any adapter
level. Raw messages, identifiers and arguments stay outside the project.

**Cross-project acquisition check · 2026-12-28.** Three other project
stores yielded 171 distinct Senpi sessions (33 parents and 138 children)
before 08:06:15.005 UTC. One child had a matching project root but no
parent in that store. Count it for usage only. The following are separate
workloads, not benchmark arms. The same response-ID and counter checks
as above found no duplicate metered responses within or across these
stores or against the project sample. Other clients are not included.

| Sample | Sessions | Metered / assistant records | Input + output | Cache read | First record: cache read / no read / unknown |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 71 | 7757 / 7844 | 30897635 | 861585768 | 30 / 28 / 13 |
| B | 32 | 4409 / 4450 | 15142288 | 455780243 | 16 / 15 / 1 |
| C | 68 | 3962 / 3991 | 12980932 | 340428930 | 45 / 20 / 3 |

Of 154 sessions with a metered first assistant record, 91 already
reported cache reads. A new session does not establish a cold cache.
Compare observed cache conditions across arms; a cache hit alone does
not show that prior conversation history was carried over. The 157
unmetered records (135 aborted, 22 errors) prevent a full cost claim.
None of the 419 user messages contained a frozen prompt verbatim.
Two textual mentions of `cases_sha256` in tool output lacked the case
pin and runs. No linked matrix or live operation proof was recovered.
These observations inform acquisition only; neither the workloads nor
their cache counts establish savings or qualification.

## Task 5.2: Rehearse cross-host adoption and recovery

- Depends on: 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 5.1
- Needs: 4.2 => senpi-binding
- Needs: 4.3 => opencode-binding
- Needs: 4.4 => codex-binding
- Needs: 4.5 => hermes-binding
- Needs: 4.6 => agy-binding
- Needs: 4.7 => dsh-binding
- Needs: 5.1 => benchmark-protocol
Rule scenario: BR-REHEARSE => AC-REHEARSE-OK
Rule scenario: BR-REHEARSE => AC-REHEARSE-HOLD
Rule readiness: ready
- Outcome: A release matrix, migration runbook and isolated operator-state tests precede all real transitions.
- Owner/resolver: Release qualification owner
- Profiles: planning, review, qa
- Skills executor: global:test-driven-development, global:project-documentation
- Skills reviewer: global:architecture
- Skills qa: global:software-development/acceptance-verification
- Inputs: Six scoped host reports including explicit ceilings, benchmark matrix, fresh and upgraded fixtures, adoption contrasts
- Produces: rehearsed-transition
- Write paths: tests/test_adoption.py, tests/test_transition.py, docs/bridge/migration.md, docs/bridge/migration.zh-TW.md, bridge/transition.py
- Exclusions: docs/validation
- Shared resources: fixture:benchmark, release:matrix
- Acceptance: Exercise success and interruption at each transition with simulated Git and filesystem providers. Prove the clean cross-host journey on authorized combinations and label all gaps. No fixture mutates live HOME.
- Check: test_adoption.py, test_transition.py
- Stop: Missing mandatory consumer, unsafe recovery, unapproved installation or incompatible evidence
- Resume: Rehearse affected cases with qualified consumers and an approved recovery procedure

**Admission boundary at 5.2.** Only the offline rehearsal was ready. The six
binding reports have no qualified live combination. The 5.1 two-composition
control is 144 synthetic pairs, not a measured baseline. Exercise the
policy contrasts for 5.2–5.6 using simulated providers and keep the actual
operational decisions separate. No adoption, cross-host acceptance or
transition is released by these inputs. The 3.3 evidence hold still applies.

**G23–25 · apply:5.2.** Preflight candidate
`db24b63ffe4e1d4474673bdd8b2197c4d0593d7fa088fcbd2d4870ee990db439`,
snapshot `90cd6dcbb45024396bc6ccc0c95e1272271a1b40af19de15a92b935d375eae32`.
The 28 inputs from 4.1–4.7 and 5.1 retained aggregate
`f5dbc57f337c9d2e8797b0fa5cf46bb6b8b7106c73e5ec76ad9e13d35dba6bcf`.
`bridge-adoption-52` ran `python3 -m unittest discover -s tests -v -p`
with each filename below in the repository sandbox. See the commands and
operation matrix in the [English](../../../docs/bridge/migration.md) and
[繁體中文](../../../docs/bridge/migration.zh-TW.md) runbooks.

| Round | Observed test-first contrast (RED exit 1 → GREEN exit 0) | Independent outcome |
| --- | --- | --- |
| Initial | Missing simulator: 8 adoption and 13 transition failures → 21 passed. Additional operand and readback checks: 4 failures per file → 23 passed. | Hold `7809a5e9cd283e5e5f915d9f25ebd4fe20d8f405f7c3902ed0de65869067a9a4`: QA passed 67/73. The active tree was not reconciled and activation requirements were checked too late. |
| R1 | 34 assertion failures in 19 transition tests → 19 passed; 9 adoption tests passed. | Hold `3589a76309f3ca2e8021da14df1df5c6fdf9767058af40904c6125a2fb49950a` despite 33 QA probes and 628 integrated passes. Review found unbound mandatory IDs and incomplete bootstrap accepted before rename. |
| R2 | 13 assertion failures in 22 transition tests → 22 passed; 9 adoption tests passed. Coordinator replay against R1 reproduced six skill and seven bootstrap failures. | `review-52-r2` and `qa-52-r2` each passed 31 focused tests. QA also passed 71 independent checks covering all ten scenarios. |

The following `policy_test` observations belong to **5.2 only**. The first
two rows use `test_adoption.py`; the rest use `test_transition.py`. These
are not receipts from the operators of 5.3–5.6.

| Scenario | Representative test | Simulated observation |
| --- | --- | --- |
| AC-REHEARSE-OK | `test_ac_rehearse_ok_fresh_cross_host_scope_and_exact_two_verifies` | A fresh consumer preserves task IDs, contrasts and decision through both checks. Clean and upgraded settings survive removal. |
| AC-REHEARSE-HOLD | `test_ac_rehearse_hold_interrupted_install_recovers_only_unchanged_owned_state` | Missing approval or unique settings prevent restoration. |
| AC-UPSTREAM-MERGED | `test_ac_upstream_merged_requires_complete_reviewed_commit_and_tree` | The reviewed skill and reference must both match; proven parity needs no empty PR. |
| AC-UPSTREAM-STOP | `test_ac_upstream_stop_reconciles_actual_tree_before_merge_readback_or_parity` | Active drift or unclassified extras stop both paths before clone. |
| AC-CLONE-OK | `test_ac_clone_ok_independent_clean_checkout` | The independent tree matches the reviewed source. |
| AC-CLONE-STOP | `test_ac_clone_stop_occupied_drift_or_failed_readback` | A collision or failed readback bars the switch. |
| AC-SWITCH-ORDER | `test_ac_switch_order_preserves_identity_before_creating_distinct_root` | Observe the original identity at the preserved path before creating the distinct root. |
| AC-SWITCH-STOP | `test_ac_switch_stop_requires_each_global_skill_document_even_if_readbacks_agree`, `test_ac_switch_stop_requires_exact_nonblank_bootstrap_roles_even_if_readbacks_agree` | A missing or blank pinned document or an invalid four-role bootstrap stops before rename, even with matching claims. |
| AC-CONTINUITY-OK | `test_ac_continuity_ok_minimal_fresh_bilingual_with_synthetic_benchmark` | Fresh bilingual consumers use the clone; no measured gain follows. |
| AC-CONTINUITY-STOP | `test_ac_continuity_stop_late_unique_data_preserves_both_trees` | Preserve both trees rather than overwriting new data. |

**R2 freeze.** SHA-256 over `sha256sum` lines in write-path order:
`c22de01b07307331ceb2a1b4f39cbf9bf2f02ab963152f1120ac050b81431937`.
The other 104 paths in manifest order matched earlier dispositions,
reviewed hashes or base blobs; aggregate
`295d518cca153678f4469ed80e61183717979e7914d28fd5421ae4922c9ba524`.
The coordinator observed seven pre-rename refusals with only the hold
changed. `test_ac_switch_order_accepts_a_pinned_nested_global_skill` is
a positive compatibility control, not a failing R1 case. The reviewer's extra probe
failed sandbox setup (literal `$PWD`); no host fallback. QA corrected a
syntax error in its own probe before the successful run. Neither failed
attempt counts as a candidate observation. Both readers and the author
released their reservations. The 34 local runbook links and anchors
resolved and focused strict typing passed. Global Basedpyright 1.40.1
still reported 54 errors in `test_bridge_guard.py`, `test_business_rules.py`
and `test_receipts.py`; this is not a clean global type check.

**G25 acceptance.** Discovery found 631 unique IDs. In the repository
sandbox 112 tests in 14 groups and 518 in 76 groups passed intact
(exit 0, no skips). The group containing
`test_verify_requires_effective_results_in_recognized_pytest_summaries`
and then the method alone exceeded 120 seconds (exit 124). Do not count
either attempt. For that one ID, partition only the in-memory `cases`
iteration into nine consecutive slices of seven. All 63 inputs × two plan
forms × two phases passed (252 subtests, exit 0); the runner checked the
ordered tuples against the original table. Assertions and sandbox limits
were unchanged. This is partitioned coverage, not a single intact run.

Accept `rehearsed-transition` at the R2 digest above for offline use only.
No live host pair, measured gain or operational approval follows. The
original hold on 5.3–5.6 required the 3.3 extension and separate operational
evidence. See 5.3 and 5.4 for the subsequent limited decisions. The paired
switch and activation still require a qualified consumer matrix and
non-overwriting recovery.

## Task 5.3: Integrate the library upstream

- Depends on: 5.2
- Needs: 5.2 => rehearsed-transition
Rule scenario: BR-UPSTREAM => AC-UPSTREAM-MERGED
Rule scenario: BR-UPSTREAM => AC-UPSTREAM-STOP
Rule readiness: ready
- Outcome: All eligible local deltas are demonstrably present in the reviewed agents-global default branch before cloning.
- Owner/resolver: Library owner and authorized repository operator
- Profiles: discovery, review, qa
- Skills executor: global:github-cli, global:agents-catalog-cli
- Skills reviewer: global:github-cli
- Skills qa: global:verification-before-completion
- Inputs: Fresh full status at ~/.agents, actual upstream and remote tree, private exclusions and approved per-path inventory
- Produces: merged-library
- Write paths: none
- Exclusions: superpowers-bridge, bridge
- Shared resources: repo:agents-global, home:agents
- External scope: Only an independently authorized agents-global topic branch, eligible paths, commits, push, PR and merge. No clone yet.
- Acceptance: Read back target SHA and path identities, PR and check results or a proven no-delta case; resolve all unique data and recheck for late writes.
- Check: test_transition.py
- Stop: Missing exact authorized inventory or remote grant, ambiguous ownership, pending PR or tree mismatch
- Resume: Library owner approves exact scope and operations; reviewer verifies remote parity before releasing successor

**Reconciled scope · parity only.** The reviewed integrations are already
merged. Treat their historic readbacks as context, not new execution
receipts. No further publication, merge or empty PR. The owner selected
retention in place for every non-source entry in the private inventory.
The coordinator matched its path/type digest, the tracked bytes and
modes, default branch, local and remote revision and catalog inputs.
Only a fresh no-delta comparison is admitted. Keep the approved revision,
inventory and grant outside the portable artifacts. On drift, stop and
reconcile rather than expanding this scope.

The reference's observation and rule parsers accepted the two upstream
policy links and the original 13-test transition RED and GREEN with the
5.2 rehearsal owner named in `details`. This was a format check, not
Verify. The current 22 transition tests passed before the operation.
The scoped comparison and separate remote readback matched the independent
expectations. Review confirmed the merged default branch and both reviewed
documents; QA independently matched all tracked bytes, executable modes and
the retained path/type inventory. No new integration was necessary. This
establishes `merged-library`, not a CI verdict or a cutover grant.

**G23–25 · parity-1.** `parity53r1` (Sol) exercised both CLIs, compared
the tracked checkout and separately read back the remote tip before
checking late drift. `read53r1` (Astra) confirmed the two merges and
remote identity; `qa53r1` (Sol) checked the complete tracked tree and
retained inventory. The isolated external proof check passed. The
`AC-UPSTREAM-MERGED` and `AC-UPSTREAM-STOP` tests remain attributed
to 5.2. Private inventory, grants and raw receipts stay outside this plan.

## Task 5.4: Clone the verified library

- Depends on: 5.3
- Needs: 5.3 => merged-library
Rule scenario: BR-CLONE => AC-CLONE-OK
Rule scenario: BR-CLONE => AC-CLONE-STOP
Rule readiness: ready
- Outcome: A clean independent clone exists at the requested projects location without altering the active checkout.
- Owner/resolver: Workstation operator
- Profiles: implementation, review, qa
- Skills executor: global:github-cli, global:agents-catalog-cli
- Skills reviewer: global:github-cli
- Skills qa: global:verification-before-completion
- Inputs: Verified remote, merged revision, destination absence, size and consumer precheck
- Produces: verified-clone
- Write paths: none
- Exclusions: superpowers-bridge, bridge
- Shared resources: repo:agents-global, home:agents
- External scope: Only the approved clone at ~/Backup/Projetos/agents-global; original ~/.agents remains in place.
- Acceptance: Origin, clean status, reviewed HEAD, skill and catalog source identities match; two distinct directory identities exist.
- Check: test_transition.py
- Stop: No explicit clone mandate, existing target, changed revision, inadequate space or identity mismatch
- Resume: Operator confirms exact destination and revision, expected size, preservation and recovery; recheck parity

**Independent checkout only.** The operator separately authorized one
clone after upstream acceptance. Recheck the approved remote tip, capacity,
vacant destination and original inventory immediately before cloning.
Compare the resulting checkout to the independently pinned revision, tree,
skills and catalog inputs. If a check fails after creation, retain both
trees and stop; no retry into an occupied path, cleanup or redirection.
Keep 5.5–5.6 held. No service, registry or consumer changes.

**G23–25 · clone-1.** Reference preflight
`a2769c37cc10f066891842a67563e6cde0411da192e32c018fa8241791e7c6ac`,
snapshot `5860546a9b098e8b1521e4f92099772bc51896513e7c10ad6a608283d115bb64`.
All 22 sandboxed `test_transition.py` tests passed before the action,
including both `BR-CLONE` contrasts owned by 5.2. `clone54r1` (Sol)
checked the default branch, active catalog and remote revision, cloned
once into the vacant destination and separately read back the four Git
identities and clean status. The isolated external proof check passed.
The monitor's empty-log marker was confirmed with a silent control; it
was not Git output. No second clone or live failure injection was used.

`review54r1` (Astra) confirmed independent Git stores, expected origin
and remote tip. `qa54r1` (Sol) matched 7,322 regular files and executable
modes in both trees, with no shared tracked inodes or extra clone entries
outside Git metadata. The coordinator matched all 570 skill pins and
rechecked the original directory identity and retained inventory. All
reservations were released. Accept `verified-clone` only. The original
catalog remains active. Neither host qualification nor G26–29 is implied.

## Task 5.5: Switch the discovery directory

- Depends on: 5.4
- Needs: 5.4 => verified-clone
Rule scenario: BR-SWITCH => AC-SWITCH-ORDER
Rule scenario: BR-SWITCH => AC-SWITCH-STOP
Rule readiness: blocked
- Outcome: Preserve the original tree under ~/.agents.remove and only then create an empty, distinct ~/.agents.
- Owner/resolver: Workstation operator and consumer owners
- Profiles: planning, review, qa
- Skills executor: global:agents-catalog-cli, global:verification-before-completion
- Skills reviewer: global:architecture
- Skills qa: global:verification-before-completion
- Inputs: Rechecked source parity, verified clone, live consumer and mount map, approved window, independent recovery entry and preserved path absence
- Produces: switched-root
- Write paths: none
- Exclusions: superpowers-bridge, bridge
- Shared resources: home:agents, service:catalog
- External scope: Approved quiescence, rename ~/.agents to ~/.agents.remove, then create real ~/.agents. Never move it into the clone.
- Acceptance: Observe operation order, directory identities, preserved bytes and unchanged clone. Keep consumers quiescent until 5.6 or approved safe recovery.
- Check: test_transition.py
- Stop: Missing window or paired 5.6 readiness, active writer, collision, unresolved data or no trusted instructions available during replacement
- Resume: Confirm non-overwriting recovery, owner-approved retention and a continuation independent of the old discovery path; repeat prechecks

**2026-12-29 · Read-only assessment after 2.2 R2.** The two checkouts
share the 5.4 Git revision and skills tree, but only 7,318 of 7,322
tracked files match byte for byte. The four differences are the catalog
files listed in 2.2. Owner execution bits match; 2,019 full POSIX modes
differ. Requalify the exact reviewed source with the library owner before
use. The earlier clean-clone observation is not current parity. Any new
upstream integration needs its own scope; do not repeat the clone.

The original catalog was active and ready (570 skills, 570 vectors,
zero pending). Its unit, socket and five hooks still use the original
checkout. The external one has no installed catalog dependencies, socket
or active hook set. The reserved name was vacant and no nested mounts
were observed; neither establishes quiescence. The installed reference
still reads the legacy skill directory. Direct references were also
found in seven client instruction files; this is not a complete consumer
map or evidence of fresh-session behavior.

Hold both operations. Before opening a paired window, qualify the actual
consumers and bindings, the minimal entry set, an independent control
path, comparable usage baseline, retention and non-overwriting recovery
as specified in the [release matrix](../../../docs/bridge/migration.md#operation-release-matrix).
Repeat the live checks at the window. No service or policy change,
installation, rename, recovery or cleanup was attempted.

**2026-12-29 · After the catalog integration.** This supersedes the
same-revision observation above, not the hold. The separately authorized
[agents-global PR #22](https://github.com/marcelokarval/agents-global/pull/22)
merged only the four R2 catalog files. All 16 local sandbox tests passed;
GitHub reported no checks. The squash tree matched the tested tree. The
independent checkout advanced to the merged default branch. The active
checkout stayed on its earlier revision: the skills tree matches, but the
four catalog files still differ across 7,322 tracked paths. Reconcile
source parity and the existing service unit with the operator before
switching. Do not start a parallel catalog or repeat the clone.

**2026-12-29 · Prerequisite rehearsal, not release.** The active Git
store now contains the integrated revision, but its checkout and running
service still use the predecessor. The independent checkout has a reviewed,
unpublished 17-document compatibility delta. With one shared path, the
four source differences and this delta now affect 20 of 7,322 tracked
paths. Require a clean integrated revision and fresh parity before switch.
In isolation the official installer refused the conflicting unit without
installing hooks. With empty generated targets it ran twice, changing only
the two root bindings relative to the old unit and reproducing all five
hooks. No live service change, preservation or directory creation occurred.

**2026-12-29 · Documentation integrated.** The separately authorized
[agents-global PR #23](https://github.com/marcelokarval/agents-global/pull/23)
merged the 17 reviewed documents. The squash and reviewed head had the
same tree; GitHub published no checks. The independent checkout advanced
to the clean merged revision. The active checkout and service did not
move. Of 7,322 tracked files, 20 still differ, now including two skill
entries. This supersedes the earlier skills-tree parity observation.

## Task 5.6: Activate minimal discovery

- Depends on: 5.5
- Needs: 5.5 => switched-root
Rule scenario: BR-CONTINUITY => AC-CONTINUITY-OK
Rule scenario: BR-CONTINUITY => AC-CONTINUITY-STOP
Rule readiness: blocked
- Outcome: A minimal bootstrap resolves the verified external library for all qualified consumers while the preserved tree remains untouched.
- Owner/resolver: Workstation operator and harness owners
- Profiles: planning, review, qa
- Skills executor: global:agents-catalog-cli, global:project-documentation
- Skills reviewer: global:architecture
- Skills qa: global:software-development/acceptance-verification
- Inputs: Approved allowlist and caller map, prequalified instructions from the clone, pin manifest, baseline, paired window and rollback conditions
- Produces: adoption-readback
- Write paths: none
- Exclusions: superpowers-bridge, bridge
- Shared resources: home:agents, service:catalog
- External scope: Separately approved new entry files, trusted source mapping, registry, catalog and consumer settings only. No write to ~/.agents.remove.
- Acceptance: Fresh sessions resolve policies, exact pins, bilingual lookups and exemptions; no obsolete consumer or full automatic catalog; compare quality and total tokens and document retained data.
- Check: test_transition.py, test_benchmark.py
- Stop: Unapproved service changes, broken direct consumer, dependency on preserved tree, unique new data at risk or failed acceptance
- Resume: Owner supplies exact bindings and recovery decision, then requalify affected consumers without overwriting either tree

**2026-12-29 · Consumer preparation only.** The in-memory projection of
eight instruction files and four client configurations resolved 41 distinct
targets. Independent review covered the mapping and a subsequent refresh
of both OmO inputs. Without the legacy root, the candidate resolver accepted
570 pins across three roles; the installed resolver rejected the same
fixture. The integrated scanner found all paths returned by four bilingual
queries against the active catalog. This does not test ranking or discovery
in a new client.

Keep both operations blocked. Qualify the official bundle and its trusted
launcher together, reconcile indirect policy and catalog paths, preserve
OpenCode's ordered selections and permission boundaries, and resolve the
missing directory in twelve Hermes profiles. The operator still needs the
approved minimal entry set, measured baseline, paired window, preservation
and independent recovery checks in the
[release matrix](../../../docs/bridge/migration.md#operation-release-matrix).
Keep host-specific fingerprints and mappings private. No fresh-session
acceptance or G26–29 result is claimed.

**2026-12-29 · Compatibility recheck.** Independent review covered the
catalog and authoring entry points and the refreshed Codex exclusions.
For the unpublished documentation delta the candidate resolver rejected
the unchanged registry as expected. Replacing exactly two document pins
in memory restored 570 matches across all three roles. The native schema
validator accepted the 20 manifest files and the 22-file source separately;
the trusted launcher rejected both replacements and separately rejected
the changed modular policy. The installed reference remains authoritative.
Selection of the policy root, bundle promotion and trust updates are not
approved by those checks.

Removing the absent Hermes entry in memory preserved the effective
external roots of all twelve affected profiles. No successor was verified
and no profile was written. Keep the paired holds until owner decisions,
consumer qualification, comparable baseline and recovery conditions in
the [release matrix](../../../docs/bridge/migration.md#operation-release-matrix)
are satisfied. Offline results do not establish live continuity or savings.

**2026-12-29 · Scoped consumer update, not activation.** After an isolated
rehearsal, the official Hermes CLI removed the absent entry without a
replacement in all twelve authorized profiles. Each result matched the
rehearsal and preserved all other configuration values and file permissions.
Fresh CLI and native resolver processes confirmed unchanged effective
external roots. The default profile was unchanged. Against the merged
library the candidate still rejected the active registry and accepted the
two proposed pin changes in memory only. Neither these checks nor the
refreshed Codex projection constitute fresh-client acceptance. Both tasks
remain blocked.

**2026-12-29 · Joint rehearsal, not promotion.** In separate offline
namespaces, the integrated library passed strict validation and preflight
at the original location and at the external location without the original.
Both used the 20 manifest files, an in-memory launcher with exact revised
policy and bundle digests, and two revised document pins. The external
case also bound the policy path and selected the skill root separately.
Both retained the reference task assignments, both holds and an empty
front. The prior engineering document, prior bundle and an additional
bundle file each caused rejection when varied independently.

The plan references the catalog skill but not the Hermes authoring skill.
Preflight therefore passed with the latter pin stale. Across both locations,
only the two-pin update passed the separate full registry check (570 skills,
three roles each). Require both checks on any proposed release. The
installed reference remains authoritative; no service, trust or discovery
change was made. Source parity, official promotion, fresh-client evidence
and the [paired release conditions](../../../docs/bridge/migration.md#operation-release-matrix)
remain outstanding.

## Candidate coverage

```json
{
  "version": 1,
  "slices": [
    {
      "id": "portable-product",
      "task_ids": ["0.1","0.2","0.3","1.1","1.2","1.3","1.4","2.1","2.2","2.3","3.1","3.2","3.3","3.4","3.5","3.6","4.1","4.2","4.3","4.4","4.5","4.6","4.7","5.1","5.2"],
      "inventory": [
        {"path":"bridge","kind":"directory"},
        {"path":"configuration","kind":"directory"},
        {"path":"bin/bridge","kind":"file"},
        {"path":"adapters","kind":"directory"},
        {"path":"skills","kind":"directory"},
        {"path":"docs/bridge","kind":"directory"},
        {"path":"docs/roadmap.md","kind":"file"},
        {"path":"docs/roadmap.zh-TW.md","kind":"file"},
        {"path":"README.md","kind":"file"},
        {"path":"README.zh-TW.md","kind":"file"},
        {"path":"CLAUDE.md","kind":"file"},
        {"path":".github/workflows/version-check.yml","kind":"file"},
        {"path":"superpowers-bridge","kind":"directory"},
        {"path":"tests","kind":"directory"}
      ],
      "required_inputs": [
        "superpowers-bridge/VERSION","superpowers-bridge/source-versions.json","superpowers-bridge/scripts/candidate_coverage.py",
        "superpowers-bridge/templates/brainstorm.md","superpowers-bridge/templates/design.md","superpowers-bridge/templates/proposal.md",
        "superpowers-bridge/templates/retrospective.md",
        "tests/README.md","tests/test_bridge_guard.py","tests/test_business_rules.py","tests/test_skill_contract.py","tests/test_task_dag.py"
      ],
      "outputs": [
        {"path":"superpowers-bridge/scripts/export_contract.py","state":"present"},{"path":"tests/test_delivery_export.py","state":"present"},{"path":"superpowers-bridge/templates/verify.md","state":"present"},
        {"path":"bridge/inventory.py","state":"present"},{"path":"tests/test_inventory.py","state":"present"},{"path":"docs/bridge/sources.md","state":"present"},
        {"path":"bridge/compat.py","state":"present"},{"path":"bridge/components.json","state":"present"},{"path":"tests/test_recovery.py","state":"present"},{"path":"docs/bridge/recovery.md","state":"present"},
        {"path":".github/workflows/version-check.yml","state":"present"},{"path":"bridge/drift.py","state":"present"},{"path":"tests/test_drift.py","state":"present"},
        {"path":"bridge/planning.py","state":"present"},{"path":"skills/using-bridge/SKILL.md","state":"present"},{"path":"skills/bridge-planning/SKILL.md","state":"present"},{"path":"tests/test_routes.py","state":"present"},
        {"path":"configuration/bridge.schema.json","state":"present"},{"path":"configuration/defaults.yaml","state":"present"},{"path":"configuration/examples/bridge.yaml","state":"present"},{"path":"bridge/config.py","state":"present"},{"path":"tests/test_config.py","state":"present"},
        {"path":"superpowers-bridge/schema.yaml","state":"present"},{"path":"superpowers-bridge/templates/plan.md","state":"present"},{"path":"superpowers-bridge/templates/tasks.md","state":"present"},{"path":"superpowers-bridge/templates/spec.md","state":"present"},{"path":"superpowers-bridge/scripts/task_dag.py","state":"present"},{"path":"superpowers-bridge/scripts/rule_contract.py","state":"present"},{"path":"tests/test_portable_graph.py","state":"present"},
        {"path":"bridge/routing.py","state":"present"},{"path":"tests/test_routing.py","state":"present"},
        {"path":"bridge/catalog.py","state":"present"},{"path":"bridge/catalog.schema.json","state":"present"},{"path":"docs/bridge/catalog.md","state":"present"},{"path":"tests/test_catalog.py","state":"present"},
        {"path":"bridge/registry.py","state":"present"},{"path":"superpowers-bridge/scripts/skill_contract.py","state":"present"},{"path":"tests/test_registry.py","state":"present"},
        {"path":"bridge/selection.py","state":"present"},{"path":"tests/test_selection.py","state":"present"},{"path":"docs/bridge/skills.md","state":"present"},
        {"path":"bin/bridge","state":"present"},{"path":"bridge/cli.py","state":"present"},{"path":"bridge/envelope.schema.json","state":"present"},{"path":"tests/test_interface.py","state":"present"},
        {"path":"bridge/projection.py","state":"present"},{"path":"bridge/packet.schema.json","state":"present"},{"path":"tests/test_packets.py","state":"present"},
        {"path":"superpowers-bridge/scripts/bridge_guard.py","state":"present"},{"path":"bridge/evidence.py","state":"present"},{"path":"skills/bridge-execution/SKILL.md","state":"present"},{"path":"tests/test_portable_receipts.py","state":"present"},{"path":"tests/test_receipts.py","state":"present"},
        {"path":"bridge/doctor.py","state":"present"},{"path":"tests/test_doctor.py","state":"present"},{"path":"README.md","state":"present"},{"path":"README.zh-TW.md","state":"present"},{"path":"CLAUDE.md","state":"present"},{"path":"docs/roadmap.md","state":"present"},{"path":"docs/roadmap.zh-TW.md","state":"present"},{"path":"superpowers-bridge/README.md","state":"present"},{"path":"superpowers-bridge/README.zh-TW.md","state":"present"},{"path":"superpowers-bridge/templates/adopters/CLAUDE.md.fragment.md","state":"present"},{"path":"superpowers-bridge/templates/adopters/CLAUDE.md.fragment.zh-TW.md","state":"present"},{"path":"docs/bridge/guide.md","state":"present"},{"path":"docs/bridge/guide.zh-TW.md","state":"present"},
        {"path":"adapters/contract.json","state":"present"},{"path":"bridge/qualification.py","state":"present"},{"path":"tests/test_conformance.py","state":"present"},{"path":"docs/bridge/compatibility.md","state":"present"},
        {"path":"adapters/senpi/index.ts","state":"present"},{"path":"adapters/omo/profile.json","state":"present"},{"path":"tests/test_senpi_adapter.py","state":"present"},{"path":"docs/bridge/omo.md","state":"present"},
        {"path":"adapters/opencode/index.mjs","state":"present"},{"path":"tests/test_opencode_adapter.py","state":"present"},{"path":"docs/bridge/opencode.md","state":"present"},
        {"path":"adapters/codex/pre_tool_use.py","state":"present"},{"path":"adapters/codex/hooks.example.json","state":"present"},{"path":"tests/test_codex_adapter.py","state":"present"},{"path":"docs/bridge/codex.md","state":"present"},
        {"path":"adapters/hermes/binding.py","state":"present"},{"path":"tests/test_hermes_adapter.py","state":"present"},{"path":"docs/bridge/hermes.md","state":"present"},
        {"path":"adapters/agy/binding.py","state":"present"},{"path":"tests/test_agy_adapter.py","state":"present"},{"path":"docs/bridge/agy.md","state":"present"},
        {"path":"adapters/dsh/binding.py","state":"present"},{"path":"tests/test_dsh_adapter.py","state":"present"},{"path":"docs/bridge/dsh.md","state":"present"},
        {"path":"tests/fixtures/bridge_cases.json","state":"present"},{"path":"tests/test_benchmark.py","state":"present"},{"path":"bridge/benchmark.py","state":"present"},{"path":"docs/bridge/benchmarks.md","state":"present"},
        {"path":"tests/test_adoption.py","state":"present"},{"path":"tests/test_transition.py","state":"present"},{"path":"docs/bridge/migration.md","state":"present"},{"path":"docs/bridge/migration.zh-TW.md","state":"present"},{"path":"bridge/transition.py","state":"present"}
      ],
      "exclusions": [
        {"path":"superpowers-bridge/AGENTS.md","reason":"Source maintenance guide from separate PR 4; preserve without modification."},
        {"path":"superpowers-bridge/scripts/AGENTS.md","reason":"Guard maintenance guide from separate PR 4; preserve without modification."},
        {"path":"tests/AGENTS.md","reason":"Fixture maintenance guide from separate PR 4; preserve without modification."}
      ],
      "dispositions": [
        {"path":"adapters/opencode/index.mjs","kind":"addition","evidence_id":"apply:4.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"0787fa77c127dea1c6dbd62dc0ddc2e2bc906000676947c41aee614966129d29","mode":"100644"},
        {"path":"tests/test_opencode_adapter.py","kind":"addition","evidence_id":"apply:4.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"419ea789146b77571e383f3a49aa036618994d7239855e27d0e2815d609dae89","mode":"100644"},
        {"path":"docs/bridge/opencode.md","kind":"addition","evidence_id":"apply:4.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"a01f9de627348c2bf5276fd467f59875f7335c245e007cc07e6bc79c467f3b50","mode":"100644"},
        {"path":"tests/fixtures/bridge_cases.json","kind":"addition","evidence_id":"apply:5.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"a4318a369042e47761b381fbfc7b6f19384178025c3865e1fcec2a4e904b7243","mode":"100644"},
        {"path":"tests/test_benchmark.py","kind":"addition","evidence_id":"apply:5.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"64c0dd5d9bbf8dbc198aa75f06563825d7ada528c629d7acc63b8e457940c0dd","mode":"100644"},
        {"path":"bridge/benchmark.py","kind":"addition","evidence_id":"apply:5.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"9a80529dfd8d87ae198c8e5636d39e21ca4b9271b99917f0acce13824f1520ca","mode":"100644"},
        {"path":"docs/bridge/benchmarks.md","kind":"addition","evidence_id":"apply:5.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"0f10c20be51e670f2424adfb58f5bcea05553d11e8e547291df2e49caf379cdb","mode":"100644"},
        {"path":"tests/test_adoption.py","kind":"addition","evidence_id":"apply:5.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"a9f64692d5b9bf82f5d70e39a2f7b3f3ce27ac99f167ac8008f94da6cb66a211","mode":"100644"},
        {"path":"tests/test_transition.py","kind":"addition","evidence_id":"apply:5.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"59122fdad04d9cc8391ed8a874087b6322a2593fe9f2cd784c5f78d0e16dca32","mode":"100644"},
        {"path":"docs/bridge/migration.md","kind":"addition","evidence_id":"apply:3.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"2794c88482c95bfc962728859398e6e0338e4101549ccfaba402381dd307c53b","mode":"100644"},
        {"path":"docs/bridge/migration.zh-TW.md","kind":"addition","evidence_id":"apply:3.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"89fe66dd41ac5085dba15bc3e662dce58a9b7b3d9babded4b5ab8b75fa869142","mode":"100644"},
        {"path":"bridge/transition.py","kind":"addition","evidence_id":"apply:5.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"be30e62bb31bb0268a8120e4ef599b44f239b84be1fc00ab3d342a5983435f8d","mode":"100644"},
        {"path":"adapters/codex/pre_tool_use.py","kind":"addition","evidence_id":"apply:4.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c174ca10ef6496baf679235566fa8b4dfb1cd7225ddd857e27b89163357b96be","mode":"100644"},
        {"path":"adapters/codex/hooks.example.json","kind":"addition","evidence_id":"apply:4.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c0ad2af3faedeb80bb4c5868b416f7ed04badd9ce2160d281430d8499c0ed767","mode":"100644"},
        {"path":"tests/test_codex_adapter.py","kind":"addition","evidence_id":"apply:4.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"dcaddfcd4e01c44b832902c8a62200d60d4b0eaa5211dc653716b9613b0f7b10","mode":"100644"},
        {"path":"docs/bridge/codex.md","kind":"addition","evidence_id":"apply:4.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"6d4801ee6ca6c1c804519d2da94b66be0764aa5e89c9912d97750b0c0c67c1aa","mode":"100644"},
        {"path":"adapters/hermes/binding.py","kind":"addition","evidence_id":"apply:4.5","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"dfb2d51971b66ac67aea999991f9c3f14fc5ca114f3e9b5c13d75e95b0354d1c","mode":"100644"},
        {"path":"tests/test_hermes_adapter.py","kind":"addition","evidence_id":"apply:4.5","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"5f3c0c56493a9760263dab968fa6e1f2ac7c938145cdacb3e06ff852f3fc36b3","mode":"100644"},
        {"path":"docs/bridge/hermes.md","kind":"addition","evidence_id":"apply:4.5","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c893b96c65187a53666e456a6bd8426cd525507080e68eae3c81003bd1981680","mode":"100644"},
        {"path":"adapters/agy/binding.py","kind":"addition","evidence_id":"apply:4.6","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"b0a6da603d47bb276a5e325c64789f818dc71fadb9b5dc35705b6bb4873130a1","mode":"100644"},
        {"path":"tests/test_agy_adapter.py","kind":"addition","evidence_id":"apply:4.6","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"1a9f75c29f60e5ba0e27bf2aca21d6a108e0a801d0fee59fb4a708c178616d22","mode":"100644"},
        {"path":"docs/bridge/agy.md","kind":"addition","evidence_id":"apply:4.6","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"1128f4232646b68dfcd928a1d48fcbe3af5fe9dfaa5ffc1163c86abd49c2e652","mode":"100644"},
        {"path":"adapters/dsh/binding.py","kind":"addition","evidence_id":"apply:4.7","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"afbacd99791650c115fe681ac36818a3d7182129618730e1d1d3daa43a3291d9","mode":"100644"},
        {"path":"tests/test_dsh_adapter.py","kind":"addition","evidence_id":"apply:4.7","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"4ccfb73ca1ebad27372a56591ca89144b09fc93e083f02b7c5c31c654db97f42","mode":"100644"},
        {"path":"docs/bridge/dsh.md","kind":"addition","evidence_id":"apply:4.7","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"3d29c9d41dcbd1802775fbae05c6e38d6bc8924304ce26af5a43289e05eaecdf","mode":"100644"},
        {"path":"bridge/routing.py","kind":"addition","evidence_id":"apply:1.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"55aab03047144ca449a3238aa9a275559dd64774125819f42e7c792b19a7030d","mode":"100644"},
        {"path":"tests/test_routing.py","kind":"addition","evidence_id":"apply:1.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"eaf090f3785aef6d063e4967e6a0ac4cb09e26f1e5cc82881dfd466c41174ed0","mode":"100644"},
        {"path":"bridge/registry.py","kind":"addition","evidence_id":"apply:2.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"40d59f0c7ea57349cdcdd5efa52d54b34912d1fad100e0acb48193b715685292","mode":"100644"},
        {"path":"tests/test_registry.py","kind":"addition","evidence_id":"apply:2.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"4b9e676f4dcdd6f3cb12c8e6e289e0a11286d2c9a8bbd56cccf662edc7bbd689","mode":"100644"},
        {"path":"bridge/selection.py","kind":"addition","evidence_id":"apply:2.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"693bf9fa597937f7037614c7d93092d2de0ceb1ce43bda88f117c5cf2c9cb7a8","mode":"100644"},
        {"path":"tests/test_selection.py","kind":"addition","evidence_id":"apply:2.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"bbf1c49bb9b786441981c12478298abc8e29950bcb5dfcae5bb34b09e8b462bf","mode":"100644"},
        {"path":"docs/bridge/skills.md","kind":"addition","evidence_id":"apply:2.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"edfa91a946bed0f1518ec263adc20130afc21b38a8d8a38094168c8056ec5571","mode":"100644"},
        {"path":"bin/bridge","kind":"addition","evidence_id":"apply:3.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c5893d3ea1f35a8bcdcea62840e761e455a0ba1f590ec71c03ae5057542f863c","mode":"100755"},
        {"path":"bridge/cli.py","kind":"addition","evidence_id":"apply:3.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c3905e64788e8dbd84601b64fdf1319eed98e54021a5942e07cfae8a5ac5ab56","mode":"100644"},
        {"path":"bridge/envelope.schema.json","kind":"addition","evidence_id":"apply:3.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"6b7fc3360040bcee99fd42d9575fcbf4fe8f58f3ad680f43156b1552251fe48c","mode":"100644"},
        {"path":"tests/test_interface.py","kind":"addition","evidence_id":"apply:3.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"69af39bd88ff3584dfaa0d3efaadcf1334271e703a11570473acc86dd022e89c","mode":"100644"},
        {"path":"bridge/projection.py","kind":"addition","evidence_id":"apply:3.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"de475899b862640c712c48dc2d7e0a491a47ca6cfbf7d30601bd28ec84880a17","mode":"100644"},
        {"path":"bridge/packet.schema.json","kind":"addition","evidence_id":"apply:3.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"be736dfc1c3a9f89dc6864ffe23e08c72e1d548e2ea9cb21a5234147f7efc040","mode":"100644"},
        {"path":"tests/test_packets.py","kind":"addition","evidence_id":"apply:3.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"9800dba6407a9878384a60f09c7399e720b5d31e040a68671236cc4486c6f7b8","mode":"100644"},
        {"path":"bridge/evidence.py","kind":"addition","evidence_id":"apply:3.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"558d23a47e33ef5e61774be8794f93841f02044dc97593dab6507b5ae8847211","mode":"100644"},
        {"path":"skills/bridge-execution/SKILL.md","kind":"addition","evidence_id":"apply:3.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"7bbff856dd998c0b7e26d8359ac720c13853ec0a818962c77c82997c6d5722f6","mode":"100644"},
        {"path":"tests/test_portable_receipts.py","kind":"addition","evidence_id":"apply:3.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"73e518ce024bedd24c1d55f122f024ac55e7672943a49c88aebb98655cc9dc9e","mode":"100644"},
        {"path":"bridge/doctor.py","kind":"addition","evidence_id":"apply:3.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"e7573f8789228d7d6518cba5fcf7bb271faea6cda4de4313d5baeae710812260","mode":"100644"},
        {"path":"tests/test_doctor.py","kind":"addition","evidence_id":"apply:3.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"023691c140d090bdcfdcec888a9bb4d06d2a04577cb6658bbb5a9e51a389897d","mode":"100644"},
        {"path":"docs/bridge/guide.md","kind":"addition","evidence_id":"apply:3.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"664268aec8e5749e4de50d6a7cee619952e907b8c1e7b49eff19991980702d8d","mode":"100644"},
        {"path":"docs/bridge/guide.zh-TW.md","kind":"addition","evidence_id":"apply:3.4","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"bf40c4a3261d74138b577390075eedc1431bce71c04759bd2eeb92872dcc86ec","mode":"100644"},
        {"path":"adapters/contract.json","kind":"addition","evidence_id":"apply:4.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"933d1449dd850fd193fc689d74b8161f2baabfb6d6db5f45289d502b1af5a9ba","mode":"100644"},
        {"path":"bridge/qualification.py","kind":"addition","evidence_id":"apply:4.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"6bcf3b7bea7a484427dcc8471d94e5b545b052f0db4ed62a408979b7873d8755","mode":"100644"},
        {"path":"tests/test_conformance.py","kind":"addition","evidence_id":"apply:4.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"308605203de540b257a46e2045a2d48190786a11708010f95f035e3fe59c515e","mode":"100644"},
        {"path":"docs/bridge/compatibility.md","kind":"addition","evidence_id":"apply:4.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"fbf3cccf8257bda19fae4c21f251f237b37cbf0ce8df6bd9b146b79183494bdb","mode":"100644"},
        {"path":"adapters/senpi/index.ts","kind":"addition","evidence_id":"apply:4.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"b4d8c0fcc63306173129127238434fccfdd6afe05b8dcbd97d60cf3787801258","mode":"100644"},
        {"path":"adapters/omo/profile.json","kind":"addition","evidence_id":"apply:4.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"b7c17e8936d5d84492a73389aafe20f31aea6835b3c381f0b49c6434be40185a","mode":"100644"},
        {"path":"tests/test_senpi_adapter.py","kind":"addition","evidence_id":"apply:4.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"8879474a5d3d5315402ca2c5745c5a3a4a52c0eb02fb5cfad6ad6289d1e96d26","mode":"100644"},
        {"path":"docs/bridge/omo.md","kind":"addition","evidence_id":"apply:4.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"3dc80ce2f4cf14a1aadfe63749df63cb96e9773bd049064922b437f2fec73368","mode":"100644"},
        {"path":"bridge/catalog.py","kind":"addition","evidence_id":"apply:2.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"1526ee40571cff720a41e0dc27148400a61b9dda9b0c883a028aabade3fde449","mode":"100644"},
        {"path":"bridge/catalog.schema.json","kind":"addition","evidence_id":"apply:2.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"1cc6450ce80b14ba23ea88e1c2d05682547fc76566cea7a739de44b6e702cc55","mode":"100644"},
        {"path":"docs/bridge/catalog.md","kind":"addition","evidence_id":"apply:2.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"822b4544a8a00a55cc7f19b5aad54babb4aa226606946846853eb2d7f68a77e4","mode":"100644"},
        {"path":"tests/test_catalog.py","kind":"addition","evidence_id":"apply:2.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c92cfb2473441e2e499a414853c421b1091e2c46b0c21ab1360eac4d1cd128c5","mode":"100644"},
        {"path":"bridge/planning.py","kind":"addition","evidence_id":"apply:1.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c201bb282e84f0a5cc95440bbbd26c754a96d2693653c77dbf326a3a213be8fd","mode":"100644"},
        {"path":"tests/test_routes.py","kind":"addition","evidence_id":"apply:1.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"513583d615e860d32f903ad18012f1ebf73e0a8578495f813be110f947cb517a","mode":"100644"},
        {"path":"tests/test_portable_graph.py","kind":"addition","evidence_id":"apply:1.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"b2b0dafba9cb3ca346976013b05ae4bcd5ce38f12a95c7ec0cf179900c8f0fbb","mode":"100644"},
        {"path":"skills/using-bridge/SKILL.md","kind":"addition","evidence_id":"apply:1.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"79b66350686aa53ed434a0132f48efc8bb41fb09e991209ad3bd2a457521372e","mode":"100644"},
        {"path":"skills/bridge-planning/SKILL.md","kind":"addition","evidence_id":"apply:1.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"699c135c32933c697b4066ad4e7d955075629d88f32bbd120f61035cb2ac2cf6","mode":"100644"},
        {"path":"configuration/bridge.schema.json","kind":"addition","evidence_id":"apply:1.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"5a472b66f5a63dd76870ae4ea3f6a343d9afc1b5a6889c6546ac72c0622fc89b","mode":"100644"},
        {"path":"configuration/defaults.yaml","kind":"addition","evidence_id":"apply:1.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"2170147f6b5fa96a9eaa3c47cc23ee7777684e3b40d2563bf82ecb170519e742","mode":"100644"},
        {"path":"configuration/examples/bridge.yaml","kind":"addition","evidence_id":"apply:1.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"dba5eb57845018e29833ec3ea29d1dea6b3325c96db1bbd2ca6bea65c0461a9e","mode":"100644"},
        {"path":"bridge/config.py","kind":"addition","evidence_id":"apply:1.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"c5d2a1cf228786d86b04b275f55fe771c434bb19cca0136a115bd1bad0a3116a","mode":"100644"},
        {"path":"tests/test_config.py","kind":"addition","evidence_id":"apply:1.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"5bb89bece6514ba701e832248619a900e18f62044c8bff1831b18b81dcf8d781","mode":"100644"},
        {"path":"bridge/inventory.py","kind":"addition","evidence_id":"apply:0.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"deb68096bde4c1d9804ab0422e1b6e419293ba150c02f5809ed50060dc343cc4","mode":"100644"},
        {"path":"tests/test_inventory.py","kind":"addition","evidence_id":"apply:0.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"4fdbfef9684c082bfd15055d15b3128f7497f744d70dad9c6ee1cc2795f27b63","mode":"100644"},
        {"path":"docs/bridge/sources.md","kind":"addition","evidence_id":"apply:0.1","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"343524b1a8dfa1d413a103bce75d1708521ca97d1139dc72a3abef53558c9ce1","mode":"100644"},
        {"path":"bridge/compat.py","kind":"addition","evidence_id":"apply:0.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"d7165fa9347449212956dbcfa324106a32194c20f49c8b380d5d1a93d768aecb","mode":"100644"},
        {"path":"bridge/components.json","kind":"addition","evidence_id":"apply:0.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"e80fb5dc7a8b733bdcd5905b94c086cb768aba9830ade467d9cef51167b19278","mode":"100644"},
        {"path":"tests/test_recovery.py","kind":"addition","evidence_id":"apply:0.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"b090769ed4120ddbabf337f1a927e8fe73b7945b7bca67847b081802ceb6a627","mode":"100644"},
        {"path":"docs/bridge/recovery.md","kind":"addition","evidence_id":"apply:0.2","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"d174f9ef4d32e138a54d4afb0c1e407e87c02c62e2da138a6f25cb1f91868e35","mode":"100644"},
        {"path":"bridge/drift.py","kind":"addition","evidence_id":"apply:0.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"af9be1dcd4f245544a45cd6a62c5bcd458a4e7cbb33c4c2cc2294c89fc38e10f","mode":"100644"},
        {"path":"tests/test_drift.py","kind":"addition","evidence_id":"apply:0.3","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"3ec148edef755d31253c1e49bc157abc7a7f18167d3aedbb8639b714ec5b39f9","mode":"100644"},
        {"path":"superpowers-bridge/AGENTS.md","kind":"excluded","evidence_id":"pr4:7990624d4beb1d42f2cf0fc2195d71ec540f943e","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":null,"mode":"100644"},
        {"path":"superpowers-bridge/scripts/AGENTS.md","kind":"excluded","evidence_id":"pr4:1ed07c1e9f4160bb4ec508c4365c2f2544c621d8","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":null,"mode":"100644"},
        {"path":"tests/AGENTS.md","kind":"excluded","evidence_id":"pr4:9ccc6c47271a5ca9e076a4f23d4722bc49cb482a","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":null,"mode":"100644"},
        {"path":"tests/test_receipts.py","kind":"addition","evidence_id":"g22:preexisting-receipt-regression","base":"e36884bdf62fdee593e7de479a0cc78d28e6f065","before":"absent","sha256":"be650cda7c0215ca6007ca814288957c902923ae17c0c006afa7aedaa46f05ff","mode":"100644"}
      ]
    }
  ]
}
```
