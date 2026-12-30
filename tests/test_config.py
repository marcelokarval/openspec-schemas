from __future__ import annotations

from pathlib import Path
import re
import unittest

from bridge.config import ArtifactMode, ConfigError, EffectiveConfig, Layer, resolve_config


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "configuration/examples/bridge.yaml"
VERSION = "version: 1\n"


class ConfigTest(unittest.TestCase):
    def resolve(self, **inputs: str) -> EffectiveConfig:
        return resolve_config(
            user=inputs.get("user"), host_profile=inputs.get("host_profile"),
            project=inputs.get("project"), change=inputs.get("change"),
        )

    def reject(self, source: str, field: str, code: str, **inputs: str) -> ConfigError:
        with self.assertRaises(ConfigError) as caught:
            self.resolve(**inputs)
        result = caught.exception
        self.assertEqual((result.source, result.field, result.code), (source, field, code))
        self.assertIn(source, str(result))
        self.assertIn(field, str(result))
        return result

    def test_ac_config_narrow_overrides_language_and_intersects_roles(self) -> None:
        user = VERSION + "bridge: {language: en}\npolicy: {allowed_roles: [executor, reviewer]}\n"
        project = VERSION + "bridge: {language: pt-BR}\npolicy: {allowed_roles: [reviewer]}\n"
        result = self.resolve(user=user, project=project)
        self.assertEqual(result.get("bridge.language"), "pt-BR")
        self.assertEqual(result.get("policy.allowed_roles"), ("reviewer",))
        self.assertEqual(result.provenance["bridge.language"], (Layer.PROJECT,))
        self.assertEqual(result.provenance["policy.allowed_roles"], (Layer.DEFAULTS, Layer.USER, Layer.PROJECT))
        self.assertEqual(self.resolve(user=user).get("policy.allowed_roles"), ("executor", "reviewer"))
        self.assertEqual(self.resolve(user=user).get("bridge.language"), "en")

    def test_preference_precedence_keeps_unrelated_preferences(self) -> None:
        overlays = {
            "user": VERSION + "bridge: {language: en}\n",
            "host_profile": VERSION + "bridge: {language: pt-BR}\n",
            "project": VERSION + "bridge: {language: zh-TW}\n",
            "change": VERSION + "bridge: {language: fr}\n",
        }
        for winner, value, source in (
            ("change", "fr", "change"), ("project", "zh-TW", "project"),
            ("host_profile", "pt-BR", "host-profile"), ("user", "en", "user"),
        ):
            with self.subTest(winner=winner):
                result = self.resolve(**overlays)
                self.assertEqual(result.get("bridge.language"), value)
                self.assertEqual(result.provenance["bridge.language"], (source,))
                self.assertEqual(result.get("workflow.planning"), "adaptive")
                del overlays[winner]

    def test_ac_config_deny_rejects_reenabled_origin(self) -> None:
        error = self.reject(
            "change", "policy.allowed_origins", "denied-origin",
            user=VERSION + "policy: {denied_origins: [global]}\n",
            change=VERSION + "policy: {allowed_origins: [global]}\n",
        )
        self.assertEqual(error.authority, Layer.USER)

    def test_ac_config_deny_rejects_weakened_review(self) -> None:
        error = self.reject(
            "change", "models.profiles.review.independent", "invalid-value",
            change=VERSION + "models: {profiles: {review: {independent: false}}}\n",
        )
        self.assertEqual(error.authority, Layer.DEFAULTS)
        self.reject(
            "project", "workflow.planning_review", "invalid-value",
            project=VERSION + "workflow: {planning_review: self}\n",
        )

    def test_ac_config_deny_rejects_locked_model(self) -> None:
        user = VERSION + 'models: {profiles: {review: {preferred: "sol#high"}}}\n'
        user += "policy: {locked_fields: [models.profiles.review]}\n"
        error = self.reject(
            "change", "models.profiles.review.preferred", "locked",
            user=user, change=VERSION + 'models: {profiles: {review: {preferred: "hidden-token#low"}}}\n',
        )
        self.assertEqual(error.authority, Layer.USER)
        self.assertNotIn("hidden-token", str(error))
        result = self.resolve(
            user=user, project=VERSION + 'models: {profiles: {review: {preferred: "sol#high"}}}\n',
        )
        self.assertEqual(result.provenance["models.profiles.review.preferred"], (Layer.USER,))

    def test_ac_config_deny_rejects_unsupported_version(self) -> None:
        for text in ("version: 2\n", "version: true\n"):
            with self.subTest(text=text):
                error = self.reject("change", "version", "invalid-value", change=text)
                self.assertEqual(error.authority, Layer.DEFAULTS)

    def test_user_lock_applies_after_its_own_layer(self) -> None:
        user = VERSION + (
            "policy: {locked_fields: [skills.selection.allow_none]}\n"
            "skills: {selection: {allow_none: false}}\n"
        )
        try:
            result = self.resolve(user=user)
        except ConfigError as error:
            self.fail(f"A lock must allow its own layer to establish the value: {error}")
        self.assertEqual(result.get("skills.selection.allow_none"), False)
        self.assertEqual(result.provenance["skills.selection.allow_none"], (Layer.DEFAULTS, Layer.USER))
        denial = self.reject(
            "project", "skills.selection.allow_none", "locked",
            user=user, project=VERSION + "skills: {selection: {allow_none: true}}\n",
        )
        self.assertEqual(denial.authority, Layer.USER)

    def test_ac_config_artifacts_validates_d2_and_shipped_example(self) -> None:
        design = (ROOT / "openspec/changes/portable-bridge/design.md").read_text(encoding="utf-8")
        sample = re.search(r"```yaml\n(.*?)```", design, re.DOTALL)
        assert sample is not None
        result = self.resolve(user=sample[1])
        self.assertEqual(result.artifact_mode, ArtifactMode.OPENSPEC_MANAGED)
        self.assertEqual(result.get("bridge.artifacts.mode"), "openspec-managed")
        self.assertEqual(result.get("bridge.artifacts.standalone.allowed"), True)
        self.assertEqual(result.get("models.profiles.review.preferred"), "sol#high")
        self.assertEqual(result.get("models.profiles.review.independent"), True)
        self.assertEqual(result.get("skills.discovery.languages"), ("pt-BR", "en"))
        self.assertEqual(result.provenance["harnesses.omo.adapter"], (Layer.USER,))
        self.assertEqual(self.resolve(user=EXAMPLE.read_text(encoding="utf-8")), result)

    def test_ac_config_artifacts_rejects_unknown_mode(self) -> None:
        self.reject(
            "project", "bridge.artifacts.mode", "invalid-value",
            project=VERSION + "bridge: {artifacts: {mode: auto}}\n",
        )

    def test_ac_config_artifacts_rejects_implicit_standalone(self) -> None:
        project = VERSION + "bridge: {artifacts: {mode: standalone}}\n"
        self.reject("project", "bridge.artifacts.mode", "explicit-selection-required", project=project)
        result = resolve_config(project=project, selected_mode=ArtifactMode.STANDALONE)
        self.assertEqual(result.artifact_mode, ArtifactMode.STANDALONE)
        self.reject(
            "project", "bridge.artifacts.standalone.require_explicit_selection", "invalid-value",
            project=VERSION + "bridge: {artifacts: {standalone: {require_explicit_selection: false}}}\n",
        )

    def test_ac_config_artifacts_rejects_disabled_import_revalidation(self) -> None:
        self.reject(
            "change", "bridge.artifacts.import.require_revalidation", "invalid-value",
            change=VERSION + "bridge: {artifacts: {import: {require_revalidation: false}}}\n",
        )

    def test_ac_config_artifacts_rejects_duplicate_editable_sources(self) -> None:
        self.reject(
            "project", "bridge.artifacts.duplication.allow_parallel_editable_sources", "invalid-value",
            project=VERSION + "bridge: {artifacts: {duplication: {allow_parallel_editable_sources: true}}}\n",
        )

    def test_mode_permission_intersects_and_cannot_substitute_for_selection(self) -> None:
        user = VERSION + "bridge: {artifacts: {import: {allowed: false}}}\n"
        change = VERSION + "bridge: {artifacts: {import: {allowed: true}}}\n"
        narrowed = self.resolve(user=user, change=change)
        self.assertEqual(narrowed.get("bridge.artifacts.import.allowed"), False)
        self.assertEqual(narrowed.provenance["bridge.artifacts.import.allowed"], (Layer.DEFAULTS, Layer.USER, Layer.CHANGE))
        self.assertEqual(narrowed.artifact_mode, ArtifactMode.OPENSPEC_MANAGED)
        with self.assertRaises(ConfigError) as caught:
            resolve_config(
                user=user, change=VERSION + "bridge: {artifacts: {mode: import}}\n",
                selected_mode=ArtifactMode.IMPORT,
            )
        self.assertEqual(caught.exception.code, "mode-denied")
        self.assertEqual(caught.exception.authority, Layer.USER)

    def test_explicit_selection_requires_a_supported_mode_and_respects_lock(self) -> None:
        with self.assertRaises(ConfigError) as caught:
            resolve_config(selected_mode="private-mode-token")
        self.assertEqual(caught.exception.code, "invalid-value")
        self.assertNotIn("private-mode-token", str(caught.exception))
        try:
            result = resolve_config(selected_mode="standalone")
        except ConfigError as error:
            self.fail(f"An explicit supported mode should pass: {error}")
        self.assertEqual(result.artifact_mode, ArtifactMode.STANDALONE)
        self.assertEqual(result.provenance["bridge.artifacts.mode"], (Layer.SELECTION,))
        with self.assertRaises(ConfigError) as caught:
            resolve_config(
                user=VERSION + "policy: {locked_fields: [bridge.artifacts.mode]}\n",
                selected_mode="standalone",
            )
        self.assertEqual(caught.exception.code, "locked")
        self.assertEqual(caught.exception.authority, Layer.USER)

    def test_origins_intersect_and_denies_filter_earlier_authorized_sources(self) -> None:
        user = VERSION + (
            "skills: {sources: [{id: global, location: user.skills_repository, "
            "catalog: user.skills_catalog, trust: pinned}]}\n"
            "policy: {allowed_origins: [global, local]}\n"
        )
        project = VERSION + "policy: {allowed_origins: [global, third-party]}\n"
        change = VERSION + "policy: {denied_origins: [global]}\n"
        self.assertEqual(self.resolve(user=user, project=project).get("policy.allowed_origins"), ("global",))
        result = self.resolve(user=user, project=project, change=change)
        self.assertEqual(result.get("skills.sources"), ())
        self.assertEqual(result.get("policy.allowed_origins"), ())
        self.assertEqual(result.get("policy.denied_origins"), ("global",))
        self.assertEqual(result.provenance["skills.sources"], (Layer.USER, Layer.PROJECT, Layer.CHANGE))

    def test_locked_d2_sources_reject_indirect_removal_at_offending_layer(self) -> None:
        user = EXAMPLE.read_text(encoding="utf-8") + "policy: {locked_fields: [skills.sources]}\n"
        innocent = VERSION + "bridge: {language: en}\n"
        for key, layer in (
            ("host_profile", Layer.HOST_PROFILE), ("project", Layer.PROJECT), ("change", Layer.CHANGE),
        ):
            for constraint in ("allowed_origins: []", "denied_origins: [global]"):
                with self.subTest(layer=layer, constraint=constraint):
                    inputs = {"project": innocent, "change": innocent}
                    inputs[key] = VERSION + f"policy: {{{constraint}}}\n"
                    error = self.reject(layer, "skills.sources", "locked", user=user, **inputs)
                    self.assertEqual(error.authority, Layer.USER)
                    self.assertNotIn("global", str(error))
                    self.assertNotIn("user.skills_repository", str(error))

    def test_partial_allow_list_cannot_remove_one_of_two_locked_sources(self) -> None:
        sources = VERSION + (
            "skills: {sources: ["
            "{id: team, location: user.team_repository, catalog: user.team_index, trust: pinned}, "
            "{id: vendor, location: user.vendor_repository, catalog: user.vendor_index, trust: pinned}]}\n"
        )
        project = VERSION + "policy: {allowed_origins: [team]}\n"
        error = self.reject(
            Layer.PROJECT, "skills.sources", "locked", project=project,
            user=sources + "policy: {locked_fields: [skills.sources]}\n",
        )
        self.assertEqual(error.authority, Layer.USER)
        self.assertNotIn("vendor", str(error))
        unlocked = self.resolve(user=sources, project=project)
        self.assertEqual(unlocked.get("skills.sources"), ({
            "id": "team", "location": "user.team_repository", "catalog": "user.team_index", "trust": "pinned",
        },))
        self.assertEqual(unlocked.get("policy.allowed_origins"), ("team",))

    def test_user_lock_captures_sources_after_own_layer_narrows(self) -> None:
        user = EXAMPLE.read_text(encoding="utf-8") + (
            "policy: {denied_origins: [global], locked_fields: [skills.sources]}\n"
        )
        result = self.resolve(user=user, project=VERSION + "policy: {allowed_origins: []}\n")
        self.assertEqual(result.get("skills.sources"), ())
        self.assertEqual(result.get("policy.locked_fields"), ("skills.sources",))
        self.assertEqual(result.get("policy.denied_origins"), ("global",))
        with self.assertRaises(ConfigError) as caught:
            result.resolve_location("user.skills_repository", user_locations={"user.skills_repository": Path("/private/approved")})
        self.assertEqual(caught.exception.code, "unbound-user-location")

    def test_no_op_origin_restrictions_preserve_locked_sources(self) -> None:
        example = EXAMPLE.read_text(encoding="utf-8")
        result = self.resolve(
            user=example + "policy: {locked_fields: [skills.sources]}\n",
            host_profile=VERSION + "policy: {allowed_origins: [global, third-party]}\n",
            project=VERSION + "policy: {denied_origins: [third-party]}\n",
        )
        self.assertEqual(result.get("skills.sources"), self.resolve(user=example).get("skills.sources"))
        self.assertEqual(result.get("policy.allowed_origins"), ("global",))
        self.assertEqual(result.get("policy.denied_origins"), ("third-party",))
        self.assertEqual(result.provenance["skills.sources"], (Layer.USER, Layer.HOST_PROFILE, Layer.PROJECT))

    def test_trusted_location_resolution_does_not_expose_path_in_policy(self) -> None:
        user = VERSION + (
            "skills: {sources: [{id: global, location: user.skills_repository, "
            "catalog: user.skills_catalog, trust: pinned}]}\n"
        )
        result = self.resolve(user=user)
        bound = result.resolve_location(
            "user.skills_repository", user_locations={"user.skills_repository": Path("/private/approved")},
        )
        self.assertEqual(bound, Path("/private/approved"))
        self.assertNotIn("/private/approved", repr(result))
        with self.assertRaises(ConfigError) as caught:
            result.resolve_location("user.unbound-secret", user_locations={})
        self.assertNotIn("unbound-secret", str(caught.exception))

    def test_injection_and_unknown_fields_report_only_safe_schema_paths(self) -> None:
        for fragment, field, code in (
            ("bridge: {private-token: secret-value}\n", "bridge", "unknown-field"),
            ("grants: {execute: true}\n", "document", "unknown-field"),
            (
                "skills: {sources: [{id: global, location: user.safe, catalog: user.index, trust: pinned}]}\n",
                "skills.sources", "trusted-layer-required",
            ),
            ("policy: {locked_fields: [bridge.language]}\n", "policy.locked_fields", "trusted-layer-required"),
        ):
            with self.subTest(field=field, code=code):
                error = self.reject("project", field, code, project=VERSION + fragment)
                self.assertNotIn("private-token", str(error))
                self.assertNotIn("secret-value", str(error))
        error = self.reject(
            "user", "skills.sources[0].location", "invalid-value",
            user=VERSION + 'skills: {sources: [{id: global, location: "/private/secret-value", catalog: user.index, trust: pinned}]}\n',
        )
        self.assertNotIn("/private/secret-value", str(error))

    def test_parser_rejects_duplicate_and_unsupported_yaml_without_echo(self) -> None:
        for fragment, code in (
            ("bridge: {language: en, language: pt-BR}\n", "duplicate-key"),
            ("bridge:\n  language: en\n  language: pt-BR\n", "duplicate-key"),
            ("bridge: &secret-anchor {language: en}\n", "unsupported-yaml"),
            ("bridge: {language: !!str en}\n", "unsupported-yaml"),
            ("bridge: {language: en} secret-tail\n", "unsupported-yaml"),
            ("---\nbridge: {language: en}\n", "unsupported-yaml"),
            (" " * 66_000, "too-large"),
        ):
            with self.subTest(code=code):
                error = self.reject("change", "document", code, change=VERSION + fragment)
                self.assertNotIn("secret-", str(error))

    def test_policy_records_and_diagnostics_are_deterministic(self) -> None:
        a = self.resolve(user=VERSION + "# note\nbridge: {language: pt-BR}\n")
        b = self.resolve(user="version: 1\r\nbridge:\r\n  language: \"pt-BR\" # note\r\n")
        self.assertEqual(a, b)
        self.assertEqual(a.values["version"], 1)
        self.assertEqual(a.provenance["version"], (Layer.USER,))


if __name__ == "__main__":
    unittest.main()
