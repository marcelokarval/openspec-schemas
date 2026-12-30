# When can a task in another change use this output?

On 2026-12-29 the maintainer requested a complete **new change** for the
portable approach discussed after the Karval Nexus investigation. Planning
only. I invoked the native `brainstorming` skill for Superpowers brainstorming
by loading and applying its decision exercise here. `openspec-propose` owns
the artifact sequence. This record distinguishes the direction requested from
the detailed rules proposed for review.

## What changed our understanding

In the `real-offr` checkout, the local `tools/coordination/global_dag.py`
query and `integration.json` joined eight plans. The read-only JSON run
observed 51 tasks, 72 internal edges, 35 mandatory and six unknown conditional
links, 229 conflicting pairs, 25 checked tasks and only S1.2 and S1.4 in the
first wave. A2.2 was checked but unusable. The sequence I1.4 → L1.1 → S1.7 →
M1.5 crosses four changes. Looking only at the second plan can miss the
producer that must precede it. These observations belong to that checkout,
not a checked-in fixture, release, permanent expected counts or native run.
The pilot and its `project-global-dag` change were untracked at inspection;
the recorded tests were not rerun as part of the query.

The [single-change contract](../portable-bridge/specs/bridge-planning/spec.md)
already separates a dependency from contention. The [packet handler](../../../bridge/projection.py)
requires a matching output, reference and digest, yet correctly calls its
own result structural. The [OmO binding](../../../docs/bridge/omo.md) is an
offline candidate. The observed native selector compares paths and resources
within an explicitly bound graph. None of these observations grants execution.

## Decisions to put to review

| Question | Proposed answer and contrasting outcome | Responsible source |
| --- | --- | --- |
| Where does integration belong? | Use one optional portable composition over registered plans. Product SQL rules stay in the project map; another project needs no SQL convention. A standalone bundle still works without the portable layer. | Bridge maintainer; pilot vs [distribution boundaries](../../../docs/bridge/guide.md) |
| Is a needed output available? | Only verified acceptance at the bound producer can satisfy a live dependency. A checked but suspended output holds consumers. A proven exclusion removes only the conditional need; missing proof does not. | Project decision and acceptance owners; A2.2 and packet contract |
| Should a hold stop everybody? | A known local hold follows active dependency edges. An unresolvable participant, stale capture or failed required guard invalidates the composition, not just one display row. | Project owner and Bridge maintainer; per-change guard semantics |
| Can two consumers run together? | Declared reads may coexist. A write overlap or shared exclusive resource separates waves without creating precedence. A coarser native reservation still wins. | Native host owner; pilot conflict types vs native selector |
| Who can act? | A projection informs a host. A grant, reservations and independent checks are still native; a packet alone never creates a worker. | Operator and host owner; existing adapter limits |

Keeping a private script per project would preserve local flexibility but
duplicate acceptance logic. Embedding composition only in OmO would lose the
other consumers. The proposed middle path generalizes the query, not the
executor. Do not copy product plans, scripts, host settings or credentials.
The detailed protocol, tests and release criteria below remain proposals;
neither a 2.3.0 release nor changes to another checkout were requested.
