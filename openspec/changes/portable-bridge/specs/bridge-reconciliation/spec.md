## ADDED Requirements

### Requirement: Account for every source before promotion
The maintainer SHALL have a path-by-path inventory of published refs, local stack, current checkout (including untracked and ignored candidates), installed bundle, launcher, adapters, receipts, operator assets and registry. Record revision, content identity, mode, owner, consumer, classification and disposition. Publish only sanitized, redistributable material. An old comparison is not current authority.

Rule: BR-INVENTORY
Decision: approved

#### Scenario: Identical names hide distinct versions
Scenario ID: AC-INVENTORY-DIFF
- **WHEN** two matching files, one changed launcher and one installed-only observer are compared
- **THEN** report exactly two matches, one divergence and one local-only artifact; identify the observing consumer without copying session data.

#### Scenario: A source cannot be accounted for
Scenario ID: AC-INVENTORY-HOLD
- **WHEN** a path has unknown ownership, unreadable bytes or possible private material
- **THEN** mark its promotion blocked, preserve it in place and exclude its contents from public output; do not report a complete reconstruction.

### Requirement: Recover portable behavior without importing host policy
The Bridge SHALL assign one versioned source to each portable function and a reproducible recipe or an explicit private owner to everything else. Recover the portable semantics of stack-check, guard, broker, qualification, verification, observer and delivery experiments. Keep local admission separate from projection and from permission. A blanket branch merge or import of operator archives is not reconciliation.

Rule: BR-RECOVER
Decision: approved

#### Scenario: Restore a reviewed portable set
Scenario ID: AC-RECOVER-SET
- **WHEN** a clean fixture contains only the selected sources, examples and declared dependencies
- **THEN** reconstruct the expected component manifest with equal digests and modes, preserve legacy output for the same fixture and identify each remaining local binding separately.

#### Scenario: An installed change lacks a source
Scenario ID: AC-RECOVER-GAP
- **WHEN** a selected adapter differs from its only recorded revision or a module embeds a workstation identity
- **THEN** refuse a reproducibility claim until the delta is reviewed and ported or assigned a documented private owner and recovery method.

### Requirement: Monitor drift independently of issue availability
The weekly and manual checks SHALL distinguish installed, reviewed, latest detected and latest qualified versions, compatibility and migration need for dependencies, bundle, contracts, catalog, skills, hosts and adapters. Check public references in CI and local inventory privately. Only reviewed promotion after compatibility tests can change pins. No automatic install.

Rule: BR-DRIFT
Decision: approved

#### Scenario: Issues are disabled and validation succeeds
Scenario ID: AC-DRIFT-NOTICE
- **WHEN** a newer upstream release validates and issue creation is disabled
- **THEN** surface the drift in the job summary without an issue write or a failing notification step; with issues enabled update a single matching notice on repeat.

#### Scenario: Compatibility breaks or lookup fails
Scenario ID: AC-DRIFT-BREAK
- **WHEN** validation fails with issues disabled, or an upstream lookup returns no version
- **THEN** respectively fail compatibility or report a failed lookup as unknown, retain the last qualified pair and never suppress the verdict behind a notification.
