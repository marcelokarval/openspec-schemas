## ADDED Requirements

### Requirement: Qualify each operation on a specific host composition
The matrix SHALL key evidence by harness, version, backend, adapter version, operation, capability and policy digest. Report L0 instructions, L1 structural validation, L2 role projection, L3 observed events, L4 proven pre-effect veto and L5 authorized end-to-end proof for the declared scope. No blanket host rating. An adapter may refuse or abstain, never confer host permission. Unqualified operations requiring stronger guarantees must stop.

Rule: BR-MATRIX
Decision: approved

#### Scenario: Different guarantees on the same host
Scenario ID: AC-MATRIX-SPLIT
- **WHEN** a live authorized fixture proves pre-effect denial and native refusal preservation for an edit but only context delivery for delegation
- **THEN** report at most L4 for the edit and L2 for delegation; a fixture without a live host proves contract behavior only.

#### Scenario: Composition has changed
Scenario ID: AC-MATRIX-STALE
- **WHEN** a plugin order, backend, binary, adapter, policy or capability differs from the receipt
- **THEN** invalidate the affected qualification, require a positive operation and a negative no-effect control before promotion, and preserve unrelated verified tuples.

### Requirement: Integrate OmO through Senpi without conflating observation and control
The OmO binding SHALL expose the common Bridge tool via a Senpi extension. Evaluate covered operations at `tool_call`, observe the final input at `tool_call_ready`, and bind `tool_result` to the same session and call. Qualify direct, nested, parallel and delegated calls separately.

Rule: BR-SENPI
Decision: approved

#### Scenario: Scoped denial before a write
Scenario ID: AC-SENPI-VETO
- **WHEN** an edit exceeds the assigned path set
- **THEN** the pre-call handler blocks it, the effect counter remains zero, and a sibling call cannot assume the denied result satisfied a dependency.

#### Scenario: A later handler changes arguments
Scenario ID: AC-SENPI-OBSERVE
- **WHEN** an accepted input changes before the observation-only event
- **THEN** record the final input identity without logging its body, flag divergence and withhold L4 for the unprotected composition; never claim a veto from observation.

### Requirement: Bind OpenCode to the actual server and final executor
The OpenCode plugin SHALL qualify `execute.before` and post-decode checks on the resolved local location. OpenChamber inherits evidence only for the same server and snapshot. Verify native skill provenance separately from file reads.

Rule: BR-OPENCODE
Decision: approved

#### Scenario: Decoding changes the destination
Scenario ID: AC-OPENCODE-TARGET
- **WHEN** a permitted edit is decoded to an excluded path or a move has one excluded endpoint
- **THEN** deny before the executor runs; on a permitted control run the executor once subject to native permissions.

#### Scenario: A skill has the right name but an unknown producer
Scenario ID: AC-OPENCODE-OPAQUE
- **WHEN** a skill is shadowed, a virtual reader is substituted or the UI uses another backend
- **THEN** report the unproven operation as opaque; a matching document or exported session alone cannot prove the executor identity.

### Requirement: Bind Codex only to emitted pre-use events
The Codex binding SHALL use a trusted, scoped `PreToolUse` configuration, preserve native decisions and check all local patch paths and effective working directories. It SHALL classify unobserved channels explicitly and avoid forwarding command bodies or private arguments to the common gate.

Rule: BR-CODEX
Decision: approved

#### Scenario: One path in a multi-file patch is outside scope
Scenario ID: AC-CODEX-PATCH
- **WHEN** one move destination is not allowed or the mandatory gate is unavailable
- **THEN** deny the entire covered operation with zero writes; a passing check abstains rather than granting permission.

#### Scenario: No pre-use event is emitted
Scenario ID: AC-CODEX-GAP
- **WHEN** input continues through an existing shell without a fresh event or the hook is not trusted
- **THEN** declare the gap and withhold enforcement qualification; parsing a hook configuration is insufficient.

### Requirement: Verify each additional native transport independently
Hermes, AGY and DSH SHALL each map their actual, version-qualified session identity, root, tool, request and result channels to the shared envelope. For each, test a permitted local operation, an out-of-scope operation, missing identity, unavailable gate and an unobserved route. If no supported native surface exists, document the capability ceiling; never simulate deployment.

Rule: BR-TRANSPORT
Decision: approved

#### Scenario: Hermes changes session
Scenario ID: AC-HERMES-SESSION
- **WHEN** the same covered request is delivered first under its assigned Hermes session and then under a different session
- **THEN** only the first may proceed subject to native permission; reject the reused assignment and never reuse its receipt.

#### Scenario: AGY lacks a qualified pre-effect callback
Scenario ID: AC-AGY-CALLBACK
- **WHEN** a read-only projection is supported but the required write callback is absent
- **THEN** deliver the projection at its proven level and refuse controlled write readiness without enabling permissive flags.

#### Scenario: DSH changes execution root
Scenario ID: AC-DSH-ROOT
- **WHEN** the same operation is requested with an admitted root and then an unbound or remote target
- **THEN** preserve the host decision on the first and block the second from the governed route; local qualification never transfers automatically.
