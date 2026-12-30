from collections.abc import Callable
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import stat
import sys
import tempfile
from types import ModuleType
from typing import cast
import unittest
from unittest.mock import patch

from test_task_dag import MARKER, microcontract


ROOT = Path(__file__).resolve().parents[1]
ADAPTER = "bridge/compat.py"
INVENTORY = "bridge/inventory.py"
MANIFEST = "bridge/components.json"
DAG = "superpowers-bridge/scripts/task_dag.py"
SOURCES = (ADAPTER, INVENTORY, MANIFEST, DAG)
TASKS = """# Tasks

- [ ] 01.01 Held prerequisite
- [ ] 1.2 Held consumer
- [ ] 1.3 First non-held contender
- [ ] 1.4 Collides with contender
- [~] 1.5 Reserves a resource
- [ ] 1.6 Collides with reservation
- [ ] 1.7 Blocked by a rule
"""
PLAN = (
    MARKER
    + microcontract("01.01", writes="src").replace(
        "- Stop: The fixture contract changes", "- Stop: [hold:D1] Pending decision")
    + microcontract("1.2", parents="01.01", needs="01.01 => output-01.01")
    + microcontract("1.3", writes="src/x.py")
    + microcontract("1.4", writes="src/x.py")
    + microcontract("1.5", resources="db:fixture")
    + microcontract("1.6", resources="db:fixture")
    + microcontract("1.7")
)
EXPECTED_PROJECTION = {
    "task_lines": {"01.01": 3, "1.2": 4, "1.3": 5, "1.4": 6, "1.5": 7, "1.6": 8, "1.7": 9},
    "planning": "structural_ok",
    "ready": ["01.01", "1.3", "1.4", "1.6", "1.7"],
    "unknown": [],
    "checked": [],
    "blocked": ["1.2"],
    "marked": ["1.5"],
    "inconsistent": [],
    "rule_blocked_tasks": ["1.7"],
    "decision_holds": {"01.01": "D1"},
    "held": ["01.01", "1.2", "1.7"],
    "front": ["1.3"],
    "authorized": False,
    "verification": "not_checked",
}
RULE_MARKER = "Bridge rule contract: 1\n"
RULE_PLAN = PLAN.replace(MARKER, MARKER + RULE_MARKER) + (
    "Rule scenario: BR-FIXTURE => AC-FIXTURE\nRule readiness: blocked\n")
SKILL_TASKS = "# Tasks\n\n- [ ] 1.9 Fixture skill task\n"
SKILL_PLAN = (
    MARKER + "Bridge skill contract: 1\n" + microcontract("1.9")
    + "- Skills executor: none\n- Skills reviewer: none\n- Skills qa: none\n"
)
SKILL_EXPECTED: dict[str, object] = {
    "task_lines": {"1.9": 3}, "planning": "structural_ok", "ready": ["1.9"],
    "unknown": [], "checked": [], "blocked": [], "marked": [], "inconsistent": [],
    "rule_blocked_tasks": [], "decision_holds": {}, "held": [], "front": ["1.9"],
    "authorized": False, "verification": "not_checked",
    "task_skills": {"1.9": {"executor": [], "reviewer": [], "qa": []}},
}


def input_pin(plan: str, tasks: str) -> str:
    return sha256(json.dumps([plan, tasks]).encode()).hexdigest()


def planning_result(plan: str, tasks: str, *blocks: str) -> dict[str, object]:
    return {"status": "ok", "input_sha256": input_pin(plan, tasks),
            "rule_blocked_tasks": list(blocks)}


class RecoveryTest(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.fixture = Path(scratch.name)
        for logical in SOURCES:
            source = ROOT / logical
            if source.is_file():
                destination = self.fixture / logical
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)

    def call(self, api: str, *, clean: bool = False, **kwargs: object) -> object:
        # Use trusted repository code to inspect a deliberately damaged fixture.
        runner = (self.fixture if clean else ROOT) / ADAPTER
        if not runner.is_file():
            return {"recovery_api": "not implemented"}
        function = cast(Callable[..., object], runpy.run_path(str(runner))[api])
        try:
            return function(self.fixture, **kwargs)
        except ValueError as error:
            return {"error": str(error)}
        except ModuleNotFoundError as error:
            return {"unexpected_import": error.name}

    def pin(self, logical: str) -> str:
        path = self.fixture / logical
        return sha256(path.read_bytes()).hexdigest() if path.is_file() else ""

    def manifest(self) -> dict[str, object]:
        path = self.fixture / MANIFEST
        if path.is_file():
            return cast(dict[str, object], json.loads(path.read_bytes()))
        return {"version": 1, "components": [
            {"path": name, "sha256": self.pin(name), "mode": "100644"}
            for name in (ADAPTER, INVENTORY)
        ]}

    def test_ac_recover_set_restores_sources_and_legacy_projection(self) -> None:
        # No installed modules, Git or private files are materialized in this fixture.
        approved_manifest = self.pin(MANIFEST)
        expected_sources = [
            {"path": path, "sha256": self.pin(path), "mode": "100644"}
            for path in (ADAPTER, INVENTORY)
        ]
        self.assertEqual(
            self.call("verify_components", clean=True, manifest_sha256=approved_manifest),
            expected_sources,
        )
        # Literal oracle derived from the pinned stack-check contract: release the
        # held branch before recomputing conflicts, but keep the marked reservation.
        self.assertEqual(
            self.call("project_legacy", clean=True, manifest_sha256=approved_manifest,
                      dag_sha256=self.pin(DAG), plan_text=RULE_PLAN, tasks_text=TASKS,
                      planning=planning_result(RULE_PLAN, TASKS, "1.7")),
            EXPECTED_PROJECTION,
        )
        self.assertFalse((self.fixture / ".git").exists())

    def test_ac_recover_gap_rejects_an_adapter_without_reviewed_source(self) -> None:
        approved_manifest = self.pin(MANIFEST)
        (self.fixture / ADAPTER).write_bytes(b"# Unreviewed installed adapter delta\n")
        self.assertEqual(
            self.call("verify_components", manifest_sha256=approved_manifest),
            {"error": "component digest mismatch: bridge/compat.py"},
        )

    def test_rejects_missing_selected_source(self) -> None:
        approved_manifest = self.pin(MANIFEST)
        (self.fixture / INVENTORY).unlink()
        self.assertEqual(
            self.call("verify_components", manifest_sha256=approved_manifest),
            {"error": "cannot read regular source: bridge/inventory.py"},
        )

    def test_rejects_mismatched_git_mode(self) -> None:
        approved_manifest = self.pin(MANIFEST)
        (self.fixture / INVENTORY).chmod(stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
        self.assertEqual(
            self.call("verify_components", manifest_sha256=approved_manifest),
            {"error": "component mode mismatch: bridge/inventory.py"},
        )

    def test_rejects_duplicate_components_even_with_a_matching_manifest_pin(self) -> None:
        manifest = self.fixture / MANIFEST
        document = self.manifest()
        components = cast(list[dict[str, str]], document["components"])
        components.append(components[0])
        manifest.write_text(json.dumps(document), encoding="utf-8")
        self.assertEqual(
            self.call("verify_components", manifest_sha256=self.pin(MANIFEST)),
            {"error": "duplicate component path"},
        )

    def test_rejects_identity_bound_content_even_if_it_repins_itself(self) -> None:
        manifest = self.fixture / MANIFEST
        approved_manifest = self.pin(MANIFEST)
        (self.fixture / ADAPTER).write_bytes(b"operator_identity = 'synthetic-host-owner'\n")
        document = self.manifest()
        components = cast(list[dict[str, str]], document["components"])
        for entry in components:
            if entry["path"] == ADAPTER:
                entry["sha256"] = self.pin(ADAPTER)
        manifest.write_text(json.dumps(document), encoding="utf-8")
        self.assertEqual(
            self.call("verify_components", manifest_sha256=approved_manifest),
            {"error": "manifest digest mismatch"},
        )

    def test_dag_must_match_the_separately_approved_digest(self) -> None:
        approved_dag = self.pin(DAG)
        (self.fixture / DAG).write_bytes(b"raise AssertionError('must not execute')\n")
        self.assertEqual(
            self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=approved_dag,
                      plan_text=PLAN, tasks_text=TASKS),
            {"error": f"projection dependency digest mismatch: {DAG}"},
        )

    def test_preflight_requested_without_bound_observation_refuses_projection(self) -> None:
        self.assertEqual(
            self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                      plan_text=PLAN, tasks_text=TASKS, preflight_base="a" * 40),
            {"error": "preflight requires a matching strict observation"},
        )

    def test_preflight_exposes_only_observed_fields_and_model_write_claims(self) -> None:
        base = "a" * 40
        head = "b" * 40
        candidate = "c" * 64
        guard = {"status": "ok", "base": base, "head": head, "candidate": candidate,
                 "rule_blocked_tasks": ["1.7"]}
        observation = {
            **guard, "strict": True, "manifest": True,
            "input_sha256": input_pin(RULE_PLAN, TASKS),
        }
        planning = planning_result(RULE_PLAN, TASKS, "1.7")
        self.assertEqual(
            self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                      plan_text=RULE_PLAN, tasks_text=TASKS, planning=planning,
                      preflight_base=base, preflight=observation),
            {**EXPECTED_PROJECTION, "preflight": guard,
             "task_writes": {"01.01": ["src"], "1.2": [], "1.3": ["src/x.py"], "1.4": ["src/x.py"],
                             "1.5": [], "1.6": [], "1.7": []}},
        )
        changed = RULE_PLAN.replace("src/x.py", "src/y.py")
        for plan, snapshot, receipt in (
            (changed, planning_result(changed, TASKS, "1.7"), observation),
            (RULE_PLAN, planning, {**observation, "rule_blocked_tasks": ["1.3"]}),
        ):
            with self.subTest(plan_changed=(plan != RULE_PLAN)):
                self.assertEqual(
                    self.call("project_legacy", manifest_sha256=self.pin(MANIFEST),
                              dag_sha256=self.pin(DAG), plan_text=plan, tasks_text=TASKS,
                              planning=snapshot, preflight_base=base, preflight=receipt),
                    {"error": "preflight requires a matching strict observation"},
                )

    def test_skill_marked_all_none_projects_in_clean_fixture(self) -> None:
        self.assertFalse((self.fixture / DAG).with_name("skill_contract.py").exists())
        self.assertEqual(
            self.call("project_legacy", clean=True, manifest_sha256=self.pin(MANIFEST),
                      dag_sha256=self.pin(DAG), plan_text=SKILL_PLAN, tasks_text=SKILL_TASKS),
            SKILL_EXPECTED,
        )

    def test_refuses_unmarked_plan_even_with_bound_strict_preflight(self) -> None:
        plan = PLAN.removeprefix(MARKER)
        base = "a" * 40
        strict: dict[str, object] = {
            "status": "ok", "base": base, "head": "b" * 40, "candidate": "c" * 64,
            "rule_blocked_tasks": [], "strict": True, "manifest": True,
            "input_sha256": input_pin(plan, TASKS),
        }
        for preflight in (False, True):
            with self.subTest(preflight=preflight):
                self.assertEqual(
                    self.call("project_legacy", manifest_sha256=self.pin(MANIFEST),
                              dag_sha256=self.pin(DAG), plan_text=plan, tasks_text=TASKS,
                              preflight_base=base if preflight else None,
                              preflight=strict if preflight else None),
                    {"error": "marked task contract required"},
                )

    def test_refuses_unknown_or_duplicate_task_marker(self) -> None:
        for plan in (MARKER + PLAN, PLAN.replace(MARKER, "Bridge task contract: 2\n")):
            with self.subTest(marker=plan.splitlines()[:2]):
                result = cast(dict[str, object], self.call(
                    "project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                    plan_text=plan, tasks_text=TASKS,
                ))
                self.assertIn("error", result)
                self.assertNotIn("front", result)

    def test_rule_marked_plan_without_planning_observation_refuses_projection(self) -> None:
        self.assertEqual(
            self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                      plan_text=RULE_PLAN, tasks_text=TASKS),
            {"error": "projection requires a matching successful planning observation"},
        )

    def test_skill_declarations_neither_use_nor_replace_ambient_import(self) -> None:
        before_path = sys.path.copy()
        sentinel = ModuleType("skill_contract")

        def refuse_ambient_validation(_: object) -> None:
            self.fail("projection invoked an ambient skill validator")

        vars(sentinel)["validate"] = refuse_ambient_validation
        with patch.dict(sys.modules, {"skill_contract": sentinel}):
            before_dags = {name for name in sys.modules if name.startswith("_portable_bridge_dag")}
            self.assertEqual(
                self.call("project_legacy", clean=True, manifest_sha256=self.pin(MANIFEST),
                          dag_sha256=self.pin(DAG), plan_text=SKILL_PLAN, tasks_text=SKILL_TASKS),
                SKILL_EXPECTED,
            )
            self.assertIs(sys.modules["skill_contract"], sentinel)
            self.assertEqual(sys.path, before_path)
            self.assertEqual(
                {name for name in sys.modules if name.startswith("_portable_bridge_dag")}, before_dags,
            )

    def test_non_none_skill_needs_successful_planning_bound_to_the_exact_pair(self) -> None:
        plan = SKILL_PLAN.replace("executor: none", "executor: global:fixture/review")
        good = planning_result(plan, SKILL_TASKS)
        for evidence in (
            None, {**good, "status": "error"}, planning_result(SKILL_PLAN, SKILL_TASKS),
            planning_result(plan, SKILL_TASKS + "\n"), {"status": "ok", "input_sha256": good["input_sha256"]},
        ):
            with self.subTest(evidence=evidence):
                self.assertEqual(
                    self.call("project_legacy", clean=True, manifest_sha256=self.pin(MANIFEST),
                              dag_sha256=self.pin(DAG), plan_text=plan, tasks_text=SKILL_TASKS,
                              planning=evidence),
                    {"error": "projection requires a matching successful planning observation"},
                )
        self.assertEqual(
            self.call("project_legacy", clean=True, manifest_sha256=self.pin(MANIFEST),
                      dag_sha256=self.pin(DAG), plan_text=plan, tasks_text=SKILL_TASKS, planning=good),
            {**SKILL_EXPECTED,
             "task_skills": {"1.9": {"executor": ["global:fixture/review"], "reviewer": [], "qa": []}}},
        )

    def test_bad_skill_declarations_are_not_excused_by_successful_planning(self) -> None:
        for plan, expected in (
            (SKILL_PLAN.replace("- Skills qa: none\n", ""), "expected executor, reviewer and qa"),
            (SKILL_PLAN.replace("Skills qa:", "Skills operator:"), "invalid or duplicate skill declaration"),
            (SKILL_PLAN + "- Skills qa: none\n", "invalid or duplicate skill declaration"),
            (SKILL_PLAN.replace("executor: none", "executor: local:fixture"), "invalid origin or path"),
            (SKILL_PLAN.replace("executor: none", "executor: global:one, global:one"), "duplicate reference"),
        ):
            with self.subTest(expected=expected):
                result = cast(dict[str, object], self.call(
                    "project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                    plan_text=plan, tasks_text=SKILL_TASKS, planning=planning_result(plan, SKILL_TASKS),
                ))
                self.assertIn(expected, str(result.get("error")))
                self.assertNotIn("front", result)

    def test_rule_hold_observation_rejects_unknown_duplicate_or_checked_ids(self) -> None:
        for tasks, blocks in (
            (TASKS, ["9.9"]), (TASKS, ["1.7", "1.7"]), (TASKS, []), (TASKS, ["1.3"]),
            (TASKS.replace("[ ] 1.7", "[x] 1.7"), ["1.7"]),
        ):
            with self.subTest(blocked=blocks):
                self.assertEqual(
                    self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                              plan_text=RULE_PLAN, tasks_text=tasks,
                              planning=planning_result(RULE_PLAN, tasks, *blocks)),
                    {"error": "planning observation has invalid rule-blocked tasks"},
                )

    def test_rule_marked_projection_accepts_an_explicit_observed_empty_block_set(self) -> None:
        plan = RULE_PLAN.replace("Rule readiness: blocked", "Rule readiness: ready")
        self.assertEqual(
            self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                      plan_text=plan, tasks_text=TASKS, planning=planning_result(plan, TASKS)),
            {**EXPECTED_PROJECTION, "rule_blocked_tasks": [], "held": ["01.01", "1.2"],
             "front": ["1.3", "1.7"]},
        )

    def test_rule_marker_cannot_be_hidden_by_unsupported_or_orphan_declarations(self) -> None:
        for plan in (
            RULE_PLAN.replace(RULE_MARKER, RULE_MARKER * 2),
            RULE_PLAN.replace(RULE_MARKER, "Bridge rule contract: 2\n"),
            RULE_PLAN.replace(RULE_MARKER, ""),
        ):
            with self.subTest(marker=plan.splitlines()[:3]):
                self.assertEqual(
                    self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                              plan_text=plan, tasks_text=TASKS),
                    {"error": "invalid rule contract marker"},
                )

    def test_plan_bom_exposes_one_marker_but_never_hides_a_duplicate(self) -> None:
        plain = MARKER + microcontract("1.9")
        manifest_pin, dag_pin = self.pin(MANIFEST), self.pin(DAG)
        for plan in (plain, "\ufeff" + plain):
            with self.subTest(plan_start=repr(plan[:24])):
                projected = cast(dict[str, object], self.call(
                    "project_legacy", manifest_sha256=manifest_pin, dag_sha256=dag_pin,
                    plan_text=plan, tasks_text=SKILL_TASKS,
                ))
                self.assertEqual(projected.get("front"), ["1.9"], projected)
        for plan in ("\ufeff" + MARKER + plain, "\ufeff\ufeff" + plain, "Note\u2028" + plain):
            with self.subTest(plan_start=repr(plan[:34])):
                projected = cast(dict[str, object], self.call(
                    "project_legacy", manifest_sha256=manifest_pin, dag_sha256=dag_pin,
                    plan_text=plan, tasks_text=SKILL_TASKS,
                ))
                self.assertIn("error", projected)
                self.assertNotIn("front", projected)

    def test_checklist_bom_and_mixed_line_endings_preserve_source_line(self) -> None:
        self.assertEqual(
            self.call("project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                      plan_text=SKILL_PLAN, tasks_text="\ufeff# Title\r\n\r" + SKILL_TASKS.split("\n\n")[1]),
            SKILL_EXPECTED,
        )

    def test_bare_cr_exposes_rules_and_holds_without_equating_planning_inputs(self) -> None:
        raw = (MARKER + "Note\r" + RULE_MARKER + microcontract("1.9")
               + "Note\rRule scenario: BR-X => AC-X\rRule readiness: blocked\n")
        for planning in (None, planning_result(raw.replace("\r", "\n"), SKILL_TASKS, "1.9")):
            with self.subTest(planning=planning):
                self.assertEqual(
                    self.call("project_legacy", manifest_sha256=self.pin(MANIFEST),
                              dag_sha256=self.pin(DAG), plan_text=raw, tasks_text=SKILL_TASKS,
                              planning=planning),
                    {"error": "projection requires a matching successful planning observation"},
                )
        with_hold = raw.replace("- Stop: The fixture contract changes",
                                "Note\r- Stop: [hold:D1] Await an explicit decision")
        result = cast(dict[str, object], self.call(
            "project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
            plan_text=with_hold, tasks_text=SKILL_TASKS,
            planning=planning_result(with_hold, SKILL_TASKS, "1.9"),
        ))
        self.assertEqual(result.get("decision_holds"), {"1.9": "D1"}, result)
        self.assertEqual(result.get("rule_blocked_tasks"), ["1.9"])
        self.assertEqual(result.get("front"), [])

    def test_preflight_rejects_normalized_equivalent_evidence_for_either_original_text(self) -> None:
        plan = MARKER + microcontract("1.9", writes="src/fixture.py")
        raw_plan = "\ufeff" + plan
        raw_tasks = "\ufeff" + SKILL_TASKS.replace("\n", "\r\n")
        base = "a" * 40
        guard: dict[str, object] = {
            "status": "ok", "base": base, "head": "b" * 40, "candidate": "c" * 64,
            "rule_blocked_tasks": [],
        }
        for observed_plan, observed_tasks in ((raw_plan, raw_tasks), (plan, raw_tasks), (raw_plan, SKILL_TASKS)):
            with self.subTest(plan_exact=observed_plan == raw_plan, tasks_exact=observed_tasks == raw_tasks):
                result = cast(dict[str, object], self.call(
                    "project_legacy", manifest_sha256=self.pin(MANIFEST), dag_sha256=self.pin(DAG),
                    plan_text=raw_plan, tasks_text=raw_tasks, preflight_base=base,
                    preflight={**guard, "strict": True, "manifest": True,
                               "input_sha256": input_pin(observed_plan, observed_tasks)},
                ))
                if (observed_plan, observed_tasks) == (raw_plan, raw_tasks):
                    self.assertEqual(result.get("task_writes"), {"1.9": ["src/fixture.py"]}, result)
                    self.assertEqual(result.get("preflight"), guard)
                else:
                    self.assertEqual(result, {"error": "preflight requires a matching strict observation"})
