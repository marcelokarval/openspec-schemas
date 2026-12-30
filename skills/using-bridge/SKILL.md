---
name: using-bridge
description: Use when a coding harness proposes a route for a new or existing request, especially when the route label conflicts with the mandate, the edit's effect, or the state of a registered change.
---

# Using Bridge

The harness interprets intent; the Bridge checks the route against the actual mandate and project policy. A route label is a hint, not authorization to write, initialize a project, or execute a plan.

## Route report

For each request, report **ROUTE / OPERATION / immediate action and acceptance / rationale**. Use the literal tokens below. `NONE` means no planner operation; it is not a mode.

| Route | Operation | Use when | Immediate action and acceptance |
| --- | --- | --- | --- |
| `ANSWER` | `NONE` | Factual question | Answer without edits. |
| `ANALYZE` | `ANALYZE` | Diagnosis or inspection of an existing change | Investigate and report without edits. |
| `DIRECT` | `NONE` | Editorial correction with no behavior change or policy requiring planning | Make only the authorized correction; verify it in context. No project setup. |
| `FOCUSED` | `NONE` | New, isolated, reversible, low-risk behavior fix | Use a scoped test-first contract; prove the failing contrast and fix. |
| `FULL` | `CREATE` | New change with a material business effect, uncertainty, risk, hard-to-reverse consequences, dependencies, or a policy requiring planning | Plan acceptance contrasts, resolve decisions with their owners, and stop at the G21 planning handoff. |
| `RESUME` | `CONTINUE` or `UPDATE` | Continue or amend an existing change, respectively | Read its canonical artifacts; preserve literal IDs and proven progress. For `UPDATE`, invalidate affected evidence. Report missing inputs and hold the affected work. |
| `REVALIDATE` | `REVALIDATE` | Recheck an existing change | Recheck the canonical inputs and evidence; report results without editing. |

## Contrasts that change the action

- A one-line inclusive payment limit changes eligibility, so line count and a `DIRECT` badge are not evidence of editorial scope. For example, with a proposed `<=150` limit in whole units: **`FULL / CREATE`**; plan **150 eligible, 151 ineligible**; resolve any uncertainty about who owns the rule, and stop at **G21**, without patching on a planning mandate.
- A missing canonical plan does not turn a continuation into a new change. Keep **`RESUME / CONTINUE`**, name the missing input, and wait for recovery; chat is not a substitute for artifacts or proven progress.
- For `FULL` or `RESUME` planning, use `bridge-planning`. An accepted G21 handoff is still planning; entering Apply requires a separate current execution grant and fresh G22 preflight.
