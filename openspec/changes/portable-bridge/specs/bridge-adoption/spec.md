## ADDED Requirements

### Requirement: Measure task quality as well as prompt cost
The operator SHALL compare full and minimal discovery on frozen bilingual cases with identical revisions, model/reasoning and host settings. Record denominators and repeats, route accuracy, required recall, excess loads, exemptions, rule coverage, clean consumption, compatible assignments, planned/observed differences, retries, rework and tokens across all roles.

Rule: BR-BENCH
Decision: approved

#### Scenario: Smaller prompt still misses a mandatory skill
Scenario ID: AC-BENCH-REGRESS
- **GIVEN** editorial and financial contrasts, exemptions, mandatory specialists, aliases, homonyms, missing tools, stale pins, changed versions and a newly discovered dependency
- **WHEN** prompt tokens fall but one required skill, blocked case or material contrast is missed
- **THEN** reject promotion regardless of savings, identify the case and include the retry cost.

#### Scenario: Equivalent results at lower total cost
Scenario ID: AC-BENCH-GAIN
- **WHEN** all mandatory cases pass, no unsafe route is admitted, correct exemptions and clean consumption do not regress and aggregate tokens fall
- **THEN** report the measured difference for that matrix only; missing comparable usage data yields unknown savings, never an improvement claim.

### Requirement: Qualify adoption before changing the operator's environment
The release owner SHALL rehearse clean installation, upgrade with existing settings, recovery and removal without modifying upstream tools. Test planning on one host and consumption on another without history, scoped execution on a separately authorized fixture, independent review and repeated verification. Require an operation-specific matrix, known residuals and a tested rollback procedure before cutover.

Rule: BR-REHEARSE
Decision: approved

#### Scenario: Rehearsal on clean and upgraded fixtures
Scenario ID: AC-REHEARSE-OK
- **WHEN** each qualified combination installs from reviewed sources and repeats the same change in fresh sessions
- **THEN** preserve unrelated settings, reproduce the task IDs, contrasts and candidate decision, and demonstrate removal leaves original tools usable. Label untested combinations separately.

#### Scenario: Consumer or rollback is not ready
Scenario ID: AC-REHEARSE-HOLD
- **WHEN** a required consumer cannot load the new source, a rollback would overwrite unique data or a mandatory host lacks proof
- **THEN** block that adoption scope before touching the operator's live directories. Do not count a synthetic fixture as live qualification.

### Requirement: Integrate local library changes before cloning
The operator SHALL reconcile `~/.agents` with the `agents-global` remote default branch. Before cloning, integrate eligible differences via reviewed topic-branch commits, push, PR, checks, merge and remote tree readback. Keep secrets, caches and private state out of Git; unresolved unique data blocks transition. This is not a Bridge release.

Rule: BR-UPSTREAM
Decision: approved

#### Scenario: Local changes are not yet upstream
Scenario ID: AC-UPSTREAM-MERGED
- **GIVEN** a full classification of unpushed commits, staged, unstaged, untracked, ignored, linked and unique local data
- **WHEN** the local skill and its reference differ from the remote default branch
- **THEN** require the authorized commit set, PR identity, satisfied checks, merged status and remote tree equality for both paths, even for squash merges. If nothing is missing, prove parity instead of manufacturing an empty PR.

#### Scenario: PR opened but not merged
Scenario ID: AC-UPSTREAM-STOP
- **WHEN** a PR is merely open, the target tree omits a reviewed change, local files change again or a private item is unclassified
- **THEN** withhold the clone gate and leave the active discovery directory in place.

### Requirement: Clone the integrated repository into the projects directory
The operator SHALL clone the verified remote into `~/Backup/Projetos/agents-global` only after the upstream gate. Use the official Git workflow, not a move, copy, worktree, replacement symlink or parallel runtime. Check the destination, effective origin, integrated revision, tracked contents, catalog inputs and clean status. Record paths via trusted local mapping rather than hard-coding them into portable task identities.

Rule: BR-CLONE
Decision: approved

#### Scenario: Verified independent checkout
Scenario ID: AC-CLONE-OK
- **WHEN** the target is absent and the approved remote revision is cloned and verified
- **THEN** both original and clone exist independently, the reviewed skill bytes match and the original discovery path remains unchanged.

#### Scenario: Occupied destination or different revision
Scenario ID: AC-CLONE-STOP
- **WHEN** the destination already exists, the origin differs or the remote has advanced beyond the verified input
- **THEN** stop before overwriting, reusing or switching anything; requalify the exact checkout and revision with the owner.

### Requirement: Replace discovery only after source verification
The operator SHALL require a quiescent window, scoped authorization and a verified clone. Rename `~/.agents` to `~/.agents.remove` **first**, then create a new real `~/.agents` directory. Preserve the old tree intact. No automatic deletion, second backup or redirection.

Rule: BR-SWITCH
Decision: approved

#### Scenario: A safe transition is available
Scenario ID: AC-SWITCH-ORDER
- **GIVEN** an inventory of service, watcher, hook, launcher, catalog, harness, absolute-path and instruction consumers, plus rechecked upstream parity, ownership, links, mounts, space and unique state
- **WHEN** consumers are quiescent, the preserved name is free and all preconditions still hold
- **THEN** observe the old directory identity at `.agents.remove` before creating a distinct `.agents`; the clone remains in projects and neither new directory is a symlink to the other.

#### Scenario: Collision or interrupted creation
Scenario ID: AC-SWITCH-STOP
- **WHEN** `.agents.remove` exists, a writer is active or the old directory changed
- **THEN** do not rename; if creation instead fails after a successful rename, stop consumers and restore only under the approved recovery procedure with a vacant original path. Never overwrite a newly populated directory.

### Requirement: Bring up a minimal entry point and prove continuity
The operator SHALL populate the new directory with the reviewed instruction entry, mandatory policy references, Superpowers/Bridge bootstrap and catalog lookup only. Rebind the catalog, watchers, hooks, service, clients and pinned sources to their intended trusted locations. Resolve all required instruction links and skill dependencies, including callers with legacy direct paths. Keep unique data and `.agents.remove` until separate human disposition.

Rule: BR-CONTINUITY
Decision: approved

#### Scenario: Fresh sessions see a minimal surface
Scenario ID: AC-CONTINUITY-OK
- **WHEN** the catalog is rebuilt from the verified clone and every in-scope client starts a fresh session
- **THEN** the default surface contains only the reviewed bootstrap allowlist, both language queries resolve, mandatory skills and justified `none` work, pins match and no live dependency reads `.agents.remove`. Compare the final benchmark to the baseline.

#### Scenario: A stale consumer still reads the preserved tree
Scenario ID: AC-CONTINUITY-STOP
- **WHEN** a watcher indexes `.agents.remove`, an instruction link is broken or a newly written file makes reversal unsafe
- **THEN** mark cutover incomplete, keep both trees, quiesce affected consumers and require an owner-approved non-overwriting recovery. Never infer cleanup permission from successful startup.
