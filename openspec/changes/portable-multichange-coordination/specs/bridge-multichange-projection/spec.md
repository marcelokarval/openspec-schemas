## ADDED Requirements

### Requirement: Require usable evidence throughout the ancestry
Requirement ID: REQ-MC-PROOF
Decision ID: DEC-MC-D4
The projection SHALL require consistent checked state, matching output, artifact reference and digest, current producer candidate and independently verified acceptance on every consumed edge. It MUST propagate unresolved causes through active dependencies without changing history.

Rule: BR-MC-PROOF
Decision: proposed

#### Scenario: Accepted producer with two consumers
Scenario ID: AC-MC-USABLE
- **WHEN** two consumers have only the same verified producer as prerequisite and no other restrictions
- **THEN** both become dependency-ready with the exact same bound output; neither gains execution authority.

#### Scenario: Reacceptance required despite a checkmark
Scenario ID: AC-MC-REVOKED
- **WHEN** acceptance is missing or withdrawn, or a rule, map or review hold applies upstream of a checked intermediate
- **THEN** block downstream use across changes with root cause, path, owner and resume condition, keep marks intact and preserve unrelated work.

#### Scenario: Structurally inconsistent proof
Scenario ID: AC-MC-SUBSTITUTE
- **WHEN** a claimed output digest differs from its pinned artifact or a same-number task from another change is substituted
- **THEN** reject the invalid record rather than treating it as a valid pending acceptance.

#### Scenario: Planning has no candidate manifest
Scenario ID: AC-MC-CURRENCY
- **WHEN** the independent owner can reproduce the accepted producer identity over the same scope and base during planning versus only supplying a historical digest
- **THEN** allow planning use only in the first case, hold the second, and require fresh candidate equality at preflight even for the first.

### Requirement: Distinguish typed conflicts from dependencies
Requirement ID: REQ-MC-CLAIMS
Decision ID: DEC-MC-D5A
The composer SHALL combine local and additional declared claims before selection, treating exact and path-segment ancestor write overlaps, read/write overlaps and shared exclusive resources as contention, not precedence. It MUST retain marked and live reservations and never relax a coarser host restriction.

Rule: BR-MC-CLAIMS
Decision: proposed

#### Scenario: Two readers
Scenario ID: AC-MC-READ
- **WHEN** two otherwise eligible tasks only read the same file, declare disjoint writes and have two free slots
- **THEN** allow both in the advisory front unless a stricter local or native constraint applies.

#### Scenario: One writer or shared resource
Scenario ID: AC-MC-CONTEND
- **WHEN** one task writes a reader's ancestor directory, both write the same file or both require `db:main`
- **THEN** retain both dependency-ready IDs, name each conflict and select at most one without adding edges; `src/a` and `src/ab` do not overlap by prefix alone.

#### Scenario: Held reservations and incomplete reads
Scenario ID: AC-MC-RESERVE
- **WHEN** a held in-progress task reserves a path or an active owner has unknown reads
- **THEN** preserve that path claim and allow no concurrent selection alongside unknown reads; a missing read declaration differs from an explicit empty set.

### Requirement: Render one deterministic advisory projection
Requirement ID: REQ-MC-VIEW
Decision ID: DEC-MC-D5B
The composer SHALL expose readiness, holds, conflict pairs, a capacity-bounded front, hypothetical waves and the longest pending dependency chain as distinct results from one model. All renderings MUST preserve those results and label simulations non-authorizing.

Rule: BR-MC-VIEW
Decision: proposed

#### Scenario: Stable ties and blocked longest chain
Scenario ID: AC-MC-CHAIN
- **WHEN** two blocked pending chains each have three nodes and an unrelated shorter chain is available
- **THEN** report the lexicographically first longest sequence by pending count, not time, and simulate only unblocked work without writing evidence.

#### Scenario: Recompose before selection
Scenario ID: AC-MC-FRONT
- **WHEN** the earlier of two contending ready tasks acquires a confirmed hold and the other has no impediment
- **THEN** recompose so the other can enter the front at capacity one; capacity zero produces an empty front and ends simulation.

#### Scenario: Equivalent views
Scenario ID: AC-MC-RENDER
- **WHEN** rendering a single snapshot as JSON, ASCII and Mermaid with punctuation in IDs or reasons
- **THEN** preserve identities, edge types, blockers, conflicts, order and advisory status while escaping presentation text.

#### Scenario: Forecast is not evidence
Scenario ID: AC-MC-FORECAST
- **WHEN** a first-wave producer would satisfy a pending consumer's last dependency
- **THEN** forecast the consumer in the next wave assuming acceptance, never in the current front, and leave existing proof gaps on other checked outputs unresolved.
