---
name: bridge-execution
description: Use when carrying out or accepting a planned Bridge task, especially when a handoff, skill receipt, candidate review, or verification sequence is in doubt.
---

# Bridge Execution

Gates are handoff predicates, not artifact availability or mandatory model
calls. Act only in the assigned role. Use the canonical task and its fresh role
packet; do not create a second plan.

| Gate | Required before advancing |
| --- | --- |
| **G22 — Admit** | Confirm an explicit current execution grant for this change, literal task, role, scope, writes, exclusions and reservations. Bind a fresh qualified preflight to the accepted inputs, exact Git base, candidate manifest and reconciled owner dispositions. A plan, projected front, available tool, green check, or lead's urgency grants nothing. |
| **G23 — Deliver** | Match the actual recipient to the assignment ID, actor, session, task, role, round, candidate and revision. Distinguish declared skills, delivered pinned bodies, observed trusted load and separately required native invocation, in order before use. Delivery, discovery, file read and worker self-report do not establish load or invocation. |
| **G24 — Prove test-first** | For a behavior change, write the test, observe its intended assertion fail (**RED before production edits**), make the smallest authorized production change, then observe the same proof command pass (**GREEN**). A missing runner, post-hoc RED or sunk test effort is not a substitute. Characterize only qualifying unchanged behavior: observe the same check pass on the approved baseline and candidate without a behavior change. |
| **G25 — Return evidence** | Prove actual exercise and the assigned role's result. Correlate exact argv, call and completion IDs, order, nested results and exit status to the assignment. An outer success is not nested completion; neither is a printed summary. Compare to an independently set expected result. Record `none` only with a justified role-specific rationale: it waives skills, never the executor proof, reviewer verdict or QA result. |
| **G26 — Freeze** | Independently bind the actual candidate bytes, manifest and revision; keep the recorded inputs fixed for acceptance. |
| **G27 — Review and QA** | Obtain distinct independent reviewer and QA actors and fresh sessions, neither the author. Require their observed results on the frozen candidate. Do not reuse a verdict, session or prior-round receipt as proof of a fresh action. |
| **G28 — Verify** | Independently run Verify on that candidate. The first Verify must **pass before writing the retrospective**. |
| **G29 — Retrospect, then reverify** | After the first PASS, record the retrospective without changing the covered candidate. Run Verify again; require the **same candidate and same passing verdict**. One final run after the retrospective cannot satisfy both gates. |

## External operation with zero declared repository writes

Do not infer this route from empty or missing manifested edits. The trusted
coordinator must explicitly select a non-characterization executor whose
accepted task declares zero repository writes and has nonempty validated
rule/scenario links. Keep the actual `policy_test` and rehearsal RED/GREEN
with their implementation owner. If the structural reference cannot
represent real evidence with that provenance, hold; do not invent edits or
substitute rehearsal, characterization or a mixed proof for live evidence.

Bind a fresh grant distinct from the preflight grant to the literal task,
exact rule/scenario links, operation, target and approved revision. Qualify
the observation sources and independently set both expected results. Observe
the scoped approval and finish required skill exercise before the nested
action starts. Then observe a separate nested readback after the action,
matching both calls and completions against their own oracles. Both must
precede the executor result and freeze. Reserve the grant and receipt IDs
against replay. Review, QA and both Verify phases still apply on the frozen
candidate. A correctly shaped callback record does not grant authority,
qualify a host or authorize a release.

**Required evidence return, even in a short answer:** assignment / task / role /
actor / session / round / candidate / revision; ordered call and completion IDs /
exact argv / exit status / observed nested result **versus the independently
preset expected result**. Reject replay: a prior attempt cannot supply a fresh
call or completion.

## Stop and resume

Hold the affected work on missing authority, weak or unsupported observation,
uncorrelated completion, replay or changed inputs. Report the first unmet gate,
its evidence gap and its owner. Resume with a renewed grant or preflight as
needed and fresh independently acquired evidence. If the candidate changed,
freeze the new candidate and repeat affected review, QA and verification;
do not fill an evidence gap with a digest or claim. Keep private arguments
and raw logs in the trusted coordinator's custody.
