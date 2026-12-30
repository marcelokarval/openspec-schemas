"""AGY 1.6.3 contract boundary, not a native hook or a permission source."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
import re
from typing import Literal, cast

from bridge.cli import dispatch
from bridge.qualification import CallBinding, Composition

query = dispatch

_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")

type GateRefusal = Literal[
    "policy-blocked", "identity-unbound", "gate-unavailable", "route-unqualified", "binding-drift",
]
_REFUSALS: tuple[GateRefusal, ...] = (
    "policy-blocked", "identity-unbound", "gate-unavailable", "route-unqualified", "binding-drift",
)


@dataclass(frozen=True)
class WriteCheck:
    """Local assessment only; not a gate-result, veto, or readiness receipt."""

    decision: Literal["abstain", "refuse"]
    reason: Literal["no-objection"] | GateRefusal
    live_level: None = field(default=None, init=False)
    controlled_write_ready: Literal[False] = field(default=False, init=False)
    execution_authorized: Literal[False] = field(default=False, init=False)


def _matches(rule: re.Pattern[str], value: object) -> bool:
    return isinstance(value, str) and rule.fullmatch(value) is not None


def _base(row: Composition, call: CallBinding) -> dict[str, object] | None:
    # Check the independently obtained tuple, not one reconstructed from the
    # callback, gate reply, session export or a previously admitted request.
    plugins = row.plugin_sha256s
    if (
        not all(_matches(_IDENTIFIER, value) for value in (
            row.harness, row.version, row.operation, row.capability, row.root, row.target,
            call.session, call.call,
        ))
        or (call.root, call.target) != (row.root, row.target)
        or not _matches(_REVISION, row.adapter_revision)
        or not all(_matches(_SHA256, value) for value in (
            row.backend_sha256, row.binary_sha256, row.policy_sha256, call.request_sha256,
        ))
        or not isinstance(plugins, tuple)
        or not all(_matches(_SHA256, value) for value in plugins)
    ):
        return None
    composition = cast(dict[str, object], asdict(row))
    composition["plugin_sha256s"] = list(plugins)
    return {"version": 1, "composition": composition, "binding": asdict(call)}


def _file_route(row: Composition) -> bool:
    # Portable route label for the fixture; not a native registration name.
    return (
        (row.harness, row.version, row.capability) == ("agy", "1.6.3", "local-pretool")
        and row.operation in ("edit_file", "write_file")
    )


def _event_matches(
    base: Mapping[str, object], phase: str, event: Mapping[str, object] | None,
) -> bool:
    return (
        event is not None and type(event.get("version")) is int
        and event == {**base, "kind": "native-event", "phase": phase}
    )


def check_write(
    row: Composition, call: CallBinding | None, *,
    checked: Mapping[str, object] | None = None, gate_result: Mapping[str, object] | None = None,
) -> WriteCheck:
    """Compare normalized records supplied by a trusted embedding, without I/O.

    This is a pure contract seam: matching records do not establish provenance,
    callback coverage, a native decision, or a pre-effect veto. Without an
    independently observed callback, hold the governed path locally.
    """
    base = None if call is None else _base(row, call)
    if base is None:
        return WriteCheck("refuse", "identity-unbound")
    if not _file_route(row) or not _event_matches(base, "checked", checked):
        return WriteCheck("refuse", "route-unqualified")
    if (
        gate_result is None or type(gate_result.get("version")) is not int
        or gate_result.get("version") != 1 or gate_result.get("kind") != "gate-result"
        or set(gate_result) != base.keys() | {"kind", "decision", "reason"}
    ):
        return WriteCheck("refuse", "gate-unavailable")
    if any(gate_result[key] != value for key, value in base.items()):
        return WriteCheck("refuse", "binding-drift")
    decision, reason = gate_result["decision"], gate_result["reason"]
    if decision == "abstain" and reason == "no-objection":
        return WriteCheck("abstain", "no-objection")
    if decision == "refuse" and isinstance(reason, str) and reason in _REFUSALS:
        return WriteCheck("refuse", reason)
    return WriteCheck("refuse", "gate-unavailable")


def correlate_result(
    row: Composition, call: CallBinding, *,
    checked: Mapping[str, object] | None, final: Mapping[str, object] | None, result: Mapping[str, object] | None,
) -> CallBinding | None:
    """Return the binding only if all three normalized records match exactly.

    The observer is responsible for source, phase order and actual effects.
    A match is not a native result, proof of success, or permission to act.
    """
    base = _base(row, call)
    if (
        base is not None and _file_route(row)
        and _event_matches(base, "checked", checked)
        and _event_matches(base, "final", final)
        and _event_matches(base, "result", result)
    ):
        return call
    return None
