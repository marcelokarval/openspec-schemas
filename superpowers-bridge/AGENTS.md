# Bridge bundle

## OVERVIEW
Score 19/34: source maintenance for the self-contained schema, templates and guard contract.

## WHERE TO LOOK
| Question | Source |
|---|---|
| Which artifact unlocks which? | `schema.yaml` → `artifacts[].requires`, `apply.requires` |
| What does a consuming change contain? | `templates/` → eight artifact templates |
| What goes into adopter guidance? | `templates/adopters/` → bilingual fragments, not artifacts |
| What constitutes a qualified check? | `README.md` → Preflight and verification |
| What syntax is actually accepted? | `scripts/AGENTS.md` → parser and CLI ownership |

## CONVENTIONS
- `brainstorm` feeds both `proposal` and `design`. Only `proposal` feeds `specs`.
- `tasks` joins `specs` and `design`; `plan` depends on `tasks`. Apply tracks `tasks.md`.
- Use `specs/<capability>/spec.md` for each capability, despite the wider schema glob.
- Keep `tasks.md` the sole progress index. Link each numeric ID to one `## Task X.Y` heading.
- In `templates/plan.md`, the task contract marker is a visible line for new plans.
  The rule marker is commented out until the change has a material rule.
- Keep one `Needs: ID => output-id` per dependency, matching the producer's exact `Produces`.
- Record the actual skill mapping and invocation, not a list of discovered names.
- For material decisions, expose the decision, contrasting scenarios and stable IDs in specs.
  Link each pair in the plan; record `policy_test` evidence in the matching task at verification.
- Quote shell paths. Use the resolved bundle's guard and documentation together.
- For 2.1 use `--require-coverage` and declare `Candidate coverage` in the plan.
  Preserve the distinction between older marked plans and unmarked legacy plans.

## ANTI-PATTERNS
- Do not add a parallel task tracker or treat sample coverage JSON as an observed inventory.
- Do not treat `verify` becoming available after `plan` as proof that implementation ran.
- Do not freeze a covered retrospective without planning its exclusion and disposition.
- Do not write the retrospective before successful verification. Verify again afterwards
  against the same candidate and verdict; stop on drift.
