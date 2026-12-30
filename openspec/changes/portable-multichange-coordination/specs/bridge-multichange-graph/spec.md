## ADDED Requirements

### Requirement: Compose only named managed participants
Requirement ID: REQ-MC-MAP
Decision ID: DEC-MC-D1
The portable composer SHALL accept an explicit closed version-1 integration map for at least two distinct registered active changes in one checkout. It MUST preserve each change's sole editable progress index and reject configuration that supplies code, authority or ambiguous membership.

Rule: BR-MC-MAP
Decision: proposed

#### Scenario: Repeated local IDs do not collide
Scenario ID: AC-MC-NAMES
- **WHEN** `alpha` and `beta` each have task `1.1` and a third registered change is not in the map
- **THEN** identify `alpha/1.1` and `beta/1.1` separately, exclude the third change and leave both plans and indexes unchanged.

#### Scenario: Reject ambiguous membership or policy injection
Scenario ID: AC-MC-INVALID
- **WHEN** a map repeats a key or participant, references an archived, imported or foreign participant, supplies a grant, or uses an unsupported version
- **THEN** reject the entire composition with a field diagnostic and no partial graph offered as usable.

#### Scenario: No map for an existing caller
Scenario ID: AC-MC-LEGACY
- **WHEN** an existing single-change caller uses its normal interface without opting in
- **THEN** preserve its old result and dependencies without scanning for a map; an explicit global request without a map fails instead.

### Requirement: Revalidate the complete phase snapshot
Requirement ID: REQ-MC-CAPTURE
Decision ID: DEC-MC-D2
The composer SHALL reuse qualified marked guard captures with required skills and coverage, bind all participant identities, artifacts, source revisions, phase, map, evidence, holds, decisions and reservations to a deterministic snapshot, and reject inconsistent capture or reuse. It MUST NOT infer trust from a caller-supplied digest.

Rule: BR-MC-CAPTURE
Decision: proposed

#### Scenario: Reproducible input
Scenario ID: AC-MC-STABLE
- **WHEN** a trusted reader reacquires identical bytes, bindings and phase in a different enumeration order
- **THEN** obtain the same composite ID with each member snapshot identifiable and no second Markdown interpretation.

#### Scenario: First participant changes during the last read
Scenario ID: AC-MC-DRIFT
- **WHEN** a plan, map, proof, condition, reservation generation or source pin changes during capture or before reuse
- **THEN** return `stale_snapshot`, identify the changed input class and withhold all fronts and packets until recaptured.

#### Scenario: A matching version is not a matching reader
Scenario ID: AC-MC-ORIGIN
- **WHEN** a participant resolves to unreviewed scripts with the same version, an unqualified legacy result or a failed required guard
- **THEN** identify the participant and stop composition without fallback or dropping the participant.

### Requirement: Validate external output edges and conditional decisions
Requirement ID: REQ-MC-EDGES
Decision ID: DEC-MC-D3
The composer SHALL validate exact qualified producer, output and consumer identities and reject cycles over all possible dependencies. Only a current owner decision for the corresponding map and condition may require or exclude a conditional edge.

Rule: BR-MC-EDGES
Decision: proposed

#### Scenario: Require or exclude exactly one dependency
Scenario ID: AC-MC-BRANCH
- **WHEN** the owner proves `required` and then, on a new capture, `excluded` for a link to an unfinished producer
- **THEN** first wait for its exact output and then remove only that obligation, retaining local and other mandatory edges.

#### Scenario: Absence is not exclusion
Scenario ID: AC-MC-UNKNOWN
- **WHEN** evidence is absent, stale or contradictory even though a map author wants the link excluded
- **THEN** report `unknown`, hold that consumer and active descendants and leave unrelated nodes unaffected.

#### Scenario: Qualified output mismatch
Scenario ID: AC-MC-MISMATCH
- **WHEN** `alpha/1.1` produces `sessions` but a link requests `events`, or the target is missing or duplicated
- **THEN** reject the link and composition with both endpoint IDs and the specific fault.

#### Scenario: Potential cycle across otherwise valid plans
Scenario ID: AC-MC-CYCLE
- **WHEN** adding a currently excluded conditional edge would close a path across local and mandatory edges
- **THEN** reject with a stable cycle witness; an overlapping file alone cannot produce a cycle.
