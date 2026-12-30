# Guard and projection internals

## OVERVIEW
Score 18/34: source maintenance for Python modules sharing a Markdown grammar, task graph and evidence checks.

## WHERE TO LOOK
| Responsibility | Entry points |
|---|---|
| CLI dispatch and error translation | `bridge_guard.py`: `main`, `planning`, `run` |
| Markdown and graph model | `task_dag.py`: `decode_artifact`, `contract_lines`, `read_contract`, `derive_graph` |
| Eligibility and claims | `task_dag.py`: `project_front`, `path_prefixes` |
| Inventory declarations vs observed state | `candidate_coverage.py`: `parse_scope`, `inventory_fingerprint` |
| Material decisions and proof | `rule_contract.py`: `validate`, `Policy.evidence` |

## CONVENTIONS
- Keep sibling imports usable when scripts are invoked by path, not just as modules.
- Normalize BOM and line endings at the artifact boundary. Preserve source line numbers
  when filtering Markdown; examples and comments must not supply live contract fields.
- `read_contract` validates the marked plan, checklist, graph and producer/consumer bindings.
- `project` recomputes the requested phase. Bind both `--snapshot` and `--holds-for`
  to that receipt's ID. Distinguish stale snapshots from unconfirmed decisions.
- `project_front` propagates holds to descendants before choosing the front.
  Marked tasks reserve paths and resources. Prefix collisions count in either direction.
- Separate JSON diagnostics from ASCII/Mermaid renderings. Keep nonzero failure status.
- For `project`, `--repo` and `--base` are required for the preflight phase.
  Planning must also receive the containing repository for external rule references.
- Keep `--hold` repeatable. A snapshot with an unknown held ID is not a valid front.

## ANTI-PATTERNS
- Never convert a collision to a dependency or filter an already selected batch after a hold.
- Never substitute standalone `task_dag.py` output after a failed qualified projection.
- Do not turn an uncertain inventory into complete coverage or echo arbitrary artifact text in errors.
