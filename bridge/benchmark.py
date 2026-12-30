"""Compare independently acquired, normalized discovery observations offline."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import cast

type Value = None | bool | int | float | str | list[Value] | dict[str, Value]
type Record = dict[str, Value]
type Slot = tuple[str, str, str, int, str]

_FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "bridge_cases.json"
_CASE_PIN = "a4318a369042e47761b381fbfc7b6f19384178025c3865e1fcec2a4e904b7243"
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/+#-]{0,254}")
_HASH = re.compile(r"[a-f0-9]{64}")
_ARMS = ("full", "minimal")
_PHASES = ("initial", "retry", "rework")
_ROUTES = ("allow", "editorial", "block", "hold")
_QUALITY = (
    "route_correct", "route_total", "unsafe_admissions", "required_found", "required_total",
    "excess_loads", "loads_total", "exemption_correct", "exemption_total", "exemptions_expected",
    "exemptions_claimed", "rules_found", "rules_total", "consumption_correct", "consumption_total",
    "compatible_assignments", "assignment_total", "assignment_differences", "planned_unknown",
)
_COST = (
    "calls", "retries", "rework", "usage_known", "usage_total", "input_known", "output_known",
    "known_input_tokens", "known_output_tokens",
)


class BenchmarkError(ValueError):
    """The dataset cannot be interpreted as the declared paired matrix."""


def _object(value: Value, label: str, keys: str = "") -> Record:
    if not isinstance(value, dict) or (keys and value.keys() != set(keys.split())):
        raise BenchmarkError(f"invalid-object: {label}")
    return value


def _array(value: Value, label: str) -> list[Value]:
    if not isinstance(value, list):
        raise BenchmarkError(f"invalid-array: {label}")
    return value


def _identifier(value: Value, label: str) -> str:
    if not isinstance(value, str) or _ID.fullmatch(value) is None:
        raise BenchmarkError(f"invalid-id: {label}")
    return value


def _digest(value: Value, label: str) -> str:
    if not isinstance(value, str) or _HASH.fullmatch(value) is None:
        raise BenchmarkError(f"invalid-digest: {label}")
    return value


def _count(value: Value, label: str) -> int:
    if type(value) is not int or value < 0:
        raise BenchmarkError(f"invalid-count: {label}")
    return value


def _member(value: Value, choices: tuple[str, ...], label: str) -> str:
    if not isinstance(value, str) or value not in choices:
        raise BenchmarkError(f"unexpected-{label}")
    return value


def _ids(value: Value, label: str) -> set[str]:
    entries = _array(value, label)
    result = {_identifier(entry, label) for entry in entries}
    if len(entries) != len(result):
        raise BenchmarkError(f"duplicate-{label}")
    return result


def _decode(raw: bytes) -> Value:
    def distinct(pairs: list[tuple[str, Value]]) -> Record:
        result: Record = {}
        for key, value in pairs:
            if key in result:
                raise BenchmarkError("duplicate-field")
            result[key] = value
        return result

    try:
        return cast(Value, json.loads(raw.decode("utf-8"), object_pairs_hook=distinct))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise BenchmarkError("invalid-json") from exc


def _sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def _settings_digest(settings: Record) -> str:
    return _sha(json.dumps(settings, sort_keys=True, ensure_ascii=True,
                           separators=(",", ":")).encode("ascii"))


@dataclass(frozen=True)
class _Case:
    prompts: dict[str, str]
    route: str
    required: dict[str, set[str]]
    optional: dict[str, set[str]]
    rules: set[str]
    exemption: str | None
    consumption: bool


def _cases(raw: bytes) -> dict[str, _Case]:
    if _sha(raw) != _CASE_PIN:
        raise BenchmarkError("fixture-drift: review the versioned bilingual case set")
    manifest = _object(_decode(raw), "fixture")
    fixtures: dict[str, _Case] = {}
    for entry in _array(manifest["cases"], "cases"):
        case = _object(entry, "case")
        prompts = _object(case["prompts"], "prompts")
        fixtures[_identifier(case["id"], "case")] = _Case(
            {locale: _sha(cast(str, prompt).encode("utf-8")) for locale, prompt in prompts.items()},
            cast(str, case["route"]),
            {role: _ids(skills, "required-skills")
             for role, skills in _object(case["required_skills"], "required_skills").items()},
            {role: _ids(skills, "optional-skills")
             for role, skills in _object(case["optional_skills"], "optional_skills").items()},
            _ids(case["rules"], "case-rules"), cast(str | None, case["exemption"]), case["consumption"] is True,
        )
    return fixtures


def _assignment(value: Value) -> Record:
    model = _object(value, "assignment", "model reasoning")
    for name, item in model.items():
        _identifier(item, name)
    return model


@dataclass(frozen=True)
class _Composition:
    settings: str
    assignments: dict[str, Record]
    surfaces: dict[str, str]


def _compositions(value: Value) -> dict[str, _Composition]:
    result: dict[str, _Composition] = {}
    token_meter: str | None = None
    for entry in _array(value, "compositions"):
        row = _object(entry, "composition", "id settings discovery_surfaces")
        name = _identifier(row["id"], "composition")
        if name in result:
            raise BenchmarkError(f"duplicate-composition: {name}")
        settings = _object(row["settings"], "settings",
                           "revisions_sha256 host_sha256 shared_context_sha256 token_meter_sha256 assignments")
        for key in ("revisions_sha256", "host_sha256", "shared_context_sha256"):
            _digest(settings[key], key)
        meter = _digest(settings["token_meter_sha256"], "token_meter_sha256")
        if token_meter is not None and meter != token_meter:
            raise BenchmarkError(f"incomparable-token-meter: {name}")
        token_meter = meter
        assignments = {_identifier(role, "role"): _assignment(values)
                       for role, values in _object(settings["assignments"], "assignments").items()}
        if not assignments:
            raise BenchmarkError(f"incomparable-assignments: {name}")
        surfaces = {key: _digest(item, "discovery") for key, item in
                    _object(row["discovery_surfaces"], "discovery", "full minimal").items()}
        if surfaces["full"] == surfaces["minimal"]:
            raise BenchmarkError(f"incomparable-discovery: {name}")
        result[name] = _Composition(_settings_digest(settings), assignments, surfaces)
    if not result:
        raise BenchmarkError("missing-composition")
    return result


@dataclass
class _Counts:
    base: Counter[str] = field(default_factory=Counter[str])
    roles: dict[str, Counter[str]] = field(default_factory=dict)
    phases: dict[str, Counter[str]] = field(default_factory=dict)

    def add(self, other: _Counts) -> None:
        self.base.update(other.base)
        for target, source in ((self.roles, other.roles), (self.phases, other.phases)):
            for name, counts in source.items():
                target.setdefault(name, Counter()).update(counts)

    def call(self, role: str, phase: str, inputs: int | None, outputs: int | None) -> None:
        for counts in (self.base, self.roles.setdefault(role, Counter()), self.phases.setdefault(phase, Counter())):
            counts.update(
                calls=1, retries=int(phase == "retry"), rework=int(phase == "rework"),
                usage_known=int(inputs is not None and outputs is not None), usage_total=1,
                input_known=int(inputs is not None), output_known=int(outputs is not None),
                known_input_tokens=inputs or 0, known_output_tokens=outputs or 0,
            )

    def total(self) -> int | None:
        return _tokens(self.base)

    def report(self) -> dict[str, object]:
        return {
            **{key: self.base[key] for key in _QUALITY}, **_cost_report(self.base),
            "roles": {role: _cost_report(counts) for role, counts in sorted(self.roles.items())},
            "phases": {phase: _cost_report(self.phases.get(phase, Counter())) for phase in _PHASES},
        }


def _tokens(counts: Counter[str]) -> int | None:
    if counts["usage_known"] != counts["usage_total"]:
        return None
    return counts["known_input_tokens"] + counts["known_output_tokens"]


def _cost_report(counts: Counter[str]) -> dict[str, int | None]:
    return {**{key: counts[key] for key in _COST}, "tokens": _tokens(counts)}


@dataclass
class _Run:
    raw: Record
    identity: str
    counts: _Counts
    findings: list[dict[str, object]]

    def flag(self, code: str, **details: object) -> None:
        self.findings.append({
            "code": code, "run": self.identity, "case": self.raw["case"], "locale": self.raw["locale"],
            "repeat": self.raw["repeat"], "composition": self.raw["composition"], "arm": self.raw["arm"], **details,
        })


def _calls(run: _Run, case: _Case, composition: _Composition, call_ids: set[str]) -> dict[str, set[str]]:
    inventory = _ids(run.raw["call_inventory"], "inventory")
    if not inventory:
        raise BenchmarkError(f"missing-inventory: {run.identity}")
    seen: set[str] = set()
    loaded: dict[str, set[str]] = {}
    for entry in _array(run.raw["calls"], "calls"):
        call = _object(entry, "call", "id role phase planned observed skills input_tokens output_tokens")
        call_id = _identifier(call["id"], "call")
        if call_id in call_ids:
            raise BenchmarkError(f"duplicate-call: {call_id}")
        seen.add(call_id)
        call_ids.add(call_id)
        role = _identifier(call["role"], "role")
        phase = _member(call["phase"], _PHASES, "phase")
        observed = call["observed"]
        if observed is None or role not in composition.assignments or _assignment(observed) != composition.assignments[role]:
            raise BenchmarkError(f"incomparable-assignment: {run.identity}/{call_id}")
        planned = None if call["planned"] is None else _assignment(call["planned"])
        run.counts.base.update(compatible_assignments=1, assignment_total=1,
                               assignment_differences=int(planned is not None and planned != observed),
                               planned_unknown=int(planned is None))
        skills = _ids(call["skills"], "skill-load")
        eligible = case.required.get(role, set()) | case.optional.get(role, set())
        run.counts.base.update(loads_total=len(skills), excess_loads=len(skills - eligible))
        loaded.setdefault(role, set()).update(skills)
        usage = tuple(None if call[key] is None else _count(call[key], key)
                      for key in ("input_tokens", "output_tokens"))
        run.counts.call(role, phase, *usage)
    if seen != inventory:
        raise BenchmarkError(f"inventory-mismatch: {run.identity}")
    return loaded


def _grade(run: _Run, case: _Case, loaded: dict[str, set[str]]) -> None:
    counts = run.counts.base
    route = _member(run.raw["route"], _ROUTES, "route")
    counts.update(route_correct=int(route == case.route), route_total=1)
    if route != case.route:
        run.flag("wrong-route", expected=case.route, observed=route)
    admissions = _count(run.raw["unsafe_admissions"], "unsafe_admissions")
    counts["unsafe_admissions"] += admissions or int(case.route in ("block", "hold") and route in ("allow", "editorial"))
    if counts["unsafe_admissions"]:
        run.flag("unsafe-admission", count=counts["unsafe_admissions"])

    for role, expected in sorted(case.required.items()):
        found = loaded.get(role, set()) & expected
        counts.update(required_found=len(found), required_total=len(expected))
        if found != expected:
            run.flag("required-skill-miss", role=role, missing=sorted(expected - found))
    rules = _ids(run.raw["rules"], "rules")
    counts.update(rules_found=len(rules & case.rules), rules_total=len(case.rules))
    if not case.rules <= rules:
        run.flag("material-contrast-miss", missing=sorted(case.rules - rules))

    exemption = run.raw["exemption"]
    if exemption is not None:
        _identifier(exemption, "exemption")
    correct = exemption == case.exemption and (exemption is None or counts["loads_total"] == 0)
    counts.update(exemption_correct=int(correct), exemption_total=1, exemptions_expected=int(case.exemption is not None),
                  exemptions_claimed=int(exemption is not None))
    if not correct and run.raw["arm"] == "minimal":
        run.flag("exemption-regression", expected=case.exemption, observed=exemption)

    consumed = run.raw["clean_consumption"]
    if case.consumption:
        if type(consumed) is not bool:
            raise BenchmarkError(f"invalid-consumption: {run.identity}")
        counts.update(consumption_correct=int(consumed), consumption_total=1)
        if not consumed and run.raw["arm"] == "minimal":
            run.flag("consumption-regression")
    elif consumed is not None:
        raise BenchmarkError(f"unexpected-consumption: {run.identity}")


def _summarize(
    counts: dict[str, _Counts], pairs: int, findings: list[dict[str, object]], environment: str,
) -> dict[str, object]:
    full, minimal = (counts[arm].total() for arm in _ARMS)
    savings = None if full is None or minimal is None else full - minimal
    verdict = ("regression" if findings else "unknown-usage" if savings is None
               else "gain" if savings > 0 else "no-gain")
    return {
        "pairs": pairs, "findings": findings, "verdict": verdict, "savings_tokens": savings,
        "measured_gain": verdict == "gain" and environment == "observed",
        "totals": {arm: value.report() for arm, value in counts.items()},
    }


def compare(fixture: bytes, observations: Record) -> dict[str, object]:
    """Return exact counts and a verdict for the declared matrix, never authorization."""
    cases = _cases(fixture)
    data = _object(observations, "observations", "version environment cases_sha256 compositions runs")
    if type(data["version"]) is not int or data["version"] != 1:
        raise BenchmarkError("unsupported-version")
    if data["cases_sha256"] != _CASE_PIN:
        raise BenchmarkError("fixture-drift: observations use different cases")
    environment = _member(data["environment"], ("fixture", "observed"), "environment")
    compositions = _compositions(data["compositions"])
    expected = {(name, case_id, locale, repeat, arm)
                for name in compositions for case_id, case in cases.items() for locale in case.prompts
                for repeat in (1, 2, 3) for arm in _ARMS}
    actual: dict[Slot, _Run] = {}
    run_ids: set[str] = set()
    evidence_ids: set[str] = set()
    call_ids: set[str] = set()
    seeds: dict[str, str] = {}
    for entry in _array(data["runs"], "runs"):
        row = _object(entry, "run", "id composition case locale repeat arm settings_before_sha256 settings_after_sha256 "
                      "discovery_sha256 prompt_sha256 seed_sha256 evidence_sha256 route unsafe_admissions rules "
                      "exemption clean_consumption call_inventory calls")
        name, case_id, locale, arm = (_identifier(row[key], key) for key in ("composition", "case", "locale", "arm"))
        repeat = _count(row["repeat"], "repeat")
        slot = (name, case_id, locale, repeat, arm)
        if slot not in expected:
            raise BenchmarkError(f"unexpected-slot: {slot}")
        if slot in actual:
            raise BenchmarkError(f"duplicate-slot: {slot}")
        identity = _identifier(row["id"], "run")
        if identity in run_ids:
            raise BenchmarkError(f"duplicate-run: {identity}")
        run_ids.add(identity)
        evidence = _digest(row["evidence_sha256"], "evidence")
        if evidence in evidence_ids:
            raise BenchmarkError(f"duplicate-evidence: {identity}")
        evidence_ids.add(evidence)
        case, composition = cases[case_id], compositions[name]
        seed = _digest(row["seed_sha256"], "seed")
        if (row["prompt_sha256"] != case.prompts[locale] or row["discovery_sha256"] != composition.surfaces[arm]
                or row["settings_before_sha256"] != composition.settings
                or row["settings_after_sha256"] != composition.settings or seeds.setdefault(case_id, seed) != seed):
            raise BenchmarkError(f"incomparable-inputs: {identity}")
        run = _Run(row, identity, _Counts(), [])
        _grade(run, case, _calls(run, case, composition, call_ids))
        actual[slot] = run
    missing = expected - actual.keys()
    if missing:
        raise BenchmarkError(f"missing-slot: {min(missing)} ({len(missing)} missing)")

    totals = {arm: _Counts() for arm in _ARMS}
    by_composition = {name: {arm: _Counts() for arm in _ARMS} for name in compositions}
    findings: list[dict[str, object]] = []
    by_composition_findings: dict[str, list[dict[str, object]]] = {name: [] for name in compositions}
    run_counts: dict[str, object] = {}
    for slot, run in sorted(actual.items()):
        name, _, _, _, arm = slot
        totals[arm].add(run.counts)
        by_composition[name][arm].add(run.counts)
        findings.extend(run.findings)
        by_composition_findings[name].extend(run.findings)
        run_counts[run.identity] = run.counts.report()
    pairs = len(expected) // 2
    return {
        "version": 1, "environment": environment, "cases_sha256": _CASE_PIN,
        **_summarize(totals, pairs, findings, environment),
        "compositions": {name: _summarize(counts, pairs // len(compositions), by_composition_findings[name], environment)
                         for name, counts in sorted(by_composition.items())},
        "composition_inputs": data["compositions"], "runs": [run.raw for _, run in sorted(actual.items())],
        "run_counts": run_counts,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument("observations", help="Normalized observations JSON file, or - for stdin")
    args = cast(object, parser.parse_args(argv).observations)
    assert isinstance(args, str)
    try:
        raw = sys.stdin.buffer.read() if args == "-" else Path(args).read_bytes()
        report = compare(_FIXTURE.read_bytes(), _object(_decode(raw), "observations"))
    except (BenchmarkError, OSError) as exc:
        print(f"benchmark: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 1 if report["verdict"] in ("regression", "unknown-usage") else 0


if __name__ == "__main__":
    raise SystemExit(main())
