"""Offline contrasts for reviewed skill pins and the legacy projection."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bridge.registry import (
    LibraryBinding,
    RegistryArtifacts,
    ReviewedSkill,
    generate_registry,
    migrate_legacy_registry,
    validate_destination,
)
from test_task_dag import MARKER, SCRIPT, microcontract

REVISION = "1234567890abcdef1234567890abcdef12345678"
REVIEW = "global:payments/review"
OFF = "global:off"
DOCUMENT = "payments/review/SKILL.md"
HELPER = "helpers/payment-check.txt"
DOC_PIN = "5ea7612a89632c81f1970d29c820c3465e21c1ddc067803072ca3632dd4c3040"
OFF_PIN = "c446ced9dc906d0c0688b86db293bb2d2bbf7fc3203fc299ef090033a5b3fc0c"
HELPER_PIN = "462cf3ac028e08f985981abcb1a68772bb108bd47734134eb7283248e4bf8cf9"
LEGACY = f"{REVIEW}\t{DOC_PIN}\texecutor,reviewer\n{OFF}\t{OFF_PIN}\tdisabled\n".encode()
EXPECTED_TSV = f"{OFF}\t{OFF_PIN}\tdisabled\n{REVIEW}\t{DOC_PIN}\treviewer\n".encode()
EXPECTED_MANIFEST = (
    '{"origin":"global","registry_sha256":"59646b0a9ef0aa5cd953215ef95c929aa5934f25b8a8c16c85db0fdef79ab3d7",'
    f'"resources":{{"{OFF}":{{}},"{REVIEW}":{{"{HELPER}":"{HELPER_PIN}"}}}},'
    f'"revision":"{REVISION}","version":1}}\n'
).encode()
SKILLS = (
    ReviewedSkill(REVIEW, DOC_PIN, {HELPER: HELPER_PIN}, frozenset(("executor", "reviewer"))),
    ReviewedSkill(OFF, OFF_PIN, {}, frozenset()),
)
POLICY = {REVIEW: frozenset(("reviewer",)), OFF: frozenset[str]()}


class RegistryTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.source = base / "reviewed"
        self.destination = base / "destination" / ".agents" / "skills"
        self.home = base / "destination"
        for root in (self.source, self.destination):
            for rel, data in (
                (DOCUMENT, b"# Payment review\n"),
                ("off/SKILL.md", b"# Disabled\n"),
                (HELPER, b"reviewed helper\n"),
            ):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        self.installed = self.home / ".config/openspec/bridge-skills.tsv"
        self.installed.parent.mkdir(parents=True)
        self.installed.write_bytes(LEGACY)
        self.change = base / "change"
        self.change.mkdir()
        (self.change / "tasks.md").write_text("- [ ] 1.2 Review\n")

    def legacy(self, skill_id: str, role: str) -> subprocess.CompletedProcess[str]:
        roles = "".join(
            f"- Skills {name}: {skill_id if name == role else 'none'}\n"
            for name in ("executor", "reviewer", "qa")
        )
        (self.change / "plan.md").write_text(
            MARKER + "Bridge skill contract: 1\n" + microcontract("1.2") + roles
        )
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--change", str(self.change)],
            text=True, capture_output=True, env={**os.environ, "HOME": str(self.home)}, check=False,
        )

    def generated(self, root: Path | None = None) -> RegistryArtifacts:
        return generate_registry(
            LibraryBinding(self.source if root is None else root, REVISION),
            reviewed_revision=REVISION, skills=SKILLS, role_policy=POLICY,
        )

    def check_destination(
        self, trusted: RegistryArtifacts, *, deployed: RegistryArtifacts | None = None,
        revision: str = REVISION, skill_id: str = REVIEW, role: str = "reviewer",
    ) -> None:
        validate_destination(
            LibraryBinding(self.destination, revision), trusted if deployed is None else deployed,
            trusted=trusted, skill_id=skill_id, role=role,
        )

    def test_ac_pins_rebuild_reproduces_both_files_and_narrows_roles(self) -> None:
        pair = self.generated()
        self.assertEqual(self.generated(self.destination), pair)
        self.assertEqual(pair.tsv, EXPECTED_TSV)
        self.assertEqual(pair.manifest, EXPECTED_MANIFEST)
        self.check_destination(pair)
        self.assertEqual(self.installed.read_bytes(), LEGACY)
        self.installed.write_bytes(pair.tsv)
        self.assertEqual(self.legacy(REVIEW, "reviewer").returncode, 0)
        for key, role in ((REVIEW, "executor"), (OFF, "reviewer")):
            with self.subTest(key=key, role=role):
                result = self.legacy(key, role)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("unavailable for role", result.stderr)

    def test_ac_pins_rebuild_uses_configured_nested_checkout(self) -> None:
        external = self.home / "Projects" / "library" / "skills" / DOCUMENT
        external.parent.mkdir(parents=True)
        external.write_bytes(b"# Payment review\n")
        control = self.installed.parent / "bridge-library-root"
        control.write_bytes(b"Projects/library\n")
        control.chmod(0o600)
        (self.destination / DOCUMENT).write_bytes(b"legacy decoy\n")
        result = self.legacy(REVIEW, "reviewer")
        self.assertEqual(result.returncode, 0, result.stderr)
        denied = self.legacy(REVIEW, "qa")
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("unavailable for role", denied.stderr)
        external.write_bytes(b"drift\n")
        drift = self.legacy(REVIEW, "reviewer")
        self.assertNotEqual(drift.returncode, 0)
        self.assertIn("skill differs from trusted origin", drift.stderr)

    def test_ac_pins_drift_mapping_never_falls_back_to_legacy(self) -> None:
        control = self.installed.parent / "bridge-library-root"
        for value in (b"", b"/absolute", b"./x", b"a/../b", b"a//b",
                      b"a\\b", b"a\nb", b"a\r\n", b".agents.remove/x",
                      b"nonexistent", b"x ", b"\xff", b"x" * 4097):
            with self.subTest(value=value[:40]):
                control.write_bytes(value)
                control.chmod(0o600)
                result = self.legacy(REVIEW, "reviewer")
                self.assertNotEqual(result.returncode, 0, result.stderr)
                expected = ("missing, indirect or unreadable skill" if value == b"nonexistent"
                            else "invalid local policy: invalid library root control")
                self.assertIn(expected, result.stderr)

    def test_ac_pins_drift_rejects_unsafe_control_and_indirect_target(self) -> None:
        control = self.installed.parent / "bridge-library-root"
        external = self.home / "external" / "skills" / DOCUMENT
        external.parent.mkdir(parents=True)
        external.write_bytes(b"# Payment review\n")
        control.write_bytes(b"external\n")
        control.chmod(0o600)
        valid = self.legacy(REVIEW, "reviewer")
        self.assertEqual(valid.returncode, 0, valid.stderr)
        control.chmod(0o666)
        unsafe = self.legacy(REVIEW, "reviewer")
        self.assertNotEqual(unsafe.returncode, 0)
        self.assertIn("invalid local policy: invalid library root control", unsafe.stderr)
        control.chmod(0o600)
        control.unlink()
        other = self.home / "other"
        other.write_bytes(b"external\n")
        control.symlink_to(other)
        indirect_control = self.legacy(REVIEW, "reviewer")
        self.assertNotEqual(indirect_control.returncode, 0)
        self.assertIn("invalid or missing local policy", indirect_control.stderr)
        control.unlink()
        control.write_bytes(b"external\n")
        control.chmod(0o600)
        external.unlink()
        external.parent.rmdir()
        external.parent.parent.rmdir()
        external.parent.parent.parent.rmdir()
        external.parent.parent.parent.parent.rmdir()
        (self.home / "external").symlink_to(self.home / ".agents", target_is_directory=True)
        indirect_target = self.legacy(REVIEW, "reviewer")
        self.assertNotEqual(indirect_target.returncode, 0)
        self.assertIn("missing, indirect or unreadable skill", indirect_target.stderr)

    def test_ac_pins_drift_blocks_a_changed_helper_without_refreshing_registry(self) -> None:
        pair = self.generated()
        self.check_destination(pair)
        (self.destination / HELPER).write_bytes(b"changed helper\n")
        with self.assertRaisesRegex(ValueError, r"resource-drift.*global:payments/review.*helpers/payment-check"):
            self.check_destination(pair)
        self.assertEqual(self.installed.read_bytes(), LEGACY)

    def test_ac_pins_drift_rejects_changed_document_on_reviewed_source_or_destination(self) -> None:
        pair = self.generated()
        (self.destination / DOCUMENT).write_bytes(b"changed destination\n")
        with self.assertRaisesRegex(ValueError, r"destination: document-drift.*global:payments/review"):
            self.check_destination(pair)
        (self.source / DOCUMENT).write_bytes(b"changed source\n")
        with self.assertRaisesRegex(ValueError, r"reviewed source: document-drift.*global:payments/review"):
            self.generated()

    def test_ac_pins_drift_requires_independently_observed_revisions(self) -> None:
        wrong = "f" * 40
        pair = self.generated()
        with self.assertRaisesRegex(ValueError, "destination: revision-mismatch"):
            self.check_destination(pair, revision=wrong)
        with self.assertRaisesRegex(ValueError, "reviewed source: revision-mismatch"):
            generate_registry(
                LibraryBinding(self.source, wrong), reviewed_revision=REVISION,
                skills=SKILLS, role_policy=POLICY,
            )

    def test_ac_pins_drift_rejects_symlink_to_identical_helper(self) -> None:
        pair = self.generated()
        helper = self.destination / HELPER
        helper.unlink()
        helper.symlink_to(self.source / HELPER)
        with self.assertRaisesRegex(ValueError, r"destination: indirect-resource.*helpers/payment-check"):
            self.check_destination(pair)
        helper.unlink()
        helper.parent.rmdir()
        helper.parent.symlink_to((self.source / HELPER).parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, r"destination: indirect-resource.*helpers/payment-check"):
            self.check_destination(pair)

    def test_ac_pins_drift_rejects_a_symlink_in_the_mapped_root(self) -> None:
        link = self.home.parent / "link"
        link.symlink_to(self.home, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, r"reviewed source: indirect-root"):
            self.generated(link / ".agents/skills")

    def test_ac_pins_drift_reports_missing_required_helper(self) -> None:
        pair = self.generated()
        (self.destination / HELPER).unlink()
        with self.assertRaisesRegex(ValueError, r"destination: missing-resource.*helpers/payment-check"):
            self.check_destination(pair)

    def test_ac_pins_drift_blocks_executor_and_disabled_entry(self) -> None:
        pair = self.generated()
        with self.assertRaisesRegex(ValueError, r"role-unavailable.*global:payments/review.*executor"):
            self.check_destination(pair, role="executor")
        with self.assertRaisesRegex(ValueError, r"role-unavailable.*global:off.*reviewer"):
            self.check_destination(pair, skill_id=OFF)

    def test_ac_pins_drift_rejects_duplicate_ids(self) -> None:
        pair = self.generated()
        with self.assertRaisesRegex(ValueError, r"duplicate-id.*global:payments/review"):
            generate_registry(
                LibraryBinding(self.source, REVISION), reviewed_revision=REVISION,
                skills=(*SKILLS, SKILLS[0]), role_policy=POLICY,
            )
        with self.assertRaisesRegex(ValueError, r"duplicate-id.*global:off"):
            self.check_destination(pair, deployed=replace(pair, tsv=pair.tsv + pair.tsv.splitlines(keepends=True)[0]))
        duplicated = pair.manifest.replace(b'"global:off":{}', b'"global:off":{},"global:off":{}')
        with self.assertRaisesRegex(ValueError, "duplicate-manifest-key"):
            self.check_destination(pair, deployed=replace(pair, manifest=duplicated))

    def test_legacy_reader_reports_duplicate_row_without_loading_core(self) -> None:
        self.installed.write_bytes(LEGACY + LEGACY.splitlines(keepends=True)[0])
        result = self.legacy(REVIEW, "reviewer")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bridge-skills.tsv:3: duplicate skill ID (global:payments/review)", result.stderr)

    def test_ac_pins_drift_rejects_a_tampered_manifest_even_at_same_revision(self) -> None:
        pair = self.generated()
        substituted = pair.manifest.replace(HELPER_PIN.encode(), b"f" * 64)
        with self.assertRaisesRegex(ValueError, "manifest-differs-from-reviewed"):
            self.check_destination(pair, deployed=replace(pair, manifest=substituted))
        with self.assertRaisesRegex(ValueError, "unsupported-manifest-version"):
            self.check_destination(pair, deployed=replace(pair, manifest=pair.manifest.replace(b'"version":1', b'"version":2')))

    def test_ac_pins_drift_rejects_a_self_consistent_but_unreviewed_role_grant(self) -> None:
        pair = self.generated()
        forged_tsv = pair.tsv.replace(b"\treviewer\n", b"\texecutor,reviewer\n")
        forged_manifest = pair.manifest.replace(
            hashlib.sha256(pair.tsv).hexdigest().encode(),
            hashlib.sha256(forged_tsv).hexdigest().encode(),
        )
        with self.assertRaisesRegex(ValueError, "tsv-differs-from-reviewed"):
            self.check_destination(pair, deployed=RegistryArtifacts(forged_tsv, forged_manifest), role="executor")

    def test_generation_does_not_expand_reviewed_roles_or_allow_unknown_policy(self) -> None:
        for policy, error in (
            ({**POLICY, OFF: frozenset(("qa",))}, "role-expansion"),
            ({**POLICY, "global:unexpected": frozenset[str]()}, "role-policy-id-mismatch"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                generate_registry(
                    LibraryBinding(self.source, REVISION), reviewed_revision=REVISION,
                    skills=SKILLS, role_policy=policy,
                )

    def test_generation_refuses_ambiguous_or_traversing_resource_paths(self) -> None:
        for path in ("./helpers/x", "helpers/../x", "/helper", "helpers\\x", "helpers//x"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "invalid-resource-path"):
                generate_registry(
                    LibraryBinding(self.source, REVISION), reviewed_revision=REVISION,
                    skills=(replace(SKILLS[0], resources={path: HELPER_PIN}), SKILLS[1]), role_policy=POLICY,
                )

    def migrate(self, tsv: bytes) -> RegistryArtifacts:
        return migrate_legacy_registry(
            tsv, LibraryBinding(self.source, REVISION),
            reviewed_revision=REVISION, skills=SKILLS, role_policy=POLICY,
        )

    def test_migration_preserves_historical_denials_and_never_overwrites(self) -> None:
        self.assertEqual(self.migrate(LEGACY), self.generated())
        disabled = LEGACY.replace(b"executor,reviewer", b"disabled")
        pair = self.migrate(disabled)
        self.assertIn(f"{REVIEW}\t{DOC_PIN}\tdisabled\n".encode(), pair.tsv)
        with self.assertRaisesRegex(ValueError, "role-unavailable"):
            self.check_destination(pair)
        self.assertEqual(self.installed.read_bytes(), LEGACY)

    def test_migration_refuses_unreviewed_legacy_bytes_or_missing_identity(self) -> None:
        with self.assertRaisesRegex(ValueError, r"legacy-document-pin-mismatch.*global:payments/review"):
            self.migrate(LEGACY.replace(DOC_PIN.encode(), b"0" * 64))
        with self.assertRaisesRegex(ValueError, r"legacy-id-mismatch.*global:off"):
            self.migrate(LEGACY.splitlines(keepends=True)[0])
