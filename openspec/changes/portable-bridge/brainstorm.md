# Decision record · 2026-12-27

The maintainer approved the six-phase direction and requested specifications and a task list only. The clone-first decision supersedes the earlier idea of moving the library. No implementation, publication of this change or operational migration was granted. Start with the [proposal](proposal.md).

## Who owns the artifacts?

The original independent design under `docs/superpowers/` passed the Bridge's directory checks but OpenSpec could not list the change. Keeping it there would require a synthetic project to test native consumption. Keeping both copies would leave two places to record progress. The maintainer subsequently approved adopting the Bridge in this fork and migrating the eleven documents into one registered change. Only the [managed index](tasks.md) records progress. This decision changes planning ownership, not execution authority.

For this revision the author used the local `brainstorming` skill for the decision comparison above and `writing-plans` for contract refinement. This records the methods applied now, not a retrospective claim about the original session or a receipt for future executors.

## Why not another planner?

The 2.2 template already binds work to literal IDs, inputs, outputs, resources, acceptance and skills. A second planner keeping a second queue would force the operator to reconcile two histories. Keep the reasoning method of `mk-master-planner` 3.3 (including post-plan resizing), not its agent names, transport or UI. Let another harness independently consume the same decision and prove it understood the contrast.

## What should be small?

The default prompt, not the available library. A name-only catalog can fit a budget yet make selection worse. Compare the full-discovery baseline against role-specific discovery, including a correct no-skill outcome, wrong-language retrieval and total retry cost. Avoid embedding a particular catalog implementation, model supplier or workstation in the schema.

## What should be mandatory?

Protect material decisions and execution boundaries; do not turn an editorial correction into a full change. A readable prompt cannot veto an operation. A matching file hash cannot prove an invocation. A planning receipt cannot authorize a write. Preserve these distinctions across adapters and report weaker guarantees rather than inventing evidence.

## How does the library relocate?

The maintainer chose **publish first, clone second, replace the discovery directory last**. A local move would carry private state into the library; a symlink would keep the whole catalog discoverable and violate the existing resolver assumptions. Keep the old directory under the explicitly reserved name until a separate disposition decision. No destructive fallback.

## Delivery amendment · 2026-12-30

The maintainer approved Phase T after the compatibility exercise. Reading
only the task graph loses rule validation; a second Markdown parser would
drift. Export the validated plan, not an issue queue. Keep classification
and idempotent reconciliation in the consumer. A review without edits
needs an observed result, not invented failing tests. Conversely, empty
write paths do not turn a deployment into a review. Retain independent
operations proof and the discovery holds. This is local engineering, not
authorization to install, publish, dispatch or operate another project.
