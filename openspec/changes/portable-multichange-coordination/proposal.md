## Why

A task can be first in its own OpenSpec change and still need an accepted
output from another. In the Karval Nexus pilot four migrations spanned four
plans. Independent projections could miss the order, and a checked task did
not guarantee usable evidence. Project maintainers and native hosts need one
explanation of what is blocked, what can coexist and what must be rechecked
before handoff, without a second progress index or execution engine.

## What Changes

- From isolated views or a project-specific script to an opt-in composition
  of explicitly named changes in one checkout. Preserve every local ID,
  rule, skill, output and reservation. Keep product decisions in a local map.
- From a sequence of independent observations to a bounded, revalidated
  snapshot. Distinguish structural eligibility, accepted evidence, contention
  and hypothetical waves. Explain why a checked producer may still block work.
- Add portable `global-planning`, `global-project`, `global-preflight` and
  `global-audit` queries. Keep old single-change requests and standalone
  bundle behavior unchanged. The host still owns every operational decision.
- Qualify the OmO handoff and contrast the other adapters, then test against
  the original pilot and an unrelated consumer before claiming portability.

## Capabilities

### New Capabilities

- `bridge-multichange-graph`: [participants, capture and dependencies](specs/bridge-multichange-graph/spec.md).
- `bridge-multichange-projection`: [acceptance, contention and views](specs/bridge-multichange-projection/spec.md).
- `bridge-multichange-handoff`: [queries, preflight and host boundaries](specs/bridge-multichange-handoff/spec.md).
- `bridge-multichange-adoption`: [pilot comparison and distribution checks](specs/bridge-multichange-adoption/spec.md).

### Modified Capabilities

None. The six [Portable Bridge deltas](../portable-bridge/proposal.md) are
not archived baseline specs. Consume their qualified interfaces; do not
rewrite that change or rely on its unfinished workstation migration.

## Impact

Future work adds optional Python query modules, schemas, host translation,
tests and bilingual operating guidance in this repository. No new runtime
dependency, global install, product migration, VM write, live dispatch,
version bump or release is part of planning. Cross-project observation needs
separately available authority and evidence. See the [decision record](brainstorm.md),
[design and gates](design.md), [sole checklist](tasks.md) and [task contracts](plan.md).
