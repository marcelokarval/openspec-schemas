<!-- Source: superpowers-bridge/templates/adopters/CLAUDE.md.fragment.md -->
## OpenSpec and Superpowers routing

Use the v2 bridge contract and map native skill names explicitly. Follow the
resolved bundle's [coverage and projection instructions](../../README.md#qualified-coverage-and-projection)
(or its equivalent installed README); a copied fragment alone is not the bundle.
For 2.1 require coverage and use a matching current preflight snapshot and
owner-confirmed holds. An absent or stale confirmation means no usable front;
never fall back to legacy after an error. The projection is advisory and grants
no authority. Before apply,
run `bridge_guard.py preflight` with explicit repository, base and change in an
authorized workspace, adding `--require-coverage` for 2.1. Apply the same flag
to `candidate` and `verify` for 2.1; legacy calls do not require it. In an
authorized workspace, missing artifacts STOP. Record RED/GREEN and independent
review against the candidate. Characterization task IDs are not owner identities
or write paths: check their independent exclusive claims. Only declared pure characterization may use
baseline and candidate passes of the identical test instead; never use it for
behavior changes or linked rule scenarios. Run `verify` after recording mandatory results.
Guard success is not proof of those results. Workspace creation, archive, PR,
push, merge and human acceptance are separate authorized actions, not automatic.
