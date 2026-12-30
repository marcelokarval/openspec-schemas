"""Offline, normalized observations at the real Bridge doctor's query boundary."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from typing import cast
import unittest

from bridge.cli import JSONObject, JSONValue, dispatch

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "/fixture/project"
CHANGE = PROJECT + "/openspec/changes/example"
USER_SCHEMA = "/fixture/config/openspec/schemas/superpowers-bridge/schema.yaml"
PROJECT_SCHEMA = PROJECT + "/openspec/schemas/superpowers-bridge/schema.yaml"
PIN = "a" * 40
SCHEMA_BYTES = "b" * 64
INPUT = "c" * 64
SNAPSHOT = "d" * 64


def request(mode: str, **inputs: JSONValue) -> JSONObject:
    return {
        "version": 1, "operation": "doctor", "scope": "diagnosis", "change": "example",
        "snapshot": SNAPSHOT, "inputs": {"mode": mode, **inputs},
    }


def installation(
    *, project: str | None = PROJECT, explicit: str | None = None, change: str | None = None,
    default: str | None = "superpowers-bridge", engine: str = "spec-driven",
    effective: str = "superpowers-bridge", path: str = USER_SCHEMA, source: str = "user",
    other: JSONObject | None = None,
) -> JSONObject:
    resolved: JSONObject = {"name": effective, "path": path, "sha256": SCHEMA_BYTES}
    candidates: list[JSONValue] = [{"source": source, "path": path}]
    if other is not None:
        candidates.append(other)
    return {
        "project_root": project, "explicit": explicit, "change": change, "project": default, "engine": engine,
        "status": None if project is None else {"schemaName": effective, "changeRoot": CHANGE},
        "which": {**resolved, "source": source}, "validate": {**resolved, "passed": True}, "candidates": candidates,
        "cli_version": "2.4.2",
        "bundle": None if effective != "superpowers-bridge" else {
            **resolved, "version": "2.2.0", "schema_version": "2", "pin": PIN,
            "review_pins": {"openspec": "2.4.1", "superpowers": "v7.1.0"},
        },
    }


def structure(*, rule: str = "not-applicable", task_source: str = CHANGE + "/tasks.md") -> JSONObject:
    return {
        "snapshot": SNAPSHOT, "input_sha256": INPUT, "current_input_sha256": INPUT, "task_source": task_source,
        "task": "pass", "skill": "pass", "rule": rule,
        "coverage": "planned", "marked": True, "require_skills": True, "require_coverage": True,
    }


def managed() -> JSONObject:
    output_paths: list[JSONValue] = [f"{CHANGE}/{name}.md" for name in (
        "brainstorm", "proposal", "design", "tasks", "plan",
    )]
    output_paths.append(CHANGE + "/specs/demo/spec.md")
    binding: JSONObject = {
        "root": PROJECT, "change_id": "example", "change_path": CHANGE, "schema": "superpowers-bridge",
        "schema_origin": "user", "bundle_path": USER_SCHEMA.rsplit("/", 1)[0],
        "bundle_version": "2.2.0", "schema_version": "2", "bundle_pin": PIN, "owner": "maintainer",
        "output_paths": output_paths, "task_index": CHANGE + "/tasks.md",
    }
    discovery: JSONObject = {
        "binding": binding, "editable_indexes": [CHANGE + "/tasks.md"], "observation_id": "first",
        "reference": {
            "path": binding["bundle_path"], "version": "2.2.0", "schema_version": "2", "pin": PIN,
        },
    }
    plan: JSONObject = {
        "input_sha256": INPUT, "snapshot": SNAPSHOT, "change_id": "example", "rules": ["BR-RULE"], "holds": [],
    }
    artifacts: JSONObject = {
        role: "done" for role in ("brainstorm", "proposal", "design", "specs", "tasks", "plan")
    }
    return {
        "before": discovery, "after": {**discovery, "observation_id": "second"}, "listed_change_ids": ["example"],
        "native": {"apply_requires": ["plan"], "artifacts": {**artifacts, "verify": "ready"},
                   "is_planning_complete": False, "root": PROJECT, "change_path": CHANGE,
                   "schema": "superpowers-bridge"},
        "plan": plan, "fresh_read": plan,
        "strict": {"binding": binding, "input_sha256": INPUT, "passed": True, "strict": True,
                   "validator": "openspec-validate"},
        "bridge": {"binding": binding, "input_sha256": INPUT, "passed": True, "marked": True,
                   "require_skills": True, "require_coverage": True, "validator": "bridge-planning"},
    }


class DoctorTest(unittest.TestCase):
    def query(self, raw: JSONObject) -> Mapping[str, object]:
        with TemporaryDirectory() as scratch:
            cwd = Path(scratch)
            (cwd / "untrusted-command").write_text("#!/bin/sh\n: > invoked\n", encoding="utf-8")
            (cwd / "untrusted-command").chmod(0o700)
            response = subprocess.run(
                [str(ROOT / "bin/bridge")], cwd=cwd, input=json.dumps(raw), encoding="utf-8",
                capture_output=True, check=False, timeout=10,
            )
            self.assertEqual(sorted(p.name for p in cwd.iterdir()), ["untrusted-command"])
        self.assertEqual(response.stderr, "")
        cli = cast(dict[str, object], json.loads(response.stdout))
        self.assertEqual(response.returncode, 0, cli)
        self.assertIsNotNone(importlib.util.find_spec("bridge.doctor"), "Doctor handler is not installed")
        from bridge.doctor import handle_doctor

        self.assertEqual(cli, dispatch(raw, handlers={"doctor": handle_doctor}))
        self.assertFalse(cli["execution_authorized"])
        self.assertIsNone(cli["packet"])
        self.assertEqual(cli["provenance"], "bridge.doctor")
        return cast(dict[str, object], cli["data"])

    def test_ac_install_default_reports_resolved_bundle_not_an_adapter(self) -> None:
        data = self.query(request("standalone", installation=installation()))
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual((schema["selection_source"], schema["schema_source"]), ("project", "user"))
        self.assertEqual(schema["schema_path"], USER_SCHEMA)
        self.assertEqual(schema["schema_validation"], "pass")
        self.assertEqual(
            (schema["bundle_version"], schema["schema_version"], schema["cli_version"]),
            ("2.2.0", "2", "2.4.2"),
        )
        self.assertEqual(schema["review_pins"], {"openspec": "2.4.1", "superpowers": "v7.1.0"})
        self.assertEqual(data["adapter_qualification"], "not-assessed")

    def test_ac_install_shadow_resolves_change_explicit_engine_and_project_directory(self) -> None:
        package = "/fixture/package/other/schema.yaml"
        for observed, selection, source, effective in (
            (installation(change="other", effective="other", path=package, source="package"),
             "change", "package", "other"),
            (installation(explicit="superpowers-bridge", change="other", path=PROJECT_SCHEMA, source="project",
                          other={"source": "user", "path": USER_SCHEMA}),
             "explicit", "project", "superpowers-bridge"),
            (installation(project=None, default=None, effective="spec-driven", source="package",
                          path="/fixture/package/spec-driven/schema.yaml"),
             "engine", "package", "spec-driven"),
        ):
            with self.subTest(selection=selection):
                data = self.query(request("standalone", installation=observed))
                schema = cast(dict[str, object], data["installation"])
                self.assertEqual((schema["selection_source"], schema["schema_source"]), (selection, source))
                self.assertEqual(schema["schema_name"], effective)
                self.assertEqual(schema["schema_validation"], "pass")
                if selection == "engine":
                    self.assertEqual(schema["project"], "absent")
                if selection == "explicit":
                    self.assertEqual(schema["shadowed_paths"], [USER_SCHEMA])

    def test_ac_install_shadow_does_not_accept_stale_native_status_or_validation(self) -> None:
        observed = installation(change="other", effective="other", path="/fixture/package/other/schema.yaml",
                                source="package")
        observed["status"] = {"schemaName": "superpowers-bridge", "changeRoot": CHANGE}
        observed["validate"] = {"name": "other", "path": USER_SCHEMA, "sha256": SCHEMA_BYTES, "passed": True}
        data = self.query(request("standalone", installation=observed))
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual(schema["selection_source"], "change")
        self.assertEqual(schema["schema_validation"], "mismatch")
        self.assertIn("status.schemaName", cast(list[str], schema["issues"]))
        self.assertIn("validate.identity", cast(list[str], schema["issues"]))

    def test_ac_diagnosis_local_keeps_structural_success_and_pending_import_separate(self) -> None:
        artifacts: JSONObject = {"owner": "maintainer", "task_source": "/fixture/standalone/tasks.md",
                                 "editable_sources": ["/fixture/standalone/tasks.md"]}
        for mode, expected in (("standalone", "unavailable"), ("import", "pending")):
            with self.subTest(mode=mode):
                data = self.query(request(
                    mode, artifacts=artifacts, structure=structure(task_source="/fixture/standalone/tasks.md"),
                ))
                self.assertEqual(data["mode"], mode)
                self.assertEqual(data["structural"], "pass")
                self.assertEqual(data["integration"], expected)
                self.assertEqual(data["owner"], "maintainer")
                self.assertEqual(data["task_source"], "/fixture/standalone/tasks.md")
                self.assertTrue(data["issues"])

    def test_ac_diagnosis_managed_reports_rediscovered_identity_without_grant(self) -> None:
        raw = request("openspec-managed", installation=installation(), structure=structure(rule="pass"),
                      managed=managed())
        data = self.query(raw)
        self.assertEqual((data["structural"], data["integration"], data["coverage"]),
                         ("pass", "integrated-planning", "planned"))
        self.assertEqual(data["native_status"], {
            "root": PROJECT, "changeRoot": CHANGE, "schemaName": "superpowers-bridge",
            "isPlanningComplete": False,
        })
        self.assertEqual(data["task_source"], CHANGE + "/tasks.md")
        self.assertEqual(data["bundle_pin"], PIN)
        self.assertEqual(data["planning_snapshot"], SNAPSHOT)

    def test_ac_diagnosis_managed_rejects_stale_validation_and_competing_sources(self) -> None:
        evidence = deepcopy(managed())
        cast(JSONObject, evidence["bridge"])["input_sha256"] = "0" * 64
        cast(JSONObject, evidence["after"])["editable_indexes"] = [CHANGE + "/tasks.md", "/fixture/other/tasks.md"]
        raw = request("openspec-managed", installation=installation(), managed=evidence,
                      structure=structure(rule="pass"))
        data = self.query(raw)
        self.assertEqual(data["integration"], "blocked")
        self.assertIn("bridge_planning.input_sha256", cast(list[str], data["issues"]))
        self.assertIn("editable_indexes", cast(list[str], data["issues"]))
        self.assertEqual(data["competing_sources"], ["/fixture/other/tasks.md"])

    def test_unknown_install_and_structure_are_not_pass(self) -> None:
        data = self.query(request("standalone"))
        self.assertEqual(data["structural"], "unknown")
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual(schema["schema_validation"], "unknown")
        self.assertEqual(schema["project"], "unknown")

    def test_installation_does_not_infer_an_unobserved_which_source(self) -> None:
        observed = installation()
        del cast(JSONObject, observed["which"])["source"]
        schema = cast(dict[str, object], self.query(request("standalone", installation=observed))["installation"])
        self.assertEqual(schema["schema_validation"], "unknown")
        self.assertIsNone(schema["schema_source"])

    def test_ac_diagnosis_local_rejects_changed_input_and_wrong_task_source(self) -> None:
        artifacts: JSONObject = {"owner": "maintainer", "task_source": "/fixture/standalone/tasks.md",
                                 "editable_sources": ["/fixture/standalone/tasks.md"]}
        for delta, issue in (
            ({"current_input_sha256": "0" * 64}, "structure.input_sha256"),
            ({"task_source": "/fixture/other/tasks.md"}, "structure.task_source"),
        ):
            with self.subTest(issue=issue):
                checked = structure(task_source="/fixture/standalone/tasks.md")
                checked.update(delta)
                data = self.query(request("standalone", artifacts=artifacts, structure=checked))
                self.assertEqual(data["structural"], "stale")
                self.assertEqual(data["coverage"], "unknown")
                self.assertIn(issue, cast(list[str], data["issues"]))

    def test_installation_checks_exact_schema_file_on_posix_and_windows(self) -> None:
        for path in (USER_SCHEMA, r"C:\Users\fixture\openspec\schemas\superpowers-bridge\schema.yaml"):
            with self.subTest(path=path):
                data = self.query(request("standalone", installation=installation(path=path)))
                schema = cast(dict[str, object], data["installation"])
                self.assertEqual(schema["schema_path"], path)
                self.assertEqual(schema["schema_validation"], "pass")

    def test_ac_install_default_rejects_wrong_winner_file_or_bundle_name(self) -> None:
        for path in (
            USER_SCHEMA.removesuffix("schema.yaml") + "draft.yaml",
            USER_SCHEMA.removesuffix("schema.yaml") + "VERSION",
            USER_SCHEMA.replace("/superpowers-bridge/", "/other/"),
            r"C:\Users\fixture\openspec\schemas\other\schema.yaml",
        ):
            with self.subTest(path=path):
                schema = cast(dict[str, object], self.query(request(
                    "standalone", installation=installation(path=path),
                ))["installation"])
                self.assertEqual(schema["schema_validation"], "mismatch")

    def test_ac_install_shadow_validates_lower_precedence_schema_file(self) -> None:
        observed = installation(path=PROJECT_SCHEMA, source="project", other={
            "source": "user", "path": USER_SCHEMA.removesuffix("schema.yaml") + "draft.yaml",
        })
        schema = cast(dict[str, object], self.query(request("standalone", installation=observed))["installation"])
        self.assertEqual(schema["schema_validation"], "mismatch")
        self.assertIn("candidates.path", cast(list[str], schema["issues"]))

    def test_ac_diagnosis_managed_does_not_integrate_a_non_schema_file(self) -> None:
        observed = installation(path=USER_SCHEMA.removesuffix("schema.yaml") + "draft.yaml")
        data = self.query(request("openspec-managed", installation=observed, managed=managed(),
                                  structure=structure(rule="pass")))
        self.assertEqual(data["integration"], "blocked")
        self.assertIn("installation.schema_path", cast(list[str], data["issues"]))

    def test_missing_project_root_is_not_the_same_as_checked_absence(self) -> None:
        for value, wanted in (("omit", "unknown"), (None, "mismatch")):
            with self.subTest(value=value):
                observed = installation()
                if value == "omit":
                    del observed["project_root"]
                else:
                    observed["project_root"] = value
                data = self.query(request("standalone", installation=observed))
                schema = cast(dict[str, object], data["installation"])
                self.assertEqual(schema["schema_validation"], wanted)
                issues = cast(list[str], schema["issues"])
                if value == "omit":
                    self.assertIn("collect.project_root", issues)
                    self.assertNotIn("status.changeRoot", issues)
                else:
                    self.assertIn("status.changeRoot", issues)

    def test_missing_candidates_are_not_a_source_conflict_but_empty_candidates_are(self) -> None:
        for missing, wanted in ((True, "unknown"), (False, "mismatch")):
            with self.subTest(missing=missing):
                observed = installation()
                if missing:
                    del observed["candidates"]
                else:
                    observed["candidates"] = []
                data = self.query(request("standalone", installation=observed))
                schema = cast(dict[str, object], data["installation"])
                self.assertEqual(schema["schema_validation"], wanted)
                issues = cast(list[str], schema["issues"])
                self.assertNotIn("which.source", issues)
                self.assertIn("collect.candidates" if missing else "candidates.which", issues)

    def test_missing_which_does_not_invent_conflicts_with_other_observations(self) -> None:
        observed = installation()
        del observed["which"]
        data = self.query(request("standalone", installation=observed))
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual(schema["schema_validation"], "unknown")
        issues = cast(list[str], schema["issues"])
        self.assertIn("collect.which", issues)
        for issue in ("validate.identity", "candidates.which", "bundle.identity"):
            with self.subTest(issue=issue):
                self.assertNotIn(issue, issues)

    def test_missing_which_does_not_mask_a_real_status_conflict(self) -> None:
        observed = installation()
        del observed["which"]
        cast(JSONObject, observed["status"])["schemaName"] = "other"
        data = self.query(request("openspec-managed", installation=observed, managed=managed(),
                                  structure=structure(rule="pass")))
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual(schema["schema_validation"], "mismatch")
        self.assertIn("status.schemaName", cast(list[str], schema["issues"]))
        self.assertEqual(data["integration"], "blocked")

    def test_missing_which_does_not_mask_a_real_validation_bundle_conflict(self) -> None:
        observed = installation()
        del observed["which"]
        cast(JSONObject, observed["bundle"])["sha256"] = "0" * 64
        data = self.query(request("standalone", installation=observed))
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual(schema["schema_validation"], "mismatch")
        self.assertIn("bundle.identity", cast(list[str], schema["issues"]))

    def test_managed_missing_which_reports_missing_installation_bindings(self) -> None:
        observed = installation()
        del observed["which"]
        data = self.query(request("openspec-managed", installation=observed, managed=managed(),
                                  structure=structure(rule="pass")))
        self.assertEqual(data["integration"], "blocked")
        issues = cast(list[str], data["issues"])
        self.assertIn("collect.installation.schema_path", issues)
        self.assertNotIn("installation.schema_path", issues)

    def test_absent_bundle_metadata_does_not_qualify_integration(self) -> None:
        observed = installation()
        del observed["bundle"]
        data = self.query(request("openspec-managed", installation=observed, managed=managed(),
                                  structure=structure(rule="pass")))
        schema = cast(dict[str, object], data["installation"])
        self.assertEqual(schema["schema_validation"], "pass")
        self.assertIsNone(schema["bundle_version"])
        self.assertIsNone(schema["bundle_pin"])
        self.assertIsNone(schema["review_pins"])
        self.assertIn("collect.bundle", cast(list[str], schema["issues"]))
        self.assertEqual(data["integration"], "blocked")

    def test_planning_coverage_cannot_be_complete_in_any_mode(self) -> None:
        for mode in ("standalone", "openspec-managed"):
            with self.subTest(mode=mode):
                checked = structure(rule="pass")
                checked["coverage"] = "complete"
                data = self.query(self.planning_request(mode, checked))
                self.assertEqual(data["coverage"], "unknown")
                self.assertNotEqual(data["structural"], "pass")
                self.assertNotEqual(data["integration"], "integrated-planning")
                self.assertIn("structure.coverage", cast(list[str], data["issues"]))

    def test_unbound_planning_coverage_is_not_planned(self) -> None:
        for mode in ("standalone", "openspec-managed"):
            for field in (
                "current_input_sha256", "task_source", "snapshot", "input_sha256", "task", "skill", "rule",
                "marked", "require_skills", "require_coverage",
            ):
                with self.subTest(mode=mode, field=field):
                    checked = structure(rule="pass")
                    del checked[field]
                    data = self.query(self.planning_request(mode, checked))
                    self.assertEqual(data["coverage"], "unknown")
                    self.assertNotEqual(data["structural"], "pass")
                    self.assertNotEqual(data["integration"], "integrated-planning")

    def test_missing_snapshot_does_not_hide_a_known_stale_digest(self) -> None:
        for mode in ("standalone", "openspec-managed"):
            with self.subTest(mode=mode):
                checked = structure(rule="pass")
                del checked["snapshot"]
                checked["current_input_sha256"] = "0" * 64
                data = self.query(self.planning_request(mode, checked))
                self.assertEqual(data["structural"], "stale")
                self.assertEqual(data["coverage"], "unknown")
                self.assertIn("structure.input_sha256", cast(list[str], data["issues"]))

    def test_missing_request_snapshot_does_not_bind_planning_coverage(self) -> None:
        for mode in ("standalone", "openspec-managed"):
            with self.subTest(mode=mode):
                raw = self.planning_request(mode, structure(rule="pass"))
                raw["snapshot"] = None
                data = self.query(raw)
                self.assertEqual(data["structural"], "unknown")
                self.assertEqual(data["coverage"], "unknown")

    def test_missing_structure_snapshot_does_not_hide_managed_snapshot_conflict(self) -> None:
        checked = structure(rule="pass")
        del checked["snapshot"]
        raw = self.planning_request("openspec-managed", checked)
        raw["snapshot"] = "0" * 64
        data = self.query(raw)
        self.assertEqual(data["structural"], "stale")
        self.assertEqual(data["coverage"], "unknown")
        self.assertIn("managed.snapshot", cast(list[str], data["issues"]))

    def test_managed_planning_coverage_requires_its_applicable_rule_check(self) -> None:
        data = self.query(self.planning_request("openspec-managed", structure(rule="not-applicable")))
        self.assertNotEqual(data["structural"], "pass")
        self.assertEqual(data["coverage"], "unknown")
        self.assertEqual(data["integration"], "blocked")

    def test_ac_diagnosis_managed_reports_native_artifacts_without_inventing_statuses(self) -> None:
        data = self.query(self.planning_request("openspec-managed", structure(rule="pass")))
        self.assertEqual(data.get("native_artifacts"), {
            "brainstorm": "done", "proposal": "done", "design": "done", "specs": "done",
            "tasks": "done", "plan": "done", "verify": "ready",
        })
        self.assertEqual(data["native_status"], {
            "root": PROJECT, "changeRoot": CHANGE, "schemaName": "superpowers-bridge",
            "isPlanningComplete": False,
        })
        self.assertEqual(data["integration"], "integrated-planning")

    def test_project_only_query_does_not_select_unbound_change_metadata(self) -> None:
        for explicit in (None, "superpowers-bridge"):
            with self.subTest(explicit=explicit):
                observed = installation(explicit=explicit, change="superpowers-bridge", default="other")
                observed["status"] = None
                raw = request("standalone", installation=observed)
                raw["change"] = None
                schema = cast(dict[str, object], self.query(raw)["installation"])
                self.assertEqual(schema["schema_validation"], "mismatch")
                self.assertEqual((schema["selection_source"], schema["schema_name"]),
                                 ("project", "other") if explicit is None else ("explicit", explicit))
                self.assertIn("change.unbound", cast(list[str], schema["issues"]))

    def test_project_only_query_with_no_change_metadata_can_resolve_a_project_default(self) -> None:
        observed = installation()
        observed["status"] = None
        raw = request("standalone", installation=observed)
        raw["change"] = None
        schema = cast(dict[str, object], self.query(raw)["installation"])
        self.assertEqual(schema["selection_source"], "project")
        self.assertEqual(schema["schema_validation"], "pass")

    def test_change_metadata_requires_status_for_the_requested_change(self) -> None:
        for change_root, wanted in ((None, "unknown"), (CHANGE + "-other", "mismatch")):
            with self.subTest(change_root=change_root):
                observed = installation(change="superpowers-bridge", default="other")
                observed["status"] = None if change_root is None else {
                    "schemaName": "superpowers-bridge", "changeRoot": change_root,
                }
                schema = cast(dict[str, object], self.query(request("standalone", installation=observed))["installation"])
                self.assertEqual(schema["schema_validation"], wanted)
                self.assertIsNone(schema["selection_source"])

    def test_project_winner_is_checked_against_root_even_without_candidates(self) -> None:
        windows_root = r"C:\Projects\fixture"
        windows_schema = windows_root + r"\openspec\schemas\superpowers-bridge\schema.yaml"
        for root, path, wanted in (
            (None, PROJECT_SCHEMA, "mismatch"),
            ("/fixture/other", PROJECT_SCHEMA, "mismatch"),
            ("omit", PROJECT_SCHEMA, "unknown"),
            (PROJECT, PROJECT_SCHEMA, "unknown"),
            (windows_root, windows_schema, "unknown"),
        ):
            with self.subTest(root=root):
                observed = installation(project=root, default=None, effective="superpowers-bridge",
                                        engine="superpowers-bridge", source="project", path=path)
                observed["status"] = None
                del observed["candidates"]
                if root == "omit":
                    del observed["project_root"]
                raw = request("standalone", installation=observed)
                raw["change"] = None
                schema = cast(dict[str, object], self.query(raw)["installation"])
                self.assertEqual(schema["schema_validation"], wanted)
                self.assertEqual(schema["schema_source"], "project")
                issues = cast(list[str], schema["issues"])
                self.assertIn("collect.candidates", issues)
                self.assertEqual("which.project" in issues, wanted == "mismatch")

    def test_wrong_current_and_fresh_plan_change_ids_invalidate_structural_receipt(self) -> None:
        evidence = managed()
        for field in ("plan", "fresh_read"):
            evidence[field] = {**cast(JSONObject, evidence[field]), "change_id": "unrelated"}
        data = self.managed_query(evidence)
        self.assertIn("plan.change_id", cast(list[str], data["issues"]))
        self.assert_planning_unbound(data)

    def test_missing_or_wrong_request_change_invalidates_managed_structural_receipt(self) -> None:
        for change in (None, "unrelated"):
            with self.subTest(change=change):
                data = self.managed_query(managed(), change=change)
                issue = "collect.managed.change" if change is None else "managed.change"
                self.assertIn(issue, cast(list[str], data["issues"]))
                self.assert_planning_unbound(data)

    def test_binding_drift_on_rediscovery_invalidates_managed_structural_receipt(self) -> None:
        evidence = managed()
        after = cast(JSONObject, evidence["after"])
        after["binding"] = {**cast(JSONObject, after["binding"]), "owner": "other-owner"}
        data = self.managed_query(evidence)
        self.assertIn("owner", cast(list[str], data["issues"]))
        self.assert_planning_unbound(data)

    def test_managed_structure_cannot_use_standalone_identity_when_binding_is_absent(self) -> None:
        task_source = CHANGE + "/tasks.md"
        data = self.query(request("openspec-managed", installation=installation(), structure=structure(),
                                  artifacts={"owner": "maintainer", "task_source": task_source,
                                             "editable_sources": [task_source]}))
        self.assertIn("collect.managed", cast(list[str], data["issues"]))
        self.assert_planning_unbound(data)

    def test_ambiguous_managed_editable_indexes_invalidate_structural_receipt(self) -> None:
        evidence = managed()
        cast(JSONObject, evidence["after"])["editable_indexes"] = [CHANGE + "/tasks.md", "/fixture/conflict/tasks.md"]
        data = self.managed_query(evidence)
        self.assertIn("editable_indexes", cast(list[str], data["issues"]))
        self.assert_planning_unbound(data)

    def test_native_only_failures_do_not_invalidate_bound_bridge_structure(self) -> None:
        for field, issue in (("native", "native_status"), ("strict", "strict_validation")):
            with self.subTest(field=field):
                evidence = managed()
                del evidence[field]
                data = self.managed_query(evidence)
                self.assertIn(issue, cast(list[str], data["issues"]))
                self.assertEqual((data["structural"], data["coverage"], data["integration"]),
                                 ("pass", "planned", "blocked"))

    def test_local_structure_requires_an_owner_and_one_discovered_editable_source(self) -> None:
        task_source = CHANGE + "/tasks.md"
        alternatives: tuple[tuple[JSONObject, str | None], ...] = (
            ({}, None),
            ({"owner": None}, "collect.artifacts.owner"),
            ({"editable_sources": None}, "collect.artifacts.task_source"),
            ({"editable_sources": []}, "collect.artifacts.task_source"),
            ({"editable_sources": ["/fixture/another/tasks.md"]}, "collect.artifacts.task_source"),
            ({"editable_sources": [task_source, "/fixture/another/tasks.md"]}, "artifacts.competing_sources"),
            ({"editable_sources": [task_source, task_source]}, "artifacts.competing_sources"),
        )
        for mode, integration in (("standalone", "unavailable"), ("import", "pending")):
            for alternative, wanted_issue in alternatives:
                with self.subTest(mode=mode, alternative=alternative):
                    artifacts: JSONObject = {"owner": "maintainer", "task_source": task_source,
                                             "editable_sources": [task_source]}
                    for key, value in alternative.items():
                        if value is None:
                            del artifacts[key]
                        else:
                            artifacts[key] = value
                    data = self.query(request(mode, artifacts=artifacts, structure=structure()))
                    if wanted_issue is None:
                        self.assertEqual((data["structural"], data["coverage"]), ("pass", "planned"))
                    else:
                        self.assertIn(wanted_issue, cast(list[str], data["issues"]))
                        self.assertNotEqual(data["structural"], "pass")
                        self.assertEqual(data["coverage"], "unknown")
                    self.assertEqual(data["integration"], integration)

    def test_managed_rediscovery_can_reorder_the_same_output_paths(self) -> None:
        evidence = managed()
        after = cast(JSONObject, evidence["after"])
        binding = cast(JSONObject, after["binding"])
        after["binding"] = {**binding, "output_paths": list(reversed(cast(list[JSONValue], binding["output_paths"])))}
        data = self.managed_query(evidence)
        self.assertEqual((data["structural"], data["coverage"], data["integration"]),
                         ("pass", "planned", "integrated-planning"))

    def test_project_slot_cannot_be_the_user_or_package_winner_without_candidates(self) -> None:
        for root, slot in (
            (PROJECT, PROJECT_SCHEMA),
            (r"C:\Projects\fixture", r"c:\projects\Fixture\OpenSpec\schemas\superpowers-bridge\schema.yaml"),
        ):
            for source in ("user", "package"):
                with self.subTest(root=root, source=source):
                    observed = installation(project=root, source=source, path=slot)
                    del observed["candidates"]
                    schema = self.project_only_installation(observed)
                    self.assertEqual(schema["schema_validation"], "mismatch")
                    self.assertIn("which.project", cast(list[str], schema["issues"]))
                    self.assertIn("collect.candidates", cast(list[str], schema["issues"]))

    def test_project_slot_cannot_be_a_nonproject_candidate_without_which(self) -> None:
        for root, slot in (
            (PROJECT, PROJECT_SCHEMA),
            (r"C:\Projects\fixture", r"C:\Projects\fixture\openspec\schemas\superpowers-bridge\schema.yaml"),
        ):
            for source in ("user", "package"):
                with self.subTest(root=root, source=source):
                    observed = installation(project=root, source=source, path=slot)
                    del observed["which"]
                    schema = self.project_only_installation(observed)
                    self.assertEqual(schema["schema_validation"], "mismatch")
                    self.assertIn("candidates.project", cast(list[str], schema["issues"]))
                    self.assertIn("collect.which", cast(list[str], schema["issues"]))

    def test_lower_priority_project_slot_cannot_be_disguised_as_a_package_shadow(self) -> None:
        observed = installation(other={"source": "package", "path": PROJECT_SCHEMA})
        schema = self.project_only_installation(observed)
        self.assertEqual(schema["schema_validation"], "mismatch")
        self.assertIn("candidates.project", cast(list[str], schema["issues"]))
        self.assertNotIn("which.project", cast(list[str], schema["issues"]))

    def test_project_origin_checks_are_exact_and_require_an_observed_root(self) -> None:
        for root, source, path, wanted in (
            (PROJECT, "project", PROJECT_SCHEMA, "pass"),
            (PROJECT, "user", PROJECT + "/openspec/schemas/nested/superpowers-bridge/schema.yaml", "pass"),
            (PROJECT, "package", PROJECT + "-sibling/openspec/schemas/superpowers-bridge/schema.yaml", "pass"),
            ("omit", "user", PROJECT_SCHEMA, "unknown"),
            ("omit", "project", PROJECT_SCHEMA, "unknown"),
            (None, "package", PROJECT_SCHEMA, "pass"),
            (None, "project", PROJECT_SCHEMA, "mismatch"),
            (r"C:\Projects\fixture", "project",
             r"c:\projects\Fixture\OpenSpec\schemas\superpowers-bridge\schema.yaml", "pass"),
        ):
            with self.subTest(root=root, source=source, path=path):
                observed = installation(project=root, default=None, engine="superpowers-bridge",
                                        path=path, source=source)
                if root == "omit":
                    del observed["project_root"]
                schema = self.project_only_installation(observed)
                self.assertEqual(schema["schema_validation"], wanted)
                issues = cast(list[str], schema["issues"])
                self.assertEqual("which.project" in issues, wanted == "mismatch")
                self.assertEqual("candidates.project" in issues, wanted == "mismatch")

    def test_managed_agreement_cannot_qualify_a_false_project_slot_origin(self) -> None:
        for source, expected in (("project", "integrated-planning"), ("user", "blocked"), ("package", "blocked")):
            with self.subTest(source=source):
                evidence = managed()
                bundle_path = PROJECT_SCHEMA.rsplit("/", 1)[0]
                for key in ("before", "after", "strict", "bridge"):
                    observation = cast(JSONObject, evidence[key])
                    observation["binding"] = {
                        **cast(JSONObject, observation["binding"]), "schema_origin": source, "bundle_path": bundle_path,
                    }
                    if key in ("before", "after"):
                        observation["reference"] = {**cast(JSONObject, observation["reference"]), "path": bundle_path}
                data = self.query(request(
                    "openspec-managed", installation=installation(path=PROJECT_SCHEMA, source=source),
                    managed=evidence, structure=structure(rule="pass"),
                ))
                self.assertEqual(data["integration"], expected)
                schema = cast(dict[str, object], data["installation"])
                self.assertEqual(schema["schema_validation"], "pass" if source == "project" else "mismatch")

    def project_only_installation(self, observed: JSONObject) -> dict[str, object]:
        observed["status"] = None
        raw = request("standalone", installation=observed)
        raw["change"] = None
        return cast(dict[str, object], self.query(raw)["installation"])

    def test_incomplete_bundle_object_returns_the_same_negative_envelope_to_both_callers(self) -> None:
        from bridge.doctor import handle_doctor

        for field in ("pin", "review_pins.superpowers", "name"):
            with self.subTest(field=field):
                observed = installation()
                bundle = cast(JSONObject, observed["bundle"])
                if field == "pin":
                    del bundle[field]
                elif field == "review_pins.superpowers":
                    del cast(JSONObject, bundle["review_pins"])["superpowers"]
                else:
                    bundle.clear()
                raw = request("standalone", installation=observed)
                response = subprocess.run(
                    [str(ROOT / "bin/bridge")], cwd=ROOT, input=json.dumps(raw), encoding="utf-8",
                    capture_output=True, check=False, timeout=10,
                )
                cli = cast(JSONObject, json.loads(response.stdout))
                self.assertEqual((response.returncode, response.stderr), (1, ""))
                self.assertEqual(cli, dispatch(raw, handlers={"doctor": handle_doctor}))
                self.assertEqual(cli["decision"], "error")
                self.assertIsNone(cli["data"])
                self.assertIsNone(cli["packet"])
                self.assertIs(cli["execution_authorized"], False)
                reasons = cast(list[JSONObject], cli["reasons"])
                self.assertEqual(len(reasons), 1)
                self.assertEqual((reasons[0]["code"], reasons[0]["field"]),
                                 ("invalid_input", f"inputs.installation.bundle.{field}"))

    def managed_query(self, evidence: JSONObject, *, change: str | None = "example") -> Mapping[str, object]:
        raw = request("openspec-managed", installation=installation(), managed=evidence, structure=structure(rule="pass"))
        raw["change"] = change
        return self.query(raw)

    def assert_planning_unbound(self, data: Mapping[str, object]) -> None:
        self.assertNotEqual(data["structural"], "pass")
        self.assertEqual(data["coverage"], "unknown")
        self.assertEqual(data["integration"], "blocked")

    def planning_request(self, mode: str, checked: JSONObject) -> JSONObject:
        if mode == "openspec-managed":
            return request(mode, installation=installation(), managed=managed(), structure=checked)
        task_source = CHANGE + "/tasks.md"
        return request(mode, artifacts={
            "owner": "maintainer", "task_source": task_source, "editable_sources": [task_source],
        }, structure=checked)
