---
name: bridge-planning
description: Use when authoring, resuming, amending, revalidating, or handing off a Bridge plan, especially when artifact ownership, import, or native planning status is uncertain.
---

# Bridge Planning

Keep one authoritative artifact source and one progress index. Planning qualifies a handoff, not execution. Follow the resolved schema and templates; no particular planner, UI, or harness is required.

## Gate predicates

Check these results in order; they are predicates, not mandatory model calls or artifact graph edges.

| Gates | Required results |
| --- | --- |
| G00–G05 | G00 mandate; G01 route and operation qualified with `using-bridge`; G02 authoritative context and artifact identity; G03 unknowns with owners; G04 acceptance contrasts, including meaningful boundaries; G05 decisions and unresolved holds. |
| G06–G12 | G06 brainstorm; G07 proposal; G08 design; G09 specs; G10 two-way rule/scenario coverage; G11 sole task index; G12 task microcontracts. |
| G13–G17 | G13 resize **after drafting** into independently reviewable outcomes, keeping supporting steps with their outcome; G14 check DAG inputs, dependencies and resource contention; G15 select trusted skills by role; G16 resolve role profiles; G17 check host compatibility. |
| G18–G21 | G18 identity and structural checks; G19 semantic checks against the decisions and contrasts; G20 independent review; G21 a clean reader recovers the literal change and task IDs, decisions, rules, holds, and proof requirements from the bound sources without chat. |

The artifact graph is separate: brainstorm feeds proposal and design; proposal feeds specs; design and specs feed tasks; tasks feeds plan. Graph availability of `verify` or `retrospective` is not post-implementation evidence.

Keep progress in `tasks.md` and one microcontract under each matching literal ID in `plan.md`. Use the resolved template's task and skill contract markers, candidate coverage, and rule marker for material rules. Each task names outcome, owner/resolver, exact inputs and `Produces`, `Depends on` and an exact `Needs` output per edge, write paths, exclusions, shared resources, role profiles and skills, linked scenarios, acceptance tests, proof and stop/resume conditions. Plan test-first proofs for behavior contrasts. Resize without renumbering existing work or losing proven progress; assign new IDs to new work, repair links, and invalidate affected evidence. A declared skill is not observed invocation.

## Ownership before authoring and at handoff

| Mode | Before authoring or transfer | At handoff |
| --- | --- | --- |
| `openspec-managed` | Required for project changes. Use native discovery to bind the actual root, change ID and path, effective schema and origin, independently pinned reference bundle path and versions, owner, output paths, and one editable task index. | Rediscover and compare every binding. Require native listing and the artifact-stage check, both validations on the same bound files, and G19–G21. A missing or different binding, swapped validator, or competing index blocks handoff; reconcile and recheck rather than falling back. |
| `standalone` | Require an explicit, permitted documentary scope, named owner, one source, and no OpenSpec root. | Recheck the same source, owner and sole editability; report structure only. No initialization, native lifecycle claim, or Apply eligibility. |
| `import` | Identify and freeze the existing source and owner. Compare literal IDs and progress with the proposed destination. Require permission and a resolved managed destination before transfer; stop on a conflict rather than overwriting it. | Remain pending until the links reconcile, IDs and progress match, and only the registered destination is editable. Establish a new managed binding and run both validations there. Recompute the snapshot, reconfirm holds against it, and complete managed handoff checks. Import never grants execution. |

When resuming or handing off, name any missing required artifact and hold the work that depends on it. Recover it from the canonical source; a directory or transcript cannot establish ownership or replace it.

## Managed validation and handoff report

Keep **native status**, **artifact stage**, **planning handoff**, and **execution authority** separate:

1. **Native status and artifact stage.** Verify OpenSpec lists the bound change. Read native status for its resolved path and schema. For the Bridge reference stage, require `applyRequires: [plan]` and `done` for `brainstorm`, `proposal`, `design`, `specs`, `tasks`, and `plan`. Preserve the native status as reported: `isPlanningComplete: false` does not fail this stage if the six artifacts are done. Missing or non-done prerequisites fail it. Report `verify` and `retrospective` as observed; do not create evidence to change their state.
2. **Structural qualification.** On those exact files, run `openspec validate "$change_id" --strict` from the resolved project and `python3 -B "$bundle/scripts/bridge_guard.py" planning --change "$change_dir" --require-skills --require-coverage` using the bound reference bundle. Supply the correct `--repo` and other inputs when the resolved bundle requires them. Both checks must pass; native strict validation is not the marked Bridge planning check.
3. **Planning handoff.** Record the fresh planning snapshot. Have the decision owner confirm applicable holds for that exact change, phase, and snapshot, including an explicitly empty set when appropriate. Missing or stale confirmation yields no usable front. For multitask work project the DAG and next front from the same snapshot and holds, distinguishing dependencies, collisions, and reservations. Report the G19 semantic verdict, G20 independent review, and G21 clean-reader result separately from the structural checks.
4. **Execution authority.** Stop planning at G21. Apply requires a separate current execution grant and a fresh G22 preflight; a green stage, import, projection, or planning receipt supplies neither.
