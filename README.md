# openspec-schemas

[English](./README.md) · [繁體中文](./README.zh-TW.md)

Community-contributed [OpenSpec](https://github.com/Fission-AI/OpenSpec) schemas. Each schema is a self-contained bundle that you copy into your project's `openspec/schemas/` directory and select per-change with `--schema <name>`.

## Bridges in this repository

| Bridge | Purpose | Status |
|--------|---------|--------|
| [`superpowers-bridge`](./superpowers-bridge/) | Bridges OpenSpec artifacts with [Superpowers](https://github.com/obra/superpowers) planning, TDD and review, including an evidence-first retrospective. | v2 local candidate; compatibility unverified |

## Why a separate repository?

[OpenSpec PR #970](https://github.com/Fission-AI/OpenSpec/pull/970) originally proposed `sdd-plus-superpowers` as a built-in schema. After maintainer review, the integration moved to a community repository — same pattern as [github/spec-kit's community extension catalog](https://speckit-community.github.io/extensions/), which keeps third-party tool integrations out of core.

Benefits:
- OpenSpec core does not take on Superpowers' release cadence
- Bridge can iterate independently
- Other community schemas can join this repository as siblings

## Install

Start with the [installation, diagnosis, and recovery guide](./docs/bridge/guide.md).
Choose the [self-contained OpenSpec bundle](./superpowers-bridge/README.md#standalone-bundle)
without the portable CLI, or add the repository's optional read-only CLI for
diagnostics. The [coverage and projection runbook](./superpowers-bridge/README.md#qualified-coverage-and-projection)
explains new and historical plan contracts. This local candidate is not a release
or proof of external-consumer adoption, adapter qualification, or compatibility.
Installation requires separate authorization.

## Developing the Bridge with OpenSpec

This fork produces the bundle in `superpowers-bridge/` and consumes a separately
identified reference release for its own [OpenSpec project](./openspec/config.yaml).
For [portable-bridge](./openspec/changes/portable-bridge/proposal.md), check
`openspec status --change portable-bridge --json` and `openspec schema which superpowers-bridge`
against the [recorded reference](./openspec/changes/portable-bridge/design.md).
Do not substitute the candidate guard from the working tree.

The change owns its proposed deltas, `tasks.md` and `plan.md`. `openspec/specs/`
is for accepted baseline specifications, not pending deltas. `docs/superpowers/`
retains historical and independent designs, never a second editable plan for this change.
Artifact availability does not authorize execution.

## Development checks

See [strict Python typing and offline regression](./tests/README.md).

## Roadmap

See [`docs/roadmap.md`](./docs/roadmap.md) for what's planned.

## License

MIT — see [LICENSE](./LICENSE).
