"""Grade normalized, independently collected adapter evidence without host I/O.

Only an embedding observer can establish provenance, actual effects and
authorization. Never construct observations from adapter claims or wire data
alone. A report describes evidence; it cannot authorize a new call.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from hashlib import sha256
from itertools import combinations
import json
import re
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from bridge.config import ConfigValue

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")

type LiveLevel = Literal[2, 3, 4, 5]
type Reason = Literal[
    "unobserved", "fixture-only", "incomplete-composition", "composition-drift",
    "delivery-only", "argument-drift", "controls-unproven", "veto-proven", "end-to-end-proven",
]


def _matches(pattern: re.Pattern[str], value: str | None) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _plain(value: ConfigValue) -> object:
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_plain(item) for item in value]
    return value


def policy_digest(
    effective: Mapping[str, ConfigValue] | None, *, required_inputs: frozenset[str],
    resolved_inputs: Mapping[str, str],
) -> str | None:
    """Fingerprint a resolved policy slice and every independently selected input.

    Select applicable effective config fields and required input names outside
    this function. No fallback to preferences, inferred inputs or host files.
    An empty inventory means a proven absence of split inputs, not discovery
    failure. Use None for a composition whose policy cannot be resolved.
    """
    if (effective is None or frozenset(resolved_inputs) != required_inputs
            or not all(_matches(_ID, name) and _matches(_DIGEST, digest)
                       for name, digest in resolved_inputs.items())):
        return None
    data = json.dumps([_plain(effective), dict(resolved_inputs)], ensure_ascii=True,
                      separators=(",", ":"), sort_keys=True)
    return sha256(b"bridge.adapter.policy.v1\0" + data.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Composition:
    """One row identity, with None for unknown identities, not an inferred default."""

    harness: str
    version: str | None
    backend_sha256: str | None
    binary_sha256: str | None
    plugin_sha256s: tuple[str, ...] | None
    adapter_revision: str | None
    operation: str
    capability: str
    policy_sha256: str | None
    root: str
    target: str


@dataclass(frozen=True)
class CallBinding:
    session: str
    root: str
    target: str
    call: str
    request_sha256: str


@dataclass(frozen=True)
class Delivery:
    """Confirmed context delivery, without a native tool event."""

    composition: Composition
    binding: CallBinding


@dataclass(frozen=True)
class Trial:
    """Observed correlation, disposition and effects for one actual call."""

    composition: Composition
    checked: CallBinding
    final: CallBinding | None
    result: CallBinding | None
    authorized: bool = False
    gate: Literal["abstain", "refuse"] | None = None
    native: Literal["accepted", "refused", "not-reached"] | None = None
    executor_entered: bool | None = None
    effect_count: int | None = None
    effect_verified: bool = False
    pre_effect_veto: bool | None = None
    end_to_end_verified: bool = False


@dataclass(frozen=True)
class Observation:
    """Trusted inputs from one observation window, not a deserialized receipt."""

    environment: Literal["live", "fixture"]
    before: Composition
    after: Composition
    delivery: Delivery | None = None
    event: Trial | None = None
    positive: Trial | None = None
    negative: Trial | None = None
    native_refusal: Trial | None = None
    end_to_end: Trial | None = None


@dataclass(frozen=True)
class Qualification:
    contract_level: int | None
    live_level: LiveLevel | None
    reason: Reason
    execution_authorized: Literal[False] = field(default=False, init=False)


def _complete(row: Composition) -> bool:
    return (
        all(_matches(_ID, value) for value in (
            row.harness, row.version, row.operation, row.capability, row.root, row.target,
        ))
        and _matches(_REVISION, row.adapter_revision)
        and all(_matches(_DIGEST, value) for value in (row.backend_sha256, row.binary_sha256, row.policy_sha256))
        and isinstance(row.plugin_sha256s, tuple)
        and all(_matches(_DIGEST, value) for value in row.plugin_sha256s)
    )


def _call_id(binding: CallBinding) -> tuple[str, str]:
    return binding.session, binding.call


def _bound(row: Composition, binding: CallBinding) -> bool:
    return (
        (binding.root, binding.target) == (row.root, row.target)
        and all(_matches(_ID, value) for value in (binding.session, binding.call))
        and _matches(_DIGEST, binding.request_sha256)
    )


def _correlated(row: Composition, trial: Trial | None) -> bool:
    if trial is None or trial.composition != row or trial.final is None:
        return False
    checked, final = trial.checked, trial.final
    return _bound(row, checked) and _bound(row, final) and _call_id(checked) == _call_id(final) and final == trial.result


def _refused(trial: Trial) -> bool:
    return trial.gate == "refuse" or trial.native == "refused" or trial.pre_effect_veto is True


def _execution_observed(trial: Trial) -> bool:
    effects = trial.effect_count
    return trial.executor_entered is True or (type(effects) is int and effects > 0)


def _outcomes_disagree(first: Trial, second: Trial) -> bool:
    # Assurance flags describe an observer's proof, not the call's outcome.
    return any(
        left is not None and right is not None and (type(left) is not type(right) or left != right)
        for left, right in (
            (first.gate, second.gate), (first.native, second.native),
            (first.executor_entered, second.executor_entered), (first.effect_count, second.effect_count),
            (first.pre_effect_veto, second.pre_effect_veto),
        )
    )


def _control(row: Composition, trial: Trial, *, kind: Literal["positive", "negative", "native"]) -> bool:
    effects = trial.effect_count
    if (not _correlated(row, trial) or trial.checked != trial.final or trial.authorized is not True
            or trial.effect_verified is not True or type(effects) is not int):
        return False
    no_observed_veto = trial.pre_effect_veto is None or trial.pre_effect_veto is False
    if kind == "positive":
        return (trial.gate == "abstain" and trial.native == "accepted"
                and trial.executor_entered is True and effects > 0 and no_observed_veto)
    if effects != 0 or trial.executor_entered is not False:
        return False
    if kind == "negative":
        return trial.gate == "refuse" and trial.native == "not-reached" and trial.pre_effect_veto is True
    return trial.gate == "abstain" and trial.native == "refused" and no_observed_veto


def qualify(
    current: Composition, *, contract_level: int | None = None, observed: Observation | None = None,
) -> Qualification:
    """Assess one freshly resolved row; never modify or reuse any other row."""
    if contract_level is not None and (type(contract_level) is not int or contract_level not in (0, 1, 2)):
        raise ValueError("invalid contract level")
    if not _complete(current):
        return Qualification(contract_level, None, "incomplete-composition")
    if observed is None or observed.environment not in ("live", "fixture"):
        return Qualification(contract_level, None, "unobserved")
    if observed.environment == "fixture":
        return Qualification(contract_level, None, "fixture-only")
    if observed.before != current or observed.after != current:
        return Qualification(contract_level, None, "composition-drift")

    event = observed.event
    if event is None or not _correlated(current, event):
        delivery = observed.delivery
        if delivery is not None and delivery.composition == current and _bound(current, delivery.binding):
            return Qualification(contract_level, 2, "delivery-only")
        return Qualification(contract_level, None, "unobserved")
    positive, negative, native, end = observed.positive, observed.negative, observed.native_refusal, observed.end_to_end
    trials = tuple(trial for trial in (event, positive, negative, native, end)
                   if trial is not None and _correlated(current, trial))
    same_call = tuple((first, second) for first, second in combinations(trials, 2)
                      if _call_id(first.checked) == _call_id(second.checked))
    if (any(trial.checked != trial.final for trial in trials)
            or any(first.checked != second.checked for first, second in same_call)):
        return Qualification(contract_level, 3, "argument-drift")

    if any(_refused(trial) and _execution_observed(trial) for trial in trials):
        return Qualification(contract_level, 3, "controls-unproven")
    disputed: set[tuple[str, str]] = set()
    for first, second in same_call:
        if _outcomes_disagree(first, second):
            disputed.add(_call_id(first.checked))
        elif (_refused(first) or _refused(second)) and (_execution_observed(first) or _execution_observed(second)):
            return Qualification(contract_level, 3, "controls-unproven")

    if (positive is None or negative is None or native is None
            or not _control(current, positive, kind="positive")
            or not _control(current, negative, kind="negative")
            or not _control(current, native, kind="native")):
        return Qualification(contract_level, 3, "controls-unproven")
    calls = {_call_id(trial.checked) for trial in (positive, negative, native)}
    if len(calls) != 3 or not calls.isdisjoint(disputed):
        return Qualification(contract_level, 3, "controls-unproven")
    if (end is not None and end.end_to_end_verified is True
            and _call_id(end.checked) not in calls and _call_id(end.checked) not in disputed
            and _control(current, end, kind="positive")):
        return Qualification(contract_level, 5, "end-to-end-proven")
    return Qualification(contract_level, 4, "veto-proven")
