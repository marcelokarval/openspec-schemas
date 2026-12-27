# PROJECT KNOWLEDGE BASE

**Generated:** 2026-12-27T21:16:59Z

**Commit:** 1cee710 (reviewed base)

**Branch:** main

## OVERVIEW
This repository distributes self-contained OpenSpec schema bundles, not OpenSpec itself.
The current bridge combines YAML instructions, Markdown artifacts and advisory Python guards.

## STRUCTURE
```text
openspec-schemas/
├── superpowers-bridge/     # Distribution boundary; see AGENTS.md here and in scripts/
├── tests/                  # Offline regression harness; separate AGENTS.md
├── docs/superpowers/       # Design history, plans and retrospectives
├── docs/validation/        # Dated acceptance evidence and pilots, not runtime modules
├── .github/workflows/      # Pinned validation vs latest-upstream drift checks
└── CLAUDE.md               # Maintainer conventions and PR #970 constraints
```

## WHERE TO LOOK
| Task | Location | Notes |
|---|---|---|
| Scope a new bridge | `README.md`, `.github/workflows/validate-schemas.yml` | Add a sibling bundle and a `matrix.bridge` entry |
| Change workflow behavior | `superpowers-bridge/schema.yaml` | Reconcile instructions, templates, guard behavior and both bridge READMEs |
| Check compatibility claims | `superpowers-bridge/README.md` | Local candidate, not proof of external adoption |
| Review upstream drift | `.github/workflows/version-check.yml` | The reporting step needs writable Issues; distinguish it from schema failure |
| Check Python changes | `tests/README.md`, `pyrightconfig.json` | Strict scope covers scripts and tests |
| Trace a design decision | `docs/superpowers/` | Check dated specs and plans against the current bundle |

## CODE MAP
Refs count direct, unqualified AST calls in the tracked bridge scripts and tests at the reviewed base.
Script paths are relative to `superpowers-bridge/scripts/`.

| Symbol | Type | Location | Refs | Role |
|---|---|---|---:|---|
| `InventoryUncertain` | exception | `candidate_coverage.py` | 60 | Inconclusive inventory evidence |
| `contract_lines` | function | `task_dag.py` | 7 | Visible strict Markdown |
| `read_contract` | function | `task_dag.py` | 2 | Common marked-plan model |
| `project_front` | function | `task_dag.py` | 2 | Recompose eligible work |
| `microcontract` | function | `tests/test_task_dag.py` | 160 | Shared test-plan builder |

## CONVENTIONS
- English is canonical for READMEs and the roadmap; pair substantive changes with `zh-TW`.
  Keep language switches, `CLAUDE.md` in Traditional Chinese, templates and code comments in English.
- Use lowercase hyphenated bridge names. Keep directory, schema name and public index aligned.
- Distinguish `superpowers-bridge/VERSION` (bundle release), `superpowers-bridge/schema.yaml`
  (schema version) and `superpowers-bridge/source-versions.json` (source-review targets).
  A passing latest-version job is not a reason to refresh pins blindly.

## ANTI-PATTERNS (THIS PROJECT)
- Never put automatic Git staging or commits into schema instructions.
- Never drop a PRECHECK without a stronger replacement. Discovery is not invocation.
- Never treat artifact availability, a guard receipt or a proposed plan as authorization.
- Do not initialize a consumer project here to make a validation command resolve.

## UNIQUE STYLES
- Keep operator bindings and machine-specific paths out of portable templates.
- Preserve the local candidate qualification in both languages. Distinguish observed
  outcomes from declared evidence and human acceptance.

## COMMANDS
From the repository root, with the development checker already available:
```sh
basedpyright --version
basedpyright --project pyrightconfig.json --pythonpath /usr/bin/python3
```
Use the full sandbox invocation in [tests/README.md](tests/README.md) for regression.
Stop if namespace setup fails. From an authorized consumer resolving the intended bundle:
```sh
openspec schema validate superpowers-bridge
openspec schemas
```

## NOTES
CI validates a copied bundle. A recursive copy also carries the nested `AGENTS.md`
guides. They describe maintenance of the source, not a consumer's change workflow.
Treat working-tree experiments separately from the tracked branch and the installed bundle.
