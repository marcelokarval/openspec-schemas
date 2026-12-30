## ADDED Requirements

### Requirement: Export a validated delivery contract without selecting work
The Bridge SHALL export a deterministic, versioned whole-plan view from
the same marked planning validation, with skills and coverage required.
Keep logical IDs, raw revision, snapshot and technical fingerprint distinct.
Plan each independently testable implementation outcome for one reviewable
PR. Only the consumer classifies deliveries and reconciles external keys.

Rule: BR-DELIVERY
Decision: approved

#### Scenario: A single change survives replay
Scenario ID: AC-DELIVERY-REPLAY
- **WHEN** a six-task fork/join plan with `01.01`, four written outputs and two independent no-write tasks is exported twice
- **THEN** preserve all literal edges and required outputs, limits, skills, rule links, acceptance and stop/resume; reconcile six keys once, without dispatch, issue creation, authorization or eligibility claims.
- **AND** an editorial paragraph outside technical fields changes raw revision but preserves task fingerprints; a CSV criterion change invalidates CSV and its descendants without invalidating the independent JSON branch.

#### Scenario: Reject unsafe or stale consumption
Scenario ID: AC-DELIVERY-STALE
- **WHEN** a rule, skill, scope or input is invalid, a map duplicates, omits, adds or misclassifies a task, a producer is cancelled or its acceptance changes
- **THEN** reject invalid data at its owning boundary without partial results; retain identity across revisions, invalidate affected proof transitively and never substitute a closed issue or checkbox for acceptance.

### Requirement: Verify observational deliveries without synthetic edits
The portable verifier SHALL support investigation, independent review
and independent QA using explicit, independently expected no-write proof.
The guard and host verifier must agree on the task, mode, target,
procedure, acceptance, evidence and result. Preserve independent roles,
candidate binding, policy tests, replay protection and both Verify passes.

Rule: BR-OBSERVATION
Decision: approved

#### Scenario: An observed result with no repository changes
Scenario ID: AC-OBSERVATION-VALID
- **WHEN** a trusted host observes an assigned read-only procedure on a bound candidate, the expected result, evidence and unchanged scope, then independent review, QA and verification
- **THEN** accept the matching first and final checks with intervening retrospective, without inventing edits or RED/GREEN for that observation.

#### Scenario: A declaration cannot downgrade the proof
Scenario ID: AC-OBSERVATION-REFUSE
- **WHEN** the observer is absent, observations are stale or self-reported, writes or external effects occur, proof types mix, actors overlap, policy tests are missing or either verification drifts
- **THEN** withhold PASS, including for the standalone CLI without a trusted host, without leaking private evidence or relaxing other proof requirements.

### Requirement: Expose one deterministic interface
The common CLI and native tools SHALL share a versioned request/result contract for `doctor`, `classify`, `inspect`, `plan`, `validate`, `resolve`, `project`, `preflight`, `candidate`, `verify` and `audit`. Include operation, change, scope, decision, reasons, provenance, snapshot and authorization state. Require literal task and role for a role projection. Planning operations do not grant or dispatch work.

Rule: BR-INTERFACE
Decision: approved

#### Scenario: Equivalent callers
Scenario ID: AC-INTERFACE-SAME
- **WHEN** a CLI caller and a native-tool fixture request the same normalized change, task and role on the same snapshot
- **THEN** return identical semantic JSON, exit 0 on success, `execution_authorized: false` for planning, and no writes; keep human rendering separate from machine output.

#### Scenario: Missing input or unsupported operation
Scenario ID: AC-INTERFACE-ERROR
- **WHEN** a required artifact, literal role, trusted capability or operation is missing or unknown
- **THEN** return a nonzero exit with a stable reason and actionable missing field, no usable packet and no invocation of a project-provided command.

### Requirement: Project a fresh role-specific context without a second plan
The projector SHALL derive a bounded packet from the canonical snapshot with ID, role, outcome, requirement and decision links, scenarios, accepted upstream outputs, exclusions, writes, resources, resolved profiles, skills, tools, proof commands, stop/resume and deeper references. Honor rule holds, resource conflicts and independent review. Include any essential invariant even if that requires blocking for more context.

Rule: BR-PACKET
Decision: approved

#### Scenario: Clean consumer can distinguish the boundary
Scenario ID: AC-PACKET-CLEAN
- **WHEN** a new reader receives only a projected task with a limit of 100 and a satisfied prerequisite
- **THEN** the reader can accept 100, reject 101, name allowed files and stop conditions and recover the cited decision. The reviewer sees no executor write grant or unrelated history.

#### Scenario: Snapshot changed or budget too small
Scenario ID: AC-PACKET-STALE
- **WHEN** identical files move to another change location, a bound artifact owner, mode, rule, predecessor output, hold, source pin or profile changes, or essential context exceeds the budget
- **THEN** invalidate the old packet and refuse dispatch until regenerated or resized; do not truncate the contrast or turn a derived packet into a new plan.

### Requirement: Bind evidence to independent actors and the actual candidate
The validator SHALL separate declaration, delivery, loading, invocation, observed results and justified exemptions. Bind receipts to assignment, role, session, task, round, candidate, revision, tool order and independently expected result. Require independent review, verify, retrospective and second verify on the same candidate.

External operations without repository writes SHALL require separate live proof.

Rule: BR-PROOF
Decision: approved

#### Scenario: Distinct roles and a justified exemption
Scenario ID: AC-PROOF-VALID
- **GIVEN** authorized preflight with base, manifest and owner dispositions, RED/GREEN for behavior changes and characterization only for eligible unchanged behavior
- **WHEN** executor and reviewer have separate sessions with observed loads before use, QA has justified `none` and a proven result, and both verification runs agree
- **THEN** accept the matching evidence set without inventing a QA load; a justified executor or reviewer exemption is treated identically for skill evidence, never as exemption from the role.
- **AND** for an authorized external executor, require distinct, ordered and independently correlated scope approval, execution and readback before freeze. Bind the exact task, rule/scenario pairs, target, approved revision and independent expectations. Keep policy tests and RED/GREEN with their implementation owner.

#### Scenario: Replay, weak observation or changed bytes
Scenario ID: AC-PROOF-INVALID
- **WHEN** a receipt is replayed, a native invocation is replaced by a file read, the only evidence is self-report, review reuses the author, or the candidate changes after review
- **THEN** refuse the affected proof and overall PASS, identify the failed check, and require fresh independent observation or a new candidate as appropriate.
- **AND** refuse operational proof for a task with declared writes (even if absent from the manifest), characterization, missing scope, mixed proof types, mismatched target or incomplete readback. Neither empty writes nor a rehearsal authorizes an operation or substitutes for live receipts.

### Requirement: Document and diagnose the actual installation
The installer documentation and doctor SHALL cover upstream-supported setup of Superpowers per harness, OpenSpec, standalone bundle and optional CLI/adapters, fresh and existing projects, upgrades, rollback, recovery and removal. Explain configuration, architecture, contracts, skills, models, planning, execution, troubleshooting and supported combinations. Keep English and zh-TW behavior guidance synchronized. Do not modify existing settings in diagnostics.

Rule: BR-INSTALL
Decision: approved

#### Scenario: Resolve the desired schema
Scenario ID: AC-INSTALL-DEFAULT
- **WHEN** a consuming project specifies `schema: superpowers-bridge` in `openspec/config.yaml` without an override
- **THEN** identify the resolved path, source and effective version, show the applicable review pins, validate the actual schema and distinguish a bundle-only installation from a qualified adapter.

#### Scenario: A change selects another schema
Scenario ID: AC-INSTALL-SHADOW
- **WHEN** change metadata overrides the project or an explicit selection overrides both
- **THEN** report the winning source and any mismatch; do not rewrite the change, assume that a configured schema is active or initialize a project to fix a diagnostic.

### Requirement: Report integration independently from structure and authority
The read-only doctor SHALL report mode, owner, canonical task source, competing sources, native identity, bundle provenance, task, skill and rule checks, coverage state, integration and execution authorization separately. Unknown evidence is not a pass.

Rule: BR-DIAGNOSIS
Decision: approved

#### Scenario: Structural success without integration
Scenario ID: AC-DIAGNOSIS-LOCAL
- **WHEN** a standalone directory passes marked planning but has no native root, or an import still lacks revalidation
- **THEN** report structural success for the first and integration unavailable or pending respectively, show missing evidence and never label either managed or authorize execution.

#### Scenario: Integrated planning without a mandate
Scenario ID: AC-DIAGNOSIS-MANAGED
- **WHEN** both validators agree on one rediscovered managed binding, coverage is planned and no execution grant exists
- **THEN** show the root, change, paths, schema source, bundle version and pin, report integrated planning and planned coverage, and return `execution_authorized: false` even if a later artifact is ready.
