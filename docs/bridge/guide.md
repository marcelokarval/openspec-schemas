# Portable Bridge adoption and diagnosis

[English](guide.md) · [繁體中文](guide.zh-TW.md) · [Repository](../../README.md)

## Choose what to install

| Route | Components | What it does not prove |
| --- | --- | --- |
| Bundle only | OpenSpec and the complete [`superpowers-bridge/` bundle](../../superpowers-bridge/README.md#standalone-bundle). Superpowers skills are separate. | Skill invocation, workflow enforcement or a host adapter. |
| Portable queries | The above for native managed use; add the matching source distribution containing `bin/bridge` and `bridge/` (Python 3.12). A standalone document can be diagnosed without OpenSpec. | Host integration or authority. `bin/bridge` is optional, not an install manager. |
| Host integration | Only a separately reviewed adapter and qualified capabilities on the actual host/version. | Support on other hosts or for unobserved operations. An upstream plugin, tool ID or test fixture is not an adapter qualification. |

OpenSpec owns the registered change and artifacts; Superpowers supplies methods;
the Bridge checks declared structure, identity and evidence; the host owns
permissions, orchestration and actual skill loading. This is a local candidate.
The optional query requires no installation into a live harness. Do not copy
`bin/bridge` alone or adapt a live host just to make a compatibility claim.

## Setup and effective configuration

1. **OpenSpec.** The [OpenSpec 2.4.1 README at the review commit](https://github.com/Fission-AI/OpenSpec/blob/288182470c89874d098609396b98ce129ff4d4ab/README.md)
   links to [official standalone installation](https://openspec.dev/docs/installation);
   `openspec install` upgrades that standalone installation. Upstream also
   documents `npm install -g @fission-ai/openspec@latest` (Node ≥22.20.0)
   and `brew install openspec` / `brew upgrade openspec`. These document manager
   routes, not a request to install latest. Keep the existing manager and approved
   pins; check the actual executable with `openspec --version`. With approval,
   use `openspec init` for a new project. For an existing project, inspect
   active changes and generated skills before changing configuration.
2. **Bundle.** Follow the [bundle's standalone instructions](../../superpowers-bridge/README.md#standalone-bundle)
   to copy one complete approved revision and optionally set
   `schema: superpowers-bridge` in `openspec/config.yaml`. Retain other settings.
   On Linux, OpenSpec 2.4.2 looks for the user bundle under
   `${XDG_DATA_HOME:-$HOME/.local/share}/openspec/schemas/superpowers-bridge/`;
   `~/.config/openspec/bridge-skills.tsv` is a separate skill registry.
   A fresh explicitly authorized change can instead select `--schema superpowers-bridge`
   on the native command that supports the option. Do not rewrite metadata on an
   existing change to make a check pass. Selection of the **name** follows
   explicit → change metadata → project default → engine fallback. Selection of
   the **source directory for that name** is different: project shadows user;
   the built-in package is fallback. Check both. Host preferences are separate
   from OpenSpec schema selection: use the destination's actual supported
   profile/runtime configuration. An illustrative design or project field does
   not install an adapter, override denies or establish model availability.
3. **Superpowers.** Use only the native method for the intended host and scope.
   These routes are documented at the pinned [Superpowers v7.1.0 installation section](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/README.md#installation)
   and the pinned [OpenCode installation guide](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/.opencode/INSTALL.md).
   They describe upstream installation, not local Bridge qualification.

| Host | Upstream route |
| --- | --- |
| Claude Code | `/plugin install superpowers@claude-plugins-official` |
| Codex CLI / App | CLI: `/plugins`, search `superpowers`, select **Install Plugin**. App: use **Plugins**. |
| Antigravity (AGY) | `agy plugin install https://github.com/obra/superpowers` (also the upstream update command; do not run blindly when pinned). |
| Hermes | `hermes plugins install obra/superpowers --enable`, then restart. |
| OpenCode | Add `superpowers@git+https://github.com/obra/superpowers.git#v7.1.0` to `plugin` (V1) or `plugins` (V2 ≥2.0.4), preserving existing entries, then restart. For V2 check the serving process and its plugin lock/cache, not just the client config. |
| Pi | `pi install git:github.com/obra/superpowers` is Pi's route, not evidence for OmO/Senpi or DSH. |
| OmO/Senpi, DSH, other unverified hosts | No direct Superpowers installation instructions verified here. Do not transfer the Pi recipe. OpenSpec IDs `dsh`, `pi` and `oh-my-pi` identify OpenSpec targets, not Superpowers support. |

Check the actual session for native discovery **and invocation** of the required
skill in the correct role; use a fresh session if compaction lost bootstrap.
Compare the live model/variant with the requested profile and record fallback or
unknown without guessing. The [skill registry contract](../../superpowers-bridge/README.md#skill-contract-22)
checks pinned role documents, not native use. Skills, role preferences and
evidence provenance do not grant permission.

## Diagnose what actually resolved

Doctor consumes **normalized observations**, not files, shell commands, raw
logs or grants. It performs no filesystem or native queries and cannot confirm
who collected evidence. Establish provenance independently. Collect only
authorized, sanitized metadata; do not include credentials, session exports or
unnecessary private paths. Use opaque owner/observation labels. Startup and
native discovery may change caches: the maintainer observed OpenSpec 2.4.2
`schema which` creating five binary-schema cache files in a fresh isolated HOME.
Run the native collection separately on an authorized consumer, or in a
disposable equivalent with the same search order and pins. A disposable
observation does not prove a live install.

### Collect and normalize

1. From the intended executable record `openspec --version` (`cli_version`).
   Read only the explicit option actually used, that change's `.openspec.yaml`
   and project's `openspec/config.yaml`, plus the engine fallback observed for
   that version. Enter these as `explicit`, `change`, `project`, `engine`. Use
   `null` for a **checked absent** value, omission for unknown. Set
   `project_root` to the discovered root or `null` for a checked non-project
   directory. Do not run `init` to fill a diagnostic gap.
2. For an existing change record `openspec status --change <id> --json`.
   Take `root.path` as the native root, `changeRoot` and `schemaName` as the
   change's identity, and `artifactPaths[id].existingOutputPaths` as the observed
   paths (make them absolute against the change when needed). Normalize just
   `status: {schemaName, changeRoot}` for installation. Never substitute
   `planningHome.defaultSchema`. Use change metadata only when status binds it
   to the requested change in the discovered project. For a project-level
   query without a change, set request `change`, `installation.change` and
   `installation.status` to `null`.
3. For the expected name run `openspec schema which <name> --json` and
   `openspec schema validate <name> --json`. The native `path` values are
   **bundle directories**. For each independently resolved path join `schema.yaml`
   and record its SHA-256 from actual bytes, from the validator's target at the
   time of validation as well as discovery. Use `{name,path,sha256,source}` for
   `which`, using its actual `source` (`project`, `user` or `package`; omit
   unconfirmed sources). Use `{name,path,sha256,passed}` for `validate`, mapping
   `valid` and the observed command result. Normalize source/path pairs for the
   observed winner and `shadows` into `candidates` (absolute
   `<schema-name>/schema.yaml` targets for each entry); verify sources in the
   authorized collection context if native output is ambiguous. With a known
   root, each supplied winner or candidate is `project` exactly when its
   normalized path is `<root>/openspec/schemas/<schema-name>/schema.yaml`.
   This applies even when the other observation is missing. A checked absence
   of a project rules out `project`; omitting the root leaves the location
   unverified. A path outside the slot does not identify `user` versus
   `package`; use observed sources, not a guess from the directory name.
   Omit unknown candidate evidence; an explicit empty array means no source was found,
   which contradicts an observed winner. Expected cross-scope shadowing is
   distinct from duplicate source or path observations.
   A different status name, resolved source, path or digest means reconcile
   and recollect. Do not rerun against a different schema and call it equivalent.
4. For the Bridge bundle observe `{name,path,sha256}` again and record `version`
   from `VERSION`, `schema_version` (as a string) from `schema.yaml`, `review_pins`
   (`openspec`, `superpowers`) from `source-versions.json`, and `pin` from the
   independently matched complete tree/revision (40 or 64 lowercase hex).
   Compare the whole installed bundle against the reviewed immutable reference.
   A version string or review pin is not a byte check or an installed tool
   version. If any bundle identity, version, review pin or immutable pin is
   unknown, omit the whole `bundle` object (or set it to `null`). Do not send
   a partial object or invent a value. Schema validation can still be reported
   separately, but incomplete bundle provenance does not establish managed
   integration.

### Reproduce the query without an installation

From the source checkout, this fictional input exercises schema precedence and
validation correlation without querying the fixture paths. It does not describe
your machine. `decision: ok` means the query ran; inspect fields for successes,
unknowns, mismatches and blockers. Missing evidence never implies a pass.

```sh
./bin/bridge --format json <<'JSON'
{
  "version": 1, "operation": "doctor", "change": null, "scope": "diagnosis", "snapshot": null,
  "inputs": {"mode": "standalone", "installation": {
    "project_root": "/fixture/project", "explicit": null, "change": null,
    "project": "superpowers-bridge", "engine": "spec-driven", "status": null, "cli_version": "2.4.2",
    "which": {"name": "superpowers-bridge", "source": "user", "path": "/fixture/user/superpowers-bridge/schema.yaml",
              "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
    "validate": {"name": "superpowers-bridge", "path": "/fixture/user/superpowers-bridge/schema.yaml",
                 "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", "passed": true},
    "candidates": [{"source": "user", "path": "/fixture/user/superpowers-bridge/schema.yaml"}],
    "bundle": {"name": "superpowers-bridge", "path": "/fixture/user/superpowers-bridge/schema.yaml",
               "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
               "version": "2.2.0", "schema_version": "2", "pin": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
               "review_pins": {"openspec": "2.4.1", "superpowers": "v7.1.0"}}
  }}
}
JSON
```

Expect `installation.selection_source: project`, `schema_source: user`,
`schema_validation: pass`, `structural: unknown`, `integration: unavailable`,
`adapter_qualification: not-assessed`, and `execution_authorized: false`.
The equivalent native fixture calls `bridge.cli.dispatch(raw, handlers={"doctor":
handle_doctor})` with the distribution's `bridge.doctor.handle_doctor`. No custom
project command or permission field is accepted.

### Add planning observations

- **Standalone / import.** Set `mode` to `standalone` for a documentary source or
  `import` for a transfer not yet revalidated. Supply
  `artifacts: {owner, task_source, editable_sources}` with absolute paths for
  the canonical task index and all editable alternatives. A known owner and
  exactly one discovered editable index matching `task_source` are required
  for structural pass and planned coverage. Use the resolved guard
  `planning --change <dir> --require-skills --require-coverage` and add `--repo`
  when the contract needs it. Normalize `structure` with `task_source`,
  `snapshot` (guard `projection_snapshot.id`, also the request `snapshot`),
  `input_sha256` and `current_input_sha256`. Compute the same stable SHA-256
  aggregate of the exact checked files (ordered paths and bytes, including
  bound references) at validation and readback; reuse the same ordering for all
  comparisons. A moved directory or changed input requires a new snapshot.
  Use `marked`, `require_skills`, `require_coverage` from the successful
  invocation/receipt; record `task`, `skill`, `rule` as `pass`, `fail`, or
  `unknown` from observations (`rule: not-applicable` only if no rule is
  applicable), and `coverage` from its reported state. Only a current bound,
  successful planning receipt can establish `planned`; do not send `complete`
  from planning. Structural success alone
  never proves native integration. Import remains pending until transfer is
  separately authorized, progress and references reconciled, the old writable
  source retired and the destination rediscovered as a new managed binding.
- **Managed.** Set `mode: openspec-managed` and use `managed` instead of
  `artifacts`, keeping `installation` and `structure`. See the [normalized
  managed fixture](../../tests/test_doctor.py) for exact field shapes. `before`
  and `after` each contain a separate `observation_id`, `binding` (native root,
  change ID/directory, schema name and origin, bundle directory, version,
  schema version, immutable pin, owner, output paths and sole `task_index`),
  `editable_indexes`, and `reference` (independently approved path, versions and
  pin). Collect `listed_change_ids` with `openspec list --json`. Normalize `native`
  from live status: root, change path, schema, `apply_requires`, artifact ID to
  status, and `is_planning_complete`. The reference plan stage is the completed
  `plan` and all five prerequisites. `native_status.isPlanningComplete`
  preserves the native flag; `native_artifacts` separately returns the observed
  per-artifact statuses (for example, `"verify": "ready"`, if observed).
  Readiness is neither completion nor authorization.
- Bind both `strict` (`openspec validate <id> --strict`) and `bridge`
  (the marked planning command above) to their **own observed binding** and
  input digest. Include `validator` (`openspec-validate` or `bridge-planning`),
  `passed`, and the relevant strict or marked/require flags. Supply `plan` and
  `fresh_read` as independently collected `{input_sha256,snapshot,change_id,rules,holds}`;
  `rules` and `holds` are arrays of current IDs. Recollect after a changed path,
  reference, digest or hold. Planned coverage is not complete coverage.
  The requested change and both plan observations must identify the same
  unchanged managed binding and sole editable task index. Standalone artifacts
  cannot fill a managed binding gap. Missing native status or strict validation
  blocks integration even when the Bridge receipt remains structurally valid.
  Do not duplicate a single observation to stand in for fresh readback.

The diagnosis reports consistency of the supplied observations, never who
collected them or whether an adapter executed anything. Structural checks,
integration, coverage, and execution authorization are separate. Unknown
results stop the affected claim. Unsupported or malformed payloads return a
negative envelope with a field diagnostic.

## From planning to verification

Use the resolved [planning and coverage runbook](../../superpowers-bridge/README.md#planning-with-task-microcontracts).
New work uses `Bridge task contract: 2` in both `tasks.md` and `plan.md`;
`Bridge skill contract: 1` in the plan; and `Bridge rule contract: 1` only for
material rules. Trace all active requirements and native removal/rename deltas;
record ordered profiles, literal `Check`, and `Semantic review: independent`.
Retain one editable task index. Pass both `--require-skills --require-coverage`
for planning, projection, preflight, candidate and verify. Historical contracts
and their applicable flags are separate; never downgrade after failure.
Fresh authority and preflight are separate from planning; honor current owner
holds and reservations. After same-candidate independent review and proven
mandatory checks: first Verify, then retrospective, then Verify again against the
same candidate and verdict. Discovery, two matching receipts, or tool output
alone cannot attest invocation, independence, human acceptance or execution rights.

## Upgrade, rollback, recovery and removal

- Record a known-good set: executable path/version and manager, bundle tree
  identity and selection, host plugin version/config and generated OpenSpec skills.
  Back up affected config and artifact references only with specific prior
  approval for that backup and its destination. Upgrade components
  separately within their owner-approved scopes, preview generated changes
  (`openspec update --dry-run --json` where supported), and compare native
  resolution and validation afterward. `openspec update` refreshes skills,
  not the binary. Restart the actual host when required. Recheck destination
  registry pins and native invocation without assuming previous qualification.
- Wrong version or source: compare `status`, `which`, `validate`, bytes and
  shadows before changing anything. If upgrade fails, get specific prior
  approval for rollback. Use the original manager for executable/plugin pins
  and restore the approved whole bundle/settings from an authorized backup,
  not selected files from mixed releases.
  Repeat discovery, both validators when applicable, and owner hold confirmation.
  An unavailable check remains unverified. Do not force update, clear unrelated
  caches, create another editable plan, or switch the reference guard by name.
- To remove, identify all change and project references first. With separate
  authorization restore the previous selection or remove just the adopted
  setting, withdraw only the intended project/user bundle copy and verify the
  actual fallback. Keep active changes on their resolved bundle until migrated
  deliberately. If removing Superpowers or OpenSpec, use the same host/manager's
  documented uninstall or approved restoration of the plugin/config entry,
  restart where required, and confirm removal and unaffected components. The
  optional source CLI has no installed host state to clean up. Preserve change
  files, accepted specs, other plugins and settings. Retain backup copies only
  under their approved scope and retention terms.
