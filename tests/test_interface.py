"""Offline BR-INTERFACE contrasts for the portable command and native callers."""

from __future__ import annotations

from collections.abc import Mapping
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, cast
import unittest

if TYPE_CHECKING:
    from bridge.cli import Outcome, Request

ROOT = Path(__file__).resolve().parents[1]
OPERATIONS = (
    "doctor", "classify", "inspect", "plan", "validate", "resolve",
    "project", "preflight", "candidate", "verify", "audit",
)
LITERAL_TASK_IDS = ("3.1", "1.1234567890123456789012345678901234567890", "1234567890123.1", "01.0000000000001")
MALFORMED_TASK_IDS = ("3.*", "-1.1", "1.", ".1", "1.2.3", "1.2\n", "１.２")


def request(operation: str) -> dict[str, object]:
    result: dict[str, object] = {
        "version": 1,
        "operation": operation,
        "change": "portable-bridge",
        "scope": "standalone",
        "snapshot": "fixture-1",
    }
    if operation in ("classify", "project"):
        result.update(task="3.1", role="reviewer")
    if operation == "classify":
        result["inputs"] = {"kind": "change"}
    return result


def command(
    raw: str, cwd: Path, *arguments: str, executable: Path = ROOT / "bin/bridge",
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [str(executable), *arguments], input=raw, encoding="utf-8",
            cwd=cwd, capture_output=True, check=False, timeout=10,
        )
    except FileNotFoundError as exc:
        return subprocess.CompletedProcess([str(executable)], 127, "", str(exc))


def core_fixture(root: Path) -> tuple[Path, Path]:
    """Copy the executable with only core modules, even after optional handlers ship."""
    bin_dir, package = root / "bin", root / "bridge"
    bin_dir.mkdir(parents=True)
    package.mkdir()
    launcher = bin_dir / "bridge"
    shutil.copy2(ROOT / "bin/bridge", launcher)
    for name in ("cli.py", "planning.py"):
        shutil.copyfile(ROOT / "bridge" / name, package / name)
    return launcher, package


def projected(req: Request) -> Outcome:
    from bridge.cli import OperationError, Outcome

    if req.inputs.get("accepted") is not True:
        raise OperationError("missing_input", "inputs.accepted", "Supply the accepted input.")
    return Outcome(
        provenance="fixture.project",
        data={"scope_checked": req.scope},
        packet={"task": req.task, "role": req.role, "snapshot": req.snapshot},
    )


class InterfaceTest(unittest.TestCase):
    def json_object(self, raw: object) -> Mapping[str, object]:
        if type(raw) is not dict:
            self.fail("Expected an object")
        result = cast(dict[object, object], raw)
        self.assertTrue(all(isinstance(key, str) for key in result))
        return cast(dict[str, object], result)

    def result(self, completed: subprocess.CompletedProcess[str]) -> Mapping[str, object]:
        self.assertEqual(completed.stderr, "")
        return self.json_object(cast(object, json.loads(completed.stdout)))

    def assert_failure(self, result: Mapping[str, object], decision: str, code: str, field: str) -> None:
        self.assertEqual(result["version"], 1)
        self.assertEqual(result["decision"], decision)
        self.assertFalse(result["execution_authorized"])
        self.assertIsNone(result["packet"])
        self.assertIsNone(result["data"])
        reasons = result["reasons"]
        if type(reasons) is not list:
            self.fail("Expected structured reasons")
        entries = cast(list[object], reasons)
        self.assertEqual(len(entries), 1)
        reason = self.json_object(entries[0])
        self.assertEqual((reason["code"], reason["field"]), (code, field))
        self.assertTrue(reason["message"])

    def test_ac_interface_same(self) -> None:
        raw = request("classify")
        with TemporaryDirectory() as scratch:
            cwd = Path(scratch)
            # A consumer directory must not participate in package discovery.
            (cwd / "bridge.py").write_text("raise AssertionError('consumer imported')\n", encoding="utf-8")
            before = sorted(cwd.rglob("*"))
            completed = command(json.dumps(raw), cwd)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            cli = self.result(completed)
            human = command(json.dumps(raw), cwd, "--format", "text")
            self.assertEqual(human.returncode, 0, human.stderr)
            self.assertTrue(human.stdout.startswith("classify: ok\n"))
            self.assertEqual(sorted(cwd.rglob("*")), before)
        from bridge.cli import dispatch, exit_status

        native = dispatch(raw)
        self.assertEqual(exit_status(native), 0)
        self.assertEqual(cli, native)
        self.assertEqual(
            (native["change"], native["scope"], native["snapshot"], native["task"], native["role"]),
            ("portable-bridge", "standalone", "fixture-1", "3.1", "reviewer"),
        )
        self.assertEqual(native["data"], {
            "route": "FOCUSED", "operation": None, "work": "test-first", "stop_at": None,
        })
        self.assertFalse(native["execution_authorized"])
        self.assertIsNone(native["packet"])
        self.assertEqual(native["provenance"], "bridge.planning")

    def test_ac_interface_error(self) -> None:
        cases: tuple[tuple[dict[str, object], str, str, str], ...] = (
            (request("./project-command"), "error", "unsupported_operation", "operation"),
            (dict(request("project"), role=None), "error", "missing_input", "role"),
            (dict(request("project"), role="all"), "error", "invalid_input", "role"),
            *(
                (dict(request("project"), task=task), "error", "invalid_input", "task")
                for task in MALFORMED_TASK_IDS
            ),
            (dict(request("project"), snapshot=None), "error", "missing_input", "snapshot"),
            (dict(request("classify"), inputs={}), "error", "missing_input", "inputs.kind"),
            (dict(request("plan"), execution_authorized=True), "error", "unknown_field", "request"),
            (dict(request("plan"), version=True), "error", "invalid_input", "version"),
            (dict(request("plan"), version=2), "error", "unsupported_version", "version"),
            *(
                (request(op), "unavailable", "operation_unavailable", "operation")
                for op in OPERATIONS if op != "classify"
            ),
        )
        with TemporaryDirectory() as scratch:
            cwd = Path(scratch)
            launcher, _ = core_fixture(cwd / "distribution")
            (cwd / "project-command").write_text("#!/bin/sh\n: > invoked\n", encoding="utf-8")
            (cwd / "project-command").chmod(0o700)
            before = sorted(cwd.rglob("*"))
            for raw, decision, code, field in cases:
                with self.subTest(raw=raw):
                    completed = command(json.dumps(raw), cwd, executable=launcher)
                    self.assertEqual(completed.returncode, 1, completed.stderr)
                    result = self.result(completed)
                    self.assert_failure(result, decision, code, field)
                    from bridge.cli import dispatch

                    self.assertEqual(result, dispatch(raw))
            self.assertEqual(sorted(cwd.rglob("*")), before)

    def test_schema_task_pattern_accepts_only_literal_ids(self) -> None:
        schema = self.json_object(cast(object, json.loads((ROOT / "bridge/envelope.schema.json").read_text(encoding="utf-8"))))
        task_definition = self.json_object(self.json_object(schema["$defs"])["task"])
        pattern = task_definition["pattern"]
        if not isinstance(pattern, str):
            self.fail("The task definition must provide a string pattern")
        # JSON Schema pattern matching searches, rather than full-matching.
        for task in LITERAL_TASK_IDS:
            with self.subTest(task=task):
                self.assertIsNotNone(re.search(pattern, task))
        for task in MALFORMED_TASK_IDS:
            with self.subTest(task=task):
                self.assertIsNone(re.search(pattern, task))

    def test_malformed_json_returns_a_negative_envelope(self) -> None:
        cases = (
            '{"version":1,"version":2}',
            json.dumps(request("classify")).replace('"change"}', 'NaN}'),
            '{"version":',
        )
        with TemporaryDirectory() as scratch:
            for raw in cases:
                with self.subTest(raw=raw):
                    completed = command(raw, Path(scratch))
                    self.assertEqual(completed.returncode, 1, completed.stderr)
                    self.assert_failure(self.result(completed), "error", "invalid_json", "request")

    def test_trusted_project_never_yields_a_packet_on_error(self) -> None:
        from bridge.cli import dispatch

        raw = request("project")
        rejected = dispatch(raw, handlers={"project": projected})
        self.assert_failure(rejected, "error", "missing_input", "inputs.accepted")
        raw["inputs"] = {"accepted": True}
        result = dispatch(raw, handlers={"project": projected})
        self.assertEqual(result["decision"], "ok")
        self.assertEqual(result["packet"], {"task": "3.1", "role": "reviewer", "snapshot": "fixture-1"})
        self.assertFalse(result["execution_authorized"])

    def test_cli_binds_only_named_package_handlers(self) -> None:
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            consumer = root / "consumer"
            (consumer / "bridge").mkdir(parents=True)
            self.assertTrue((ROOT / "bin/bridge").is_file(), "Bridge launcher is required for package parity")
            launcher, package = core_fixture(root)
            (consumer / "bridge/__init__.py").write_text(
                "raise AssertionError('consumer package imported')\n", encoding="utf-8",
            )
            (package / "doctor.py").write_text(
                "from bridge.cli import Outcome\n"
                "def handle_doctor(request):\n"
                "    return Outcome(provenance='fixture.doctor', data={'change': request.change})\n",
                encoding="utf-8",
            )
            (package / "projection.py").write_text(
                "from bridge.cli import OperationError, Outcome\n"
                "def handle_project(req):\n"
                "    if req.inputs.get('accepted') is not True:\n"
                "        raise OperationError('missing_input', 'inputs.accepted', 'Supply the accepted input.')\n"
                "    return Outcome(provenance='fixture.project', data={'scope_checked': req.scope},\n"
                "                   packet={'task': req.task, 'role': req.role, 'snapshot': req.snapshot})\n",
                encoding="utf-8",
            )
            before = sorted(root.rglob("*"))
            doctor = command(json.dumps(dict(request("doctor"), change=None)), consumer, executable=launcher)
            self.assertEqual(doctor.returncode, 0, doctor.stderr)
            self.assertEqual(self.result(doctor)["data"], {"change": None})
            from bridge.cli import dispatch

            for task in LITERAL_TASK_IDS:
                project = dict(request("project"), task=task, inputs={"accepted": True})
                native = dispatch(project, handlers={"project": projected})
                with self.subTest(task=task, caller="native"):
                    self.assertEqual(native["decision"], "ok", native)
                    self.assertEqual(native["task"], task)
                    self.assertEqual(self.json_object(native["packet"])["task"], task)
                with self.subTest(task=task, caller="cli"):
                    completed = command(json.dumps(project), consumer, executable=launcher)
                    cli = self.result(completed)
                    self.assertEqual(completed.returncode, 0, cli)
                    self.assertEqual(cli, native)
            self.assertEqual(sorted(root.rglob("*")), before)

    def test_planning_cannot_route_to_another_operation(self) -> None:
        from bridge.cli import Outcome, dispatch

        called: list[str] = []

        def plan(req: Request) -> Outcome:
            called.append(req.operation)
            return Outcome(provenance="fixture.plan", data={"state": "planned"})

        def apply(_req: Request) -> Outcome:
            self.fail("Planning must not invoke the preflight handler")

        raw = dict(request("plan"), inputs={"operation": "preflight"})
        result = dispatch(raw, handlers={"plan": plan, "preflight": apply})
        self.assertEqual(result["decision"], "ok")
        self.assertEqual(called, ["plan"])
        self.assertFalse(result["execution_authorized"])
        self.assertIsNone(result["packet"])
