"""BR-PACKET fixtures through the actual CLI; no project files are consulted."""

from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import cast
import unittest

from bridge.cli import JSONObject, JSONValue
from test_interface import ROOT, command


def object_value(value: object) -> JSONObject:
    if not isinstance(value, dict):
        raise AssertionError("Expected a JSON object")
    return cast(JSONObject, value)


def list_value(value: JSONValue) -> list[JSONValue]:
    if not isinstance(value, list):
        raise AssertionError("Expected a JSON array")
    return value


def encode(value: JSONObject) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def fixture_request(canonical: JSONObject | None = None, *, task: str = "1.02",
                    role: str = "executor", budget: int = 8192) -> JSONObject:
    """Construct a standalone CLI input from synthetic normalized records."""
    current = packet_fixture() if canonical is None else canonical
    return {
        "version": 1, "operation": "project", "change": current["change"], "scope": current["scope"],
        "snapshot": sha256(b"bridge.project.canonical.v1\0" + encode(current)).hexdigest(),
        "task": task, "role": role, "inputs": {"canonical": current, "budget_bytes": budget},
    }


def packet_fixture() -> JSONObject:
    def assign(actor: str, profile: str, skill: str, tool: str) -> JSONObject:
        return {
            "actor": actor, "session": actor + "-round1",
            "profile": {"key": profile, "resolution": "preferred", "model": "fixture#medium"},
            "outcome": f"Complete the {profile} obligation.", "none_reason": None,
            "skills": [skill], "optional_skills": [], "tools": [tool],
            "proof_commands": [["python3", "-m", "unittest", "test_limit"]],
        }

    trace: JSONObject = {
        "requirement": "REQ-COUNTER", "requirement_reference": "spec.md#counter",
        "decision": "DEC-LIMIT", "decision_reference": "design.md#limit",
        "decision_text": "Accept counts at most 100; reject counts above 100.",
        "rule": "BR-LIMIT", "status": "approved",
        "scenarios": [
            {"id": "AC-AT", "when": "The consumer receives count 100.", "then": "Accept 100."},
            {"id": "AC-OVER", "when": "The consumer receives count 101.", "then": "Reject 101."},
        ],
    }
    target: JSONObject = {
        "mark": " ", "depends": ["1.1"], "needs": {"1.1": "count-fixture"},
        "produces": "reviewed-limit", "outcome": "Enforce the approved count boundary.",
        "writes": ["counter.py", "tests/test_limit.py"], "exclusions": ["decisions"],
        "resources": ["fixture:counter"],
        "stop": "Stop when the fixture or decision is missing.",
        "resume": "Restore the accepted fixture and regenerate.",
        "author": {"actor": "planner", "session": "planning-round1"},
        "roles": {
            "executor": assign("builder", "implementation", "global:tdd", "edit"),
            "reviewer": assign("critic", "review", "global:independent-review", "read"),
            "qa": assign("tester", "qa", "global:acceptance", "test"),
        },
        "traces": [trace], "references": ["plan.md#boundary", "tasks.md#boundary"],
    }
    producer = deepcopy(target)
    producer.update(mark="x", depends=[], needs={}, produces="count-fixture",
                    outcome="Freeze the count fixture.", writes=["fixtures/count.json"], resources=[])
    return {
        "version": 1, "change": "counter-fixture", "scope": "rehearsal", "repository": "fixture-repo",
        "location": "openspec/changes/counter-fixture", "artifact_owner": "fixture-maintainer",
        "artifact_mode": "openspec-managed",
        "artifacts": {
            path: {"sha256": digit * 64, "mode": "100644"}
            for path, digit in (
                ("plan.md", "1"), ("tasks.md", "2"), ("spec.md", "3"), ("design.md", "4"),
                ("fixtures/count.json", "5"),
            )
        },
        "source_pins": {"schema-bundle": "6" * 64, "skill-catalog": "7" * 64},
        "tasks": {"1.1": producer, "1.02": target},
        "rule_holds": {}, "decision_holds": {},
        "accepted_outputs": {
            "1.1": {"output": "count-fixture", "sha256": "5" * 64, "reference": "fixtures/count.json"},
        },
    }


def task_data(canonical: JSONObject, task: str = "1.02") -> JSONObject:
    return object_value(object_value(canonical["tasks"])[task])


def role_data(canonical: JSONObject, role: str) -> JSONObject:
    return object_value(object_value(task_data(canonical)["roles"])[role])


def evidence_fixture() -> JSONObject:
    canonical = packet_fixture()
    tasks = object_value(canonical["tasks"])
    tasks["2.0"] = dict(task_data(canonical, "1.1"), produces="other-input", writes=[])
    tasks["1.0"] = dict(task_data(canonical), depends=["2.0"], needs={"2.0": "other-input"},
                        produces="other-result", writes=[])
    return canonical


def accept(canonical: JSONObject, task: str, output: str) -> None:
    object_value(canonical["accepted_outputs"])[task] = {
        "output": output, "sha256": "5" * 64, "reference": "fixtures/count.json",
    }


def selection_fixture() -> JSONObject:
    canonical = packet_fixture()
    role_data(canonical, "reviewer").update(
        outcome="Review payment integration.", skills=["global:payment-integration"],
    )
    role_data(canonical, "qa").update(
        outcome="Compare normalized totals.", skills=[],
        none_reason="The fixture supplies both already-normalized values.",
    )
    return canonical


def replace_at(raw: JSONObject, path: tuple[str, ...], replacement: JSONValue) -> None:
    for name in path[:-1]:
        raw = object_value(raw[name])
    raw[path[-1]] = replacement


class PacketTest(unittest.TestCase):
    def run_request(self, raw: JSONObject) -> tuple[int, JSONObject]:
        with TemporaryDirectory() as scratch:
            cwd = Path(scratch)
            (cwd / "bridge.py").write_text("raise AssertionError('consumer code ran')\n", encoding="utf-8")
            before = sorted(cwd.iterdir())
            result = command(json.dumps(raw), cwd)
            self.assertEqual(result.stderr, "")
            self.assertEqual(sorted(cwd.iterdir()), before)
        return result.returncode, object_value(cast(object, json.loads(result.stdout)))

    def packet(self, raw: JSONObject) -> JSONObject:
        code, result = self.run_request(raw)
        self.assertEqual((code, result["decision"]), (0, "ok"), result)
        self.assertIs(result["execution_authorized"], False)
        self.assertEqual(result["reasons"], [])
        self.assertEqual(object_value(result["data"])["qualification"], "structural_only")
        return object_value(result["packet"])

    def refused(self, raw: JSONObject, reason: str, field: str | None = None) -> None:
        code, result = self.run_request(raw)
        self.assertEqual((code, result["decision"]), (1, "error"), result)
        self.assertIs(result["execution_authorized"], False)
        self.assertIsNone(result["packet"])
        self.assertIsNone(result["data"])
        diagnostic = object_value(list_value(result["reasons"])[0])
        self.assertEqual(diagnostic["code"], reason, diagnostic)
        if field is not None:
            self.assertEqual(diagnostic["field"], field)

    def test_ac_packet_clean(self) -> None:
        packet = self.packet(fixture_request())
        self.assertEqual((packet["task"], packet["role"]), ("1.02", "executor"))
        self.assertEqual(packet["outcome"], "Enforce the approved count boundary.")
        self.assertEqual(packet["writes"], ["counter.py", "tests/test_limit.py"])
        self.assertEqual(packet["exclusions"], ["decisions"])
        self.assertEqual(packet["resources"], ["fixture:counter"])
        self.assertEqual(packet["stop"], "Stop when the fixture or decision is missing.")
        self.assertEqual(packet["resume"], "Restore the accepted fixture and regenerate.")
        self.assertEqual(packet["references"], ["plan.md#boundary", "tasks.md#boundary"])
        trace = object_value(list_value(packet["traces"])[0])
        self.assertEqual(
            (trace["requirement"], trace["decision"], trace["decision_reference"], trace["decision_text"]),
            ("REQ-COUNTER", "DEC-LIMIT", "design.md#limit", "Accept counts at most 100; reject counts above 100."),
        )
        self.assertEqual({object_value(case)["when"]: object_value(case)["then"]
                          for case in list_value(trace["scenarios"])}, {
            "The consumer receives count 100.": "Accept 100.",
            "The consumer receives count 101.": "Reject 101.",
        })
        evidence = object_value(list_value(packet["upstream"])[0])
        self.assertEqual((evidence["task"], evidence["output"], evidence["sha256"]),
                         ("1.1", "count-fixture", "5" * 64))
        self.assertNotIn("Freeze the count fixture", encode(packet).decode("ascii"))
        for role, skill, tool in (("reviewer", "global:independent-review", "read"),
                                  ("qa", "global:acceptance", "test")):
            with self.subTest(role=role):
                view = self.packet(fixture_request(role=role))
                self.assertEqual(view["writes"], [])
                self.assertEqual(view["skills"], [skill])
                self.assertEqual(view["tools"], [tool])
                self.assertEqual(view["proof_commands"], [["python3", "-m", "unittest", "test_limit"]])
                self.assertNotIn("global:tdd", encode(view).decode("ascii"))
                self.assertNotIn("builder", encode(view).decode("ascii"))

    def test_ac_packet_stale(self) -> None:
        raw = fixture_request()
        changes: tuple[tuple[tuple[str, ...], JSONValue], ...] = (
            (("location",), "openspec/changes/moved"),
            (("repository",), "different-repository"),
            (("artifact_owner",), "other-owner"),
            (("artifact_mode",), "standalone"),
            (("artifacts", "plan.md", "mode"), "100755"),
            (("artifacts", "spec.md", "sha256"), "0" * 64),
            (("accepted_outputs", "1.1", "sha256"), "0" * 64),
            (("rule_holds",), {"1.02": "rule-pending"}),
            (("decision_holds",), {"1.1": "operator-hold"}),
            (("source_pins", "schema-bundle"), "0" * 64),
            (("tasks", "1.02", "roles", "reviewer", "profile", "model"), "other#high"),
            (("tasks", "1.02", "roles", "executor", "session"), "new-executor-session"),
        )
        for path, value in changes:
            with self.subTest(path=path):
                stale = deepcopy(raw)
                replace_at(stale, ("inputs", "canonical", *path), value)
                self.refused(stale, "stale_snapshot")
        self.refused(fixture_request(budget=1), "budget_exceeded")

    def test_packet_budget_never_truncates_essential_context(self) -> None:
        packet = self.packet(fixture_request())
        size = len(encode(packet))
        self.assertEqual(self.packet(fixture_request(budget=size)), packet)
        self.refused(fixture_request(budget=size - 1), "budget_exceeded")

    def test_projection_honors_holds_and_exact_accepted_needs(self) -> None:
        cases: tuple[tuple[tuple[str, ...], JSONValue, str], ...] = (
            (("rule_holds",), {"1.1": "pending-rule"}, "policy_blocked"),
            (("decision_holds",), {"1.1": "pending-decision"}, "policy_blocked"),
            (("accepted_outputs",), {}, "policy_blocked"),
            (("accepted_outputs", "1.1", "output"), "wrong-output", "invalid_input"),
            (("accepted_outputs", "1.1", "sha256"), "9" * 64, "invalid_input"),
            (("tasks", "1.1", "mark"), "~", "invalid_input"),
            (("tasks", "1.02", "needs", "1.1"), "wrong-output", "invalid_input"),
            (("tasks", "1.02", "traces"), [], "invalid_input"),
        )
        for path, value, reason in cases:
            with self.subTest(path=path):
                canonical = packet_fixture()
                replace_at(canonical, path, value)
                self.refused(fixture_request(canonical), reason)

    def test_marked_claims_reserve_ancestor_paths_even_when_held(self) -> None:
        canonical = packet_fixture()
        task_data(canonical)["writes"] = ["src/counter.py"]
        other = deepcopy(task_data(canonical))
        other.update(mark="~", depends=[], needs={}, writes=["src"], resources=[])
        object_value(canonical["tasks"])["2.1"] = other
        canonical["decision_holds"] = {"2.1": "needs-review"}
        self.refused(fixture_request(canonical), "policy_blocked")

    def test_front_recomposes_after_earlier_contender_is_held(self) -> None:
        canonical = packet_fixture()
        other = deepcopy(task_data(canonical))
        other.update(depends=[], needs={}, writes=[])
        object_value(canonical["tasks"])["1.0"] = other
        self.refused(fixture_request(canonical), "policy_blocked")
        canonical["decision_holds"] = {"1.0": "needs-review"}
        self.assertEqual(self.packet(fixture_request(canonical))["task"], "1.02")

    def test_unaccepted_contender_does_not_reserve_pending_resource(self) -> None:
        canonical = evidence_fixture()
        for mode in ("withheld", "restored", "marked"):
            with self.subTest(mode=mode):
                current = deepcopy(canonical)
                if mode == "withheld":
                    self.assertEqual(self.packet(fixture_request(current))["task"], "1.02")
                    self.refused(fixture_request(current, task="1.0"), "policy_blocked",
                                 "inputs.canonical.accepted_outputs")
                else:
                    if mode == "restored":
                        accept(current, "2.0", "other-input")
                        contender = self.packet(fixture_request(current, task="1.0"))
                        self.assertEqual(object_value(list_value(contender["upstream"])[0])["task"], "2.0")
                    else:
                        task_data(current, "1.0")["mark"] = "~"
                    self.refused(fixture_request(current), "policy_blocked", "task")

    def test_missing_acceptance_holds_descendants_even_with_accepted_direct_output(self) -> None:
        canonical = evidence_fixture()
        task_data(canonical, "1.0")["mark"] = "x"
        task_data(canonical).update(depends=["1.0"], needs={"1.0": "other-result"})
        accept(canonical, "1.0", "other-result")
        self.refused(fixture_request(canonical), "policy_blocked", "task")
        accept(canonical, "2.0", "other-input")
        packet = self.packet(fixture_request(canonical))
        self.assertEqual(object_value(list_value(packet["upstream"])[0])["task"], "1.0")

    def test_role_local_selection_retains_qa_obligation_with_justified_none(self) -> None:
        canonical = selection_fixture()
        for role, obligation, skills, reason in (
            ("qa", "Compare normalized totals.", [], "The fixture supplies both already-normalized values."),
            ("reviewer", "Review payment integration.", ["global:payment-integration"], None),
        ):
            with self.subTest(role=role):
                packet = self.packet(fixture_request(canonical, role=role))
                self.assertEqual(packet["outcome"], "Enforce the approved count boundary.")
                self.assertEqual((packet.get("role_outcome"), packet.get("none_reason")), (obligation, reason))
                self.assertEqual((packet["skills"], packet["optional_skills"]), (skills, []))
                self.assertNotIn("global:payment-integration" if role == "qa" else "already-normalized",
                                 encode(packet).decode("ascii"))

    def test_optional_only_selection_is_not_a_none_exemption(self) -> None:
        canonical = selection_fixture()
        role_data(canonical, "qa").update(none_reason=None, optional_skills=["global:ledger-aid"])
        packet = self.packet(fixture_request(canonical, role="qa"))
        self.assertEqual((packet.get("skills"), packet.get("optional_skills"), packet.get("none_reason")),
                         ([], ["global:ledger-aid"], None))
        self.assertEqual(packet["role_outcome"], "Compare normalized totals.")

    def test_incomplete_or_conflicting_role_selection_refuses_packet(self) -> None:
        for change, code, field in (
            ("missing-rationale", "missing_input", "none_reason"),
            ("blank-rationale", "invalid_input", "none_reason"),
            ("role-outcome-missing", "missing_input", "outcome"),
            ("skills-absent", "missing_input", "skills"),
            ("none-with-required", "invalid_input", "none_reason"),
            ("none-with-optional", "invalid_input", "none_reason"),
            ("duplicate-declaration", "invalid_input", "optional_skills"),
        ):
            with self.subTest(change=change):
                canonical = selection_fixture()
                qa = role_data(canonical, "qa")
                if change == "missing-rationale":
                    del qa["none_reason"]
                elif change == "blank-rationale":
                    qa["none_reason"] = "   "
                elif change == "role-outcome-missing":
                    del qa["outcome"]
                elif change == "skills-absent":
                    del qa["skills"]
                elif change == "none-with-required":
                    qa["skills"] = ["global:totals"]
                elif change == "none-with-optional":
                    qa["optional_skills"] = ["global:ledger-aid"]
                else:
                    qa.update(none_reason=None, skills=["global:totals"], optional_skills=["global:totals"])
                self.refused(fixture_request(canonical, role="qa"), code, f"inputs.canonical.tasks.roles.qa.{field}")

    def test_selection_context_is_snapshot_bound_bounded_and_revalidated(self) -> None:
        canonical = selection_fixture()
        raw = fixture_request(canonical, role="qa")
        packet = self.packet(raw)
        size = len(encode(packet))
        exact = fixture_request(canonical, role="qa", budget=size)
        inputs = object_value(exact["inputs"])
        inputs["packet"] = packet
        self.assertEqual(self.packet(exact), packet)
        inputs["budget_bytes"] = size - 1
        self.refused(exact, "budget_exceeded")
        inputs["budget_bytes"] = size
        edited = dict(packet, none_reason="Use a rationale that did not come from selection.")
        inputs["packet"] = edited
        self.refused(exact, "invalid_input", "inputs.packet")
        for key, change in (("outcome", "Compare the normalized payment totals."),
                            ("none_reason", "The two fixture outputs have already been normalized.")):
            with self.subTest(key=key):
                current = deepcopy(canonical)
                role_data(current, "qa")[key] = change
                stale_request = fixture_request(current, role="qa")
                stale_request["snapshot"] = raw["snapshot"]
                self.refused(stale_request, "stale_snapshot", "snapshot")
                fresh_request = fixture_request(current, role="qa")
                object_value(fresh_request["inputs"])["packet"] = packet
                self.refused(fresh_request, "stale_snapshot", "inputs.packet.snapshot")

    def test_skill_ids_use_catalog_origin_and_length_boundaries(self) -> None:
        limit = "a" * 64 + ":Finance_1/+Checks.2/"
        limit += "x" * (512 - len(limit))
        for item in ("GLOBAL:example", "1:a", "a" * 65 + ":example", limit + "x",
                     "global:tools/../check", "global:name\n"):
            with self.subTest(item=item):
                canonical = packet_fixture()
                role_data(canonical, "reviewer")["skills"] = [item]
                self.refused(fixture_request(canonical, role="reviewer"), "invalid_input",
                             "inputs.canonical.tasks.roles.reviewer.skills")
        canonical = packet_fixture()
        role_data(canonical, "reviewer")["skills"] = ["g:Name", "global-2:tools/_check", limit]
        packet = self.packet(fixture_request(canonical, role="reviewer"))
        self.assertEqual(packet["skills"], ["g:Name", "global-2:tools/_check", limit])

    def test_reviewer_must_differ_from_both_executor_and_author(self) -> None:
        for key, value in (("actor", "builder"), ("session", "planning-round1")):
            with self.subTest(key=key):
                canonical = packet_fixture()
                replace_at(task_data(canonical), ("roles", "reviewer", key), value)
                self.refused(fixture_request(canonical, role="reviewer"), "policy_blocked")

    def test_literal_ids_and_cli_native_packet_validation_agree(self) -> None:
        self.refused(fixture_request(task="1.2"), "invalid_input")
        raw = fixture_request(role="reviewer")
        packet = self.packet(raw)
        from bridge.cli import dispatch
        from bridge.projection import handle_project, snapshot_id

        self.assertEqual(raw["snapshot"], snapshot_id(packet_fixture()))
        native = dispatch(raw, handlers={"project": handle_project})
        self.assertEqual(native, self.run_request(raw)[1])
        inputs = object_value(raw["inputs"])
        inputs["packet"] = packet
        self.assertEqual(self.packet(raw), packet)
        packet["writes"] = ["secret.py"]
        self.refused(raw, "invalid_input")
        inputs["packet"] = native["packet"]
        canonical = object_value(inputs["canonical"])
        canonical["artifact_owner"] = "new-owner"
        raw["snapshot"] = snapshot_id(canonical)
        self.refused(raw, "stale_snapshot")

    def test_caller_claims_cannot_supply_authority(self) -> None:
        raw = fixture_request()
        object_value(raw["inputs"])["trusted"] = True
        self.refused(raw, "unknown_field")
        canonical = packet_fixture()
        canonical["live_qualified"] = True
        self.refused(fixture_request(canonical), "unknown_field")

    def test_native_dispatch_does_not_import_consumer_graph_package(self) -> None:
        with TemporaryDirectory() as scratch:
            consumer = Path(scratch)
            package = consumer / "superpowers-bridge"
            package.mkdir()
            (package / "__init__.py").write_text("raise AssertionError('consumer graph imported')\n", encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-B", "-c",
                 "import json, sys; sys.path.insert(0, sys.argv[1]); "
                 "from bridge.cli import dispatch; from bridge.projection import handle_project; "
                 "print(json.dumps(dispatch(json.load(sys.stdin), handlers={'project': handle_project})))",
                 str(ROOT)],
                input=json.dumps(fixture_request()), encoding="utf-8", cwd=consumer, capture_output=True,
                check=False, timeout=10,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            native = object_value(cast(object, json.loads(completed.stdout)))
            self.assertEqual(native["packet"], self.packet(fixture_request()))
