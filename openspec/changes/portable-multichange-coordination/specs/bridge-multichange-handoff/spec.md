## ADDED Requirements

### Requirement: Provide bounded read-only global operations
Requirement ID: REQ-MC-QUERY
Decision ID: DEC-MC-D6A
The optional interface SHALL separate `global-planning`, `global-project`, `global-preflight` and `global-audit` from the v1 single-change CLI. It MUST expose provenance, phase and qualification, return `execution_authorized: false` and reject malformed or oversized requests without partial handoff.

Rule: BR-MC-QUERY
Decision: proposed

#### Scenario: Query and audit have different effects
Scenario ID: AC-MC-AUDIT
- **WHEN** planning captures a snapshot, project receives matching owner confirmation and audit later detects changed map bytes
- **THEN** return a planning ID, a read-only projection and a drift explanation respectively; audit never returns a usable batch or repairs files.

#### Scenario: Caller data is not host evidence
Scenario ID: AC-MC-REHEARSE
- **WHEN** an unbound CLI caller supplies self-consistent records, matching digests and a claimed preflight
- **THEN** report at most structural rehearsal, never an operational handoff; reject any attempted trust override.

#### Scenario: Enforce limits before returning results
Scenario ID: AC-MC-LIMIT
- **WHEN** a valid request has 64 participants versus 65, or a record breaches the byte, task, edge or conflict budget
- **THEN** admit the exact participant boundary within other limits and reject each excess with nonzero status, bounded reasons and no partial projection.

### Requirement: Bind role packets to refreshed member preflights
Requirement ID: REQ-MC-PACKET
Decision ID: DEC-MC-D6B
The handoff SHALL require successful preflight for every member on the same base, phase-specific hold confirmation and fresh independent reproduction of the selected local packets and global front. It MUST bind each wrapper to local and global identities, role, external proofs and claims without expanding local rights.

Rule: BR-MC-PACKET
Decision: proposed

#### Scenario: Two-step confirmation and packet regeneration
Scenario ID: AC-MC-WRAP
- **WHEN** the first preflight returns a new phase ID and the second supplies matching confirmations and unchanged selected task/role pairs
- **THEN** regenerate packets for eligible members only, preserve their budgets and empty reviewer and QA write sets, and bind exact external dependencies to each wrapper.

#### Scenario: Reproduce a promoted alternative
Scenario ID: AC-MC-OVERLAY
- **WHEN** an unsatisfied external dependency holds the locally preferred writer and its alternative has no other impediment
- **THEN** derive the additive decision holds again, regenerate the alternative's packet with the same derived v1 digest, retain the original guard identity and reject any caller-substituted overlay.

#### Scenario: No reuse of planning consent
Scenario ID: AC-MC-PHASE
- **WHEN** one manifest fails, holds are unconfirmed or from planning, or the selected task leaves the front between steps
- **THEN** withhold the entire requested handoff, name the reason and neither substitute another task nor downgrade to a legacy route.

#### Scenario: Packet substitution or excess
Scenario ID: AC-MC-PACKET
- **WHEN** a locally valid packet is replayed under a different role, participant, snapshot or insufficient budget
- **THEN** reject the wrapper without dropping proof fields or invoking any embedded command.

### Requirement: Keep native scheduling and acceptance native
Requirement ID: REQ-MC-NATIVE
Decision ID: DEC-MC-D7A
The OmO translator SHALL produce only data for a separately bound native consumer, preserve dependency evidence and exclusive claims, and require host-side session, mandate, generation and capacity checks. It MUST NOT dispatch, reserve, manufacture grants, close tasks or infer acceptance from native observations.

Rule: BR-MC-NATIVE
Decision: proposed

#### Scenario: Conservative translation
Scenario ID: AC-MC-NATIVE
- **WHEN** a bound test consumer translates two identically numbered tasks and supports only exclusive path claims
- **THEN** round-trip each qualified ID without collision, carry snapshot and satisfied inputs, union reads with writes for reservations only and respect any stricter native serialization.

#### Scenario: Stale or unbound consumer
Scenario ID: AC-MC-DENY
- **WHEN** session or mandate differs, a reservation changes, capacity is exhausted, generation protection is missing or the native selector refuses
- **THEN** hold the affected handoff with zero dispatch and no override; require fresh native reconciliation rather than retrying as a direct edit.

#### Scenario: Native completion is not acceptance
Scenario ID: AC-MC-RECEIPT
- **WHEN** a host reports completion but lacks independent review, QA or acceptance required by its policy
- **THEN** retain the observation separately and keep dependent outputs unavailable.

#### Scenario: Idle host cannot reserve unknown reads
Scenario ID: AC-MC-UNDECLARED
- **WHEN** an otherwise eligible singleton has no read declaration and all native slots are free
- **THEN** keep the advisory suggestion but refuse handoff until the owner declares reads and a new capture and preflight succeed.

### Requirement: Qualify each adapter operation separately
Requirement ID: REQ-MC-HOSTS
Decision ID: DEC-MC-D7B
The qualification report SHALL separate query, translation, reservation and effect observation for OmO via Senpi, OpenCode, Codex, Hermes, AGY and DSH by exact host version, placement and operation. Support MUST NOT transfer between routes.

Rule: BR-MC-HOSTS
Decision: proposed

#### Scenario: Partial capability
Scenario ID: AC-MC-MATRIX
- **WHEN** a host can relay a diagnostic but has no qualified reservation mechanism
- **THEN** show the query evidence and unavailable reservation independently and withhold operational handoff for that route.

#### Scenario: No inheritance
Scenario ID: AC-MC-PLACEMENT
- **WHEN** an offline fixture passes but the live version, placement or adapter differs or has not been observed
- **THEN** retain the scoped fixture result and mark that live combination unqualified without activating it.
