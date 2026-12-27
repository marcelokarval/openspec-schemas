# Offline regression fixtures

## OVERVIEW
Score 18/34: black-box CLI tests share marked-plan builders, Git fixtures and typed result decoding.

## WHERE TO LOOK
| Regression | Start with |
|---|---|
| Markdown visibility, IDs, edges, reservations | `test_task_dag.py` → `TaskDagTest` |
| Candidate state, coverage, verification | `test_bridge_guard.py` → `GuardFixture`, `CoverageGuardTest`, `BridgeGuardTest` |
| Canonical rule references and policy tests | `test_business_rules.py` → `RuleTest` |
| CLI result shape | `test_bridge_guard.py` → `GuardResult`, `guard_result` |
| Exact local execution recipe and limits | `README.md` → Offline sandbox regression |

## CONVENTIONS
- Use `test_task_dag.microcontract()` with `MARKER` for marked plans.
  Its output ID is `output-{task}`. Supply `parents` and `needs` together.
- Reuse `GuardFixture` for Git-backed checks; keep all fixture changes in its temporary tree.
- `guard_result()` checks JSON object shape before typed assertions.
  Assert exit status and the specific diagnostic, not just that the command failed.
- `RuleTest` stages a local rule and a separate canonical source.
  Test the consuming requirement as well as the defining requirement.
- `RuleTest.planning()` deliberately omits a repository. Keep the standalone case
  distinct from references that need a containing Git root.
- Keep legacy acceptance and strict rejection as separate observations.
- For regressions involving changed inputs, vary one condition from a passing fixture.
  Distinguish rejection of the intended input from CLI argument errors or tracebacks.

## ANTI-PATTERNS
- Do not replace the sandbox recipe with the CI runner's bare discovery command.
- Do not point CLI fixtures at an installed Bridge instead of the checkout under test.
- Do not confuse fixture Git operations with permission to write to the checkout's history.
- Do not count test collection as execution or successful fixtures as live agent qualification.
