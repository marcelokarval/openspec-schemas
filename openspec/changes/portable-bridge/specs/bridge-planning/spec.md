## ADDED Requirements

### Requirement: Qualify the principal harness route and planning mode
The Bridge SHALL check the host's intent classification against mandate, existing artifacts, uncertainty, risk, reversibility, dependencies, business effect and project policy. Preserve CREATE, CONTINUE, UPDATE, ANALYZE and REVALIDATE as modes distinct from routes. Apply the discovery, contrast, decision, drafting, resizing, semantic review and delivery sequence in D1 without requiring a named planner or UI.

Rule: BR-ROUTE
Decision: approved

#### Scenario: Small and read-only requests stay small
Scenario ID: AC-ROUTE-LIGHT
- **WHEN** given a factual question, a diagnostic request, a spelling correction and an isolated low-risk behavior fix respectively
- **THEN** select ANSWER, ANALYZE, DIRECT and FOCUSED respectively; the first two have no edits, the third no project setup, the fourth a scoped test-first contract.

#### Scenario: A one-line financial rule changes behavior
Scenario ID: AC-ROUTE-FULL
- **WHEN** a request changes the inclusive limit in a payment policy with no prior change
- **THEN** require FULL/CREATE including the exact-boundary and just-over cases, investigate unresolved authority and stop at planning handoff absent execution authority.

#### Scenario: Recover without inventing a new change
Scenario ID: AC-ROUTE-RESUME
- **WHEN** asked to continue, amend, inspect or recheck an existing change
- **THEN** choose RESUME/CONTINUE, RESUME/UPDATE, ANALYZE/ANALYZE or REVALIDATE/REVALIDATE respectively; preserve IDs and proven progress, invalidate affected evidence on amendment and report missing inputs instead of reconstructing them from chat.

### Requirement: Bind planning to one artifact owner
The planner SHALL check artifact mode and ownership before authoring and again at handoff. A project change requires `openspec-managed`. Neither a directory check nor an import grants execution.

Rule: BR-IDENTITY
Decision: approved

#### Scenario: Native ownership survives handoff
Scenario ID: AC-IDENTITY-MANAGED
- **WHEN** native resolution identifies the root, change ID and path, schema and origin, pinned reference bundle and version, owner, output paths and sole task index before writing
- **THEN** bind those values and qualify managed planning only after rediscovery matches, OpenSpec lists the change and reports `plan` and all its prerequisites done, and strict validation and marked Bridge planning with required skills and coverage pass on the same files.

#### Scenario: Handoff precedes post-implementation evidence
Scenario ID: AC-IDENTITY-STAGE
- **WHEN** the reference reports all six artifacts through `plan` done but `isPlanningComplete: false`, `verify` ready and `retrospective` blocked
- **THEN** preserve the native status and allow the artifact-stage check alone to pass without creating evidence; a missing `plan` or prerequisite fails that check.

#### Scenario: A directory cannot establish a project identity
Scenario ID: AC-IDENTITY-MISMATCH
- **WHEN** any binding is missing before authoring, a competing editable index exists, or a different path, schema source or candidate bundle appears at handoff
- **THEN** block the affected write or handoff, identify the discrepancy for the maintainer and require reconciliation and fresh checks; never fall back to independent planning.

#### Scenario: Explicit independent documentation
Scenario ID: AC-IDENTITY-STANDALONE
- **WHEN** the owner explicitly selects permitted `standalone` documentation with one source and no OpenSpec root
- **THEN** allow independent authoring, recheck that source at handoff and report structure only, without initialization, native lifecycle claims or Apply eligibility.

#### Scenario: Import awaiting reconciliation
Scenario ID: AC-IDENTITY-PENDING
- **WHEN** `import` identifies existing documents but transfer permission, the resolved destination, matching IDs and progress, sole ownership or fresh validation is missing
- **THEN** report pending and name the missing condition; do not transfer without permission and a resolved destination, overwrite conflicting work or claim a managed handoff.

#### Scenario: Import becomes a managed change
Scenario ID: AC-IDENTITY-IMPORTED
- **WHEN** an authorized transfer preserves IDs and progress, repairs links and leaves only the registered destination editable
- **THEN** require a new managed binding, both validations on the destination, a fresh snapshot and reconfirmed holds before managed handoff; preserve the execution boundary.

### Requirement: Resolve versioned preferences without escalating policy
The Bridge SHALL validate the D2 YAML against a versioned JSON Schema, reject unknown fields and report the origin of each effective preference. Apply the same resolution to doctor, planning and dispatch. Trusted user mappings resolve paths; no project may assign trust, credentials, grants or a different locked model.

Rule: BR-CONFIG
Decision: approved

#### Scenario: Narrow permissions and override a preference
Scenario ID: AC-CONFIG-NARROW
- **WHEN** a project changes an unlocked language from English to pt-BR and restricts allowed roles from executor and reviewer to reviewer
- **THEN** show pt-BR and reviewer only, with both source layers and no mutation of user settings.

#### Scenario: Attempt to override a denial
Scenario ID: AC-CONFIG-DENY
- **WHEN** a change enables a denied origin, weakens independent review, changes a locked profile or specifies an unsupported version
- **THEN** identify the offending field and authority, reject admission, disclose no secrets and do not silently fall back to defaults.

#### Scenario: Artifact policy cannot weaken ownership
Scenario ID: AC-CONFIG-ARTIFACTS
- **WHEN** resolving the D2 example, an unknown mode, implicit standalone selection, disabled import revalidation or permission for duplicate editable sources
- **THEN** accept the example with `bridge.artifacts.mode` set to `openspec-managed` and reject each invalid variant with its source and field; permission to use a mode is not selection.

### Requirement: Keep one traceable, independently reviewable work graph
The planner SHALL link literal task IDs to requirements, decisions, rule/scenario pairs, owner, outcome, exact inputs and output, dependency edges, writes, exclusions, resources, profiles, skills, acceptance, proof method and stop/resume. Validate both directions. Resize after drafting. Separate structural acceptance, semantic review, conflict-free scheduling and authority.

Rule: BR-GRAPH
Decision: approved

#### Scenario: Produce a marked plan and preserve legacy reads
Scenario ID: AC-GRAPH-MARKED
- **WHEN** a producer provides one exact output consumed by two tasks that share a mutable port
- **THEN** both become dependency-ready after acceptance but cannot run together; preserve the output ID through re-projection. An explicitly legacy reader may read a valid old plan without rewriting it.

#### Scenario: Structure is incomplete or meaning differs
Scenario ID: AC-GRAPH-REJECT
- **WHEN** any marker required for new work is removed, an output mismatches, a cycle exists, a rule contrast is orphaned or a task silently reverses that contrast
- **THEN** reject the structural defects by ID and have independent semantic review block the last case even if the parser succeeds. Hold affected descendants, not unrelated work.

### Requirement: Distinguish recommendation, constraint, selection and observation
The resolver SHALL return separate recommended, required, resolved and observed model/reasoning values per task and role, including provenance, independence and fallback reasons. The example aliases in D2 are replaceable preferences. Never infer observed model from the request.

Rule: BR-PROFILE
Decision: approved

#### Scenario: Preferred profile unavailable
Scenario ID: AC-PROFILE-FALLBACK
- **WHEN** implementation prefers `sol#medium`, an explicitly allowed equivalent meets the floor, and the host cannot report its actual model
- **THEN** show the disclosed substitution and `observed: unknown`; do not schedule a challenger unless there is material uncertainty.

#### Scenario: Required profile or independence unavailable
Scenario ID: AC-PROFILE-BLOCK
- **WHEN** only a lower reasoning level is available for a hard floor, a required observation is missing, or review would reuse the author's session
- **THEN** block that role with a precise resume condition; never silently lower the floor or count self-review.
