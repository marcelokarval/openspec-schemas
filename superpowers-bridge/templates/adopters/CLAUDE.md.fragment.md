<!-- Source: superpowers-bridge/templates/adopters/CLAUDE.md.fragment.md -->
## OpenSpec and Superpowers routing

Map native skill names explicitly and record actual invocation. Follow the
resolved bundle's [coverage and projection instructions](../../README.md#qualified-coverage-and-projection)
(or its equivalent installed README); a copied fragment alone is not the bundle.
For a new plan use visible `Bridge task contract: 2` in both `tasks.md` and
`plan.md`, `Bridge skill contract: 1` in the plan, and `Bridge rule contract: 1`
only for material rules. Use the plan template's traces, ordered profiles,
literal checks and independent semantic review. Pass `--require-skills` and
`--require-coverage` to planning, projection, preflight, candidate and verify.
Use a matching current preflight snapshot and
owner-confirmed holds. An absent or stale confirmation means no usable front;
never fall back to legacy after an error. The projection is advisory and grants
no authority. Before apply,
run `bridge_guard.py preflight` with explicit repository, base and change in an
authorized workspace. Historical plans keep their resolved contract and
applicable flags; unmarked legacy projections are diagnostic only. In an
authorized workspace, missing artifacts STOP. Record RED/GREEN and independent
review against the candidate. Characterization task IDs are not owner identities
or write paths: check their independent exclusive claims. Only declared pure characterization may use
baseline and candidate passes of the identical test instead; never use it for
behavior changes or linked rule scenarios. After recording mandatory results,
run Verify, write the retrospective, then verify the same candidate and verdict
again. Guard success is not independent proof or human acceptance. Workspace creation, archive, PR,
push, merge and human acceptance are separate authorized actions, not automatic.
