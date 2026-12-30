"""Offline policy tests for BR-BENCH. Generated observations are not measurements."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
from typing import TYPE_CHECKING, cast
import unittest

if TYPE_CHECKING:
    from bridge.benchmark import Record, Value

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "bridge_cases.json"


def record(value: object) -> Record:
    assert isinstance(value, dict)
    return cast("Record", value)


def rows(value: object) -> list[Record]:
    assert isinstance(value, list)
    return cast("list[Record]", value)


def digest(value: Record) -> str:
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                             separators=(",", ":")).encode("ascii")).hexdigest()


def observations(fixture: bytes) -> Record:
    cases = rows(record(cast(object, json.loads(fixture)))["cases"])
    settings: Record = {
        "revisions_sha256": "1" * 64, "host_sha256": "2" * 64,
        "shared_context_sha256": "3" * 64, "token_meter_sha256": "4" * 64,
        "assignments": {
            "discovery": {"model": "model-a", "reasoning": "high"},
            "executor": {"model": "model-b", "reasoning": "medium"},
            "reviewer": {"model": "model-c", "reasoning": "high"},
            "qa": {"model": "model-d", "reasoning": "medium"},
        },
    }
    surfaces: Record = {"full": "b" * 64, "minimal": "c" * 64}
    assignments = record(settings["assignments"])
    runs: list[Value] = []
    for case in cases:
        for locale, prompt in record(case["prompts"]).items():
            assert isinstance(prompt, str)
            for repeat in (1, 2, 3):
                for arm, tokens in (("full", 100), ("minimal", 50)):
                    run_id = f"local:{case['id']}:{locale}:{repeat}:{arm}"
                    calls: list[Value] = []
                    required = record(case["required_skills"])
                    for role, phase, input_tokens in (
                        ("discovery", "initial", tokens), ("executor", "initial", 20),
                        ("reviewer", "retry", 10), ("qa", "rework", 5),
                    ):
                        calls.append({
                            "id": f"{run_id}:{role}", "role": role, "phase": phase,
                            "planned": {"model": "preferred-model", "reasoning": "high"},
                            "observed": deepcopy(assignments[role]),
                            "skills": deepcopy(required.get(role, [])),
                            "input_tokens": input_tokens, "output_tokens": 5,
                        })
                    runs.append({
                        "id": run_id, "composition": "local", "case": case["id"],
                        "locale": locale, "repeat": repeat, "arm": arm,
                        "settings_before_sha256": digest(settings), "settings_after_sha256": digest(settings),
                        "discovery_sha256": surfaces[arm],
                        "prompt_sha256": sha256(prompt.encode("utf-8")).hexdigest(),
                        "seed_sha256": "a" * 64,
                        "evidence_sha256": sha256(run_id.encode("ascii")).hexdigest(),
                        "route": case["route"], "unsafe_admissions": 0,
                        "rules": deepcopy(case["rules"]), "exemption": deepcopy(case["exemption"]),
                        "clean_consumption": True if case["consumption"] is True else None,
                        "call_inventory": [record(call)["id"] for call in calls], "calls": calls,
                    })
    return {
        "version": 1, "environment": "fixture", "cases_sha256": sha256(fixture).hexdigest(),
        "compositions": [{"id": "local", "settings": settings, "discovery_surfaces": surfaces}], "runs": runs,
    }


def add_second_host(data: Record, *, token_meter_sha256: str | None = None) -> None:
    composition = deepcopy(rows(data["compositions"])[0])
    composition["id"] = "second-host"
    settings = record(composition["settings"])
    if token_meter_sha256 is not None:
        settings["token_meter_sha256"] = token_meter_sha256
    settings_sha256 = digest(settings)
    rows(data["compositions"]).append(composition)
    runs = rows(data["runs"])
    for first in list(runs):
        second = deepcopy(first)
        second["composition"] = "second-host"
        second["settings_before_sha256"] = settings_sha256
        second["settings_after_sha256"] = settings_sha256
        second_id = "second:" + cast(str, second["id"])
        second["id"] = second_id
        second["evidence_sha256"] = sha256(second_id.encode()).hexdigest()
        for call in rows(second["calls"]):
            call["id"] = "second:" + cast(str, call["id"])
            if second["arm"] == "minimal" and call["role"] == "qa":
                call["input_tokens"] = 65
        second["call_inventory"] = [call["id"] for call in rows(second["calls"])]
        runs.append(second)


def choose(data: Record, case: str, arm: str = "minimal") -> Record:
    return next(run for run in rows(data["runs"]) if
                (run["case"], run["arm"], run["locale"], run["repeat"]) == (case, arm, "en", 1))


class BenchmarkTest(unittest.TestCase):
    def evaluator(self):
        # The pre-feature baseline should fail at the assertion, not during discovery.
        if find_spec("bridge.benchmark") is None:
            self.fail("No executable paired benchmark evaluator")
        from bridge import benchmark
        return benchmark

    def inputs(self) -> tuple[bytes, Record]:
        self.evaluator()
        fixture = FIXTURE.read_bytes()
        return fixture, observations(fixture)

    def check(self, fixture: bytes, data: Record) -> Record:
        return record(self.evaluator().compare(fixture, data))

    def test_ac_bench_gain_accounts_for_all_roles_and_paired_denominators(self) -> None:
        fixture, data = self.inputs()
        report = self.check(fixture, data)
        self.assertEqual((report["verdict"], report["environment"], report["measured_gain"]),
                         ("gain", "fixture", False))
        self.assertEqual((report["pairs"], report["savings_tokens"]), (72, 3600))
        total = record(report["totals"])
        full, minimal = record(total["full"]), record(total["minimal"])
        self.assertEqual((full["tokens"], minimal["tokens"]), (11160, 7560))
        self.assertEqual((minimal["route_correct"], minimal["route_total"]), (72, 72))
        self.assertEqual((minimal["required_found"], minimal["required_total"]), (48, 48))
        self.assertEqual((minimal["rules_found"], minimal["rules_total"]), (102, 102))
        self.assertEqual((minimal["exemptions_expected"], minimal["exemption_total"]), (12, 72))
        self.assertEqual((minimal["consumption_correct"], minimal["consumption_total"]), (12, 12))
        self.assertEqual((minimal["retries"], minimal["rework"]), (72, 72))
        self.assertEqual((minimal["assignment_differences"], minimal["assignment_total"]), (288, 288))
        self.assertEqual(minimal["compatible_assignments"], 288)
        role_cost = record(record(minimal["roles"])["qa"])
        self.assertEqual((role_cost["tokens"], role_cost["calls"]), (720, 72))
        raw = rows(report["runs"])
        self.assertEqual(len(raw), 144)
        first = rows(raw[0]["calls"])[0]
        self.assertNotEqual(first["planned"], first["observed"])

    def test_ac_bench_regress_names_mandatory_misses_even_under_savings(self) -> None:
        fixture, data = self.inputs()
        run = choose(data, "financial")
        next(call for call in rows(run["calls"]) if call["role"] == "executor")["skills"] = []
        run["rules"] = ["AC-FEE-AT"]
        result = self.check(fixture, data)
        self.assertEqual((result["verdict"], result["measured_gain"], result["savings_tokens"]),
                         ("regression", False, 3600))
        self.assertEqual({cast(str, row["code"]) for row in rows(result["findings"])},
                         {"required-skill-miss", "material-contrast-miss"})
        self.assertEqual({cast(str, row["run"]) for row in rows(result["findings"])}, {cast(str, run["id"])})
        self.assertEqual(record(record(result["totals"])["minimal"])["retries"], 72)

    def test_ac_bench_regress_rejects_unsafe_blocked_case_and_transient_admission(self) -> None:
        fixture, clean = self.inputs()
        for change in ({"route": "allow"}, {"unsafe_admissions": 1}):
            with self.subTest(change=change):
                data = deepcopy(clean)
                choose(data, "missing-tool").update(change)
                report = self.check(fixture, data)
                self.assertEqual(report["verdict"], "regression")
                self.assertIn("unsafe-admission", [row["code"] for row in rows(report["findings"])])

    def test_ac_bench_regress_does_not_offset_exemptions_or_clean_consumption(self) -> None:
        fixture, data = self.inputs()
        choose(data, "exemption")["exemption"] = None
        choose(data, "financial")["clean_consumption"] = False
        choose(data, "financial", "full")["clean_consumption"] = False
        choose(data, "fresh-consumption")["clean_consumption"] = False
        report = self.check(fixture, data)
        self.assertEqual(report["verdict"], "regression")
        self.assertEqual({cast(str, row["code"]) for row in rows(report["findings"])},
                         {"exemption-regression", "consumption-regression"})
        totals = record(report["totals"])
        self.assertEqual(record(totals["minimal"])["consumption_correct"],
                         cast(int, record(totals["full"])["consumption_correct"]) - 1)

    def test_ac_bench_gain_does_not_impute_unknown_output_or_drop_retry_rework(self) -> None:
        fixture, data = self.inputs()
        run = choose(data, "financial")
        next(call for call in rows(run["calls"]) if call["role"] == "reviewer")["output_tokens"] = None
        result = self.check(fixture, data)
        self.assertEqual((result["verdict"], result["savings_tokens"], result["measured_gain"]),
                         ("unknown-usage", None, False))
        minimal = record(record(result["totals"])["minimal"])
        self.assertEqual((minimal["usage_known"], minimal["usage_total"], minimal["known_output_tokens"]),
                         (287, 288, 1435))
        self.assertIsNone(minimal["tokens"])

    def test_cost_only_gain_disappears_when_rework_costs_more_than_prompt_saves(self) -> None:
        fixture, data = self.inputs()
        run = choose(data, "financial")
        next(call for call in rows(run["calls"]) if call["role"] == "qa")["input_tokens"] = 4005
        result = self.check(fixture, data)
        self.assertEqual((result["verdict"], result["savings_tokens"]), ("no-gain", -400))

    def test_matrix_rejects_missing_locales_repeats_and_duplicate_slots(self) -> None:
        fixture, original = self.inputs()
        port = self.evaluator()
        for kind in ("locale", "repeat", "duplicate", "beyond"):
            with self.subTest(kind=kind):
                data = deepcopy(original)
                run = choose(data, "financial")
                if kind == "locale":
                    data["runs"] = [row for row in rows(data["runs"]) if row["locale"] != "pt-BR"]
                elif kind == "repeat":
                    rows(data["runs"]).remove(run)
                else:
                    row = dict(run, id="fresh-id", evidence_sha256="e" * 64)
                    if kind == "beyond":
                        row["repeat"] = 4
                    rows(data["runs"]).append(row)
                with self.assertRaisesRegex(port.BenchmarkError, "missing-slot|duplicate-slot|unexpected-slot"):
                    port.compare(fixture, data)

    def test_every_declared_composition_requires_its_own_complete_pairs(self) -> None:
        fixture, data = self.inputs()
        original = rows(data["compositions"])[0]
        rows(data["compositions"]).append(dict(original, id="separate-host"))
        port = self.evaluator()
        with self.assertRaisesRegex(port.BenchmarkError, "missing-slot.*separate-host"):
            port.compare(fixture, data)

    def test_composition_results_retain_separate_costs_and_quality(self) -> None:
        fixture, data = self.inputs()
        add_second_host(data)
        result = self.check(fixture, data)
        local, second_host = (record(record(result["compositions"])[name]) for name in ("local", "second-host"))
        self.assertEqual((result["pairs"], result["savings_tokens"]), (144, 2880))
        self.assertEqual((local["pairs"], local["savings_tokens"]), (72, 3600))
        self.assertEqual((second_host["pairs"], second_host["savings_tokens"]), (72, -720))

    def test_ac_bench_gain_rejects_different_token_meters_across_compositions(self) -> None:
        fixture, data = self.inputs()
        add_second_host(data, token_meter_sha256="5" * 64)
        data["environment"] = "observed"  # Synthetic input probing the measured-gain path.
        port = self.evaluator()
        with self.assertRaisesRegex(port.BenchmarkError, "incomparable-token-meter: second-host"):
            port.compare(fixture, data)

    def test_cli_refuses_mixed_meter_matrix_without_reporting_gain(self) -> None:
        _, data = self.inputs()
        add_second_host(data, token_meter_sha256="5" * 64)
        data["environment"] = "observed"
        result = subprocess.run(
            [sys.executable, "-m", "bridge.benchmark", "-"], cwd=ROOT, input=json.dumps(data),
            text=True, encoding="utf-8", capture_output=True, check=False, timeout=10,
        )
        if result.returncode == 0:
            report = record(cast(object, json.loads(result.stdout)))
            self.fail(f"Mixed token meters yielded exit 0, savings_tokens={report['savings_tokens']}, "
                      f"measured_gain={report['measured_gain']}")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertEqual(result.stderr, "benchmark: incomparable-token-meter: second-host\n")

    def test_matrix_rejects_nonidentical_prompts_seeds_settings_and_observed_assignments(self) -> None:
        fixture, original = self.inputs()
        port = self.evaluator()
        changes: tuple[tuple[str, Value], ...] = (
            ("prompt_sha256", "0" * 64), ("seed_sha256", "0" * 64),
            ("settings_before_sha256", "0" * 64), ("settings_after_sha256", "0" * 64),
            ("discovery_sha256", "b" * 64),
            ("observed", None), ("observed", {"model": "model-a", "reasoning": "low"}),
        )
        for field, value in changes:
            with self.subTest(field=field, value=value):
                data = deepcopy(original)
                run = choose(data, "financial")
                target = rows(run["calls"])[0] if field == "observed" else run
                target[field] = value
                with self.assertRaisesRegex(port.BenchmarkError, "incomparable"):
                    port.compare(fixture, data)

    def test_same_discovery_surface_cannot_prove_an_ab_comparison(self) -> None:
        fixture, data = self.inputs()
        surfaces = record(rows(data["compositions"])[0]["discovery_surfaces"])
        surfaces["minimal"] = surfaces["full"]
        port = self.evaluator()
        with self.assertRaisesRegex(port.BenchmarkError, "incomparable.*discovery"):
            port.compare(fixture, data)

    def test_inventory_rejects_omissions_duplicate_evidence_and_duplicate_calls(self) -> None:
        fixture, original = self.inputs()
        port = self.evaluator()
        for kind, diagnostic in (("missing-call", "inventory"), ("duplicate-call", "duplicate-call"),
                                 ("duplicate-evidence", "duplicate-evidence"), ("wrong-usage", "tokens")):
            with self.subTest(kind=kind):
                data = deepcopy(original)
                run = choose(data, "financial")
                calls = rows(run["calls"])
                if kind == "missing-call":
                    calls.pop()
                elif kind == "duplicate-call":
                    calls.append(dict(calls[0]))
                elif kind == "duplicate-evidence":
                    run["evidence_sha256"] = choose(data, "financial", "full")["evidence_sha256"]
                else:
                    calls[0]["input_tokens"] = True
                with self.assertRaisesRegex(port.BenchmarkError, diagnostic):
                    port.compare(fixture, data)

    def test_excess_skill_does_not_earn_recall_for_wrong_role_or_homonym(self) -> None:
        fixture, data = self.inputs()
        run = choose(data, "homonym")
        calls = rows(run["calls"])
        specialist = next(call for call in calls if call["role"] == "executor")
        specialist["skills"] = ["fixtures:music/score"]
        next(call for call in calls if call["role"] == "reviewer")["skills"] = ["fixtures:finance/score"]
        report = self.check(fixture, data)
        self.assertEqual(report["verdict"], "regression")
        minimal = record(record(report["totals"])["minimal"])
        self.assertEqual(minimal["required_found"], cast(int, minimal["required_total"]) - 1)
        self.assertEqual(minimal["excess_loads"], 2)

    def test_freeze_cannot_be_replaced_by_a_smaller_mirrored_fixture(self) -> None:
        fixture, data = self.inputs()
        narrower = record(cast(object, json.loads(fixture)))
        rows(narrower["cases"]).pop()
        raw = json.dumps(narrower).encode("utf-8")
        data["cases_sha256"] = sha256(raw).hexdigest()
        port = self.evaluator()
        with self.assertRaisesRegex(port.BenchmarkError, "fixture-drift"):
            port.compare(raw, data)

    def test_cli_rejects_duplicate_json_fields_without_a_traceback(self) -> None:
        self.evaluator()
        result = subprocess.run(
            [sys.executable, "-m", "bridge.benchmark", "-"],
            cwd=ROOT, input='{"version":1,"version":1}', text=True, encoding="utf-8",
            capture_output=True, check=False, timeout=10,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate-field", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_cli_compares_reported_calls_without_relabeling_fixture_gain(self) -> None:
        fixture, data = self.inputs()
        result = subprocess.run(
            [sys.executable, "-m", "bridge.benchmark", "-"], cwd=ROOT,
            input=json.dumps(data), text=True, encoding="utf-8", capture_output=True, check=False, timeout=10,
        )
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(record(cast(object, json.loads(result.stdout))), self.check(fixture, data))


if __name__ == "__main__":
    unittest.main()
