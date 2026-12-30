from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
import unittest

from bridge.catalog import Catalog, CatalogSource
from bridge.config import ConfigError, resolve_config


PAYMENT = "global:payment-integration"
REVISION = "a" * 40
PIN = "b" * 64
SOURCES = """version: 1
skills:
  sources: [{id: global, location: user.library, catalog: user.catalog, trust: pinned}, {id: team, location: user.team, catalog: user.team_catalog, trust: pinned}]
  discovery: {strategy: hybrid, languages: [en, pt-BR]}
"""


def summary(skill_id: str = PAYMENT, status: str = "active") -> dict[str, object]:
    return {
        "id": skill_id,
        "short_description": "Integrate payment providers.",
        "status": status,
        "aliases": {"en": ["payments"], "pt-BR": ["pagamentos"]},
        "positive_triggers": {"en": ["payments"], "pt-BR": ["pagamentos"]},
        "negative_triggers": {"en": ["mock only"], "pt-BR": ["somente simulação"]},
    }


def detail(skill_id: str = PAYMENT) -> dict[str, object]:
    return {
        "id": skill_id,
        "pins": {"skill_sha256": PIN, "resources": {"references/check.md": "c" * 64}},
        "short_description": "Integrate payment providers.",
        "long_description": "Review payment provider integrations and handoffs.",
        "phases": ["implementation", "review"],
        "roles": ["executor", "reviewer"],
        "dependencies": ["global:financial-basics"],
        "tools": ["ledger-read"],
        "cost": 340,
        "status": "active",
        "quality_evidence": ["fixture:review-1"],
        "host_compatibility": ["fixture-host:read-only"],
    }


class FixtureProvider:
    def __init__(self, expected_root: Path, expected_catalog: Path, summary_rows: list[dict[str, object]]):
        self.expected_root = expected_root
        self.expected_catalog = expected_catalog
        self.summary_rows = summary_rows
        self.details: list[dict[str, object]] = [detail()]
        self.origin_override: str | None = None
        self.revision = REVISION
        self.version: object = 1
        self.available = True
        self.detail_calls: list[str] = []
        self.query_calls: list[tuple[str, str, str]] = []

    def _response(
        self, source: CatalogSource, kind: str, entries: list[dict[str, object]],
    ) -> Mapping[str, object] | None:
        if (source.root, source.catalog) != (self.expected_root, self.expected_catalog):
            raise AssertionError("provider called for a location outside its approved fixture binding")
        if not self.available:
            return None
        return {
            "version": self.version, "kind": kind, "origin": self.origin_override or source.origin,
            "revision": self.revision, "entries": entries,
        }

    def lookup(
        self, source: CatalogSource, *, query: str, mode: Literal["lexical", "semantic"], language: str,
    ) -> Mapping[str, object] | None:
        self.query_calls.append((query, mode, language))
        words = query.casefold()
        hit = (
            (language == "pt-BR" and "pagamentos" in words)
            or (language == "en" and "payments" in words)
            or (language == "en" and mode == "semantic" and words == "connect a checkout processor")
        )
        return self._response(source, "lookup", self.summary_rows if hit else [])

    def detail(self, source: CatalogSource, *, skill_id: str) -> Mapping[str, object] | None:
        self.detail_calls.append(skill_id)
        return self._response(source, "detail", [row for row in self.details if row["id"] == skill_id])


class CatalogTest(unittest.TestCase):
    def setUp(self) -> None:
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.config = resolve_config(user=SOURCES)

    def workstation(self, name: str, rows: list[dict[str, object]] | None = None) -> tuple[
        dict[str, Path], dict[str, FixtureProvider],
    ]:
        root = self.root / name
        root.mkdir()
        paths: dict[str, Path] = {}
        providers: dict[str, FixtureProvider] = {}
        for origin, library, locator in (("global", "library", "catalog"), ("team", "team", "team_catalog")):
            paths[f"user.{library}"] = root / library
            paths[f"user.{locator}"] = root / locator
            paths[f"user.{library}"].mkdir()
            paths[f"user.{locator}"].mkdir()
            entries = ([summary()] if rows is None else rows) if origin == "global" else []
            providers[f"user.{locator}"] = FixtureProvider(
                paths[f"user.{library}"], paths[f"user.{locator}"], entries,
            )
        return paths, providers

    def catalog(
        self, paths: Mapping[str, Path], providers: Mapping[str, FixtureProvider],
        *, revisions: Mapping[str, str] | None = None,
    ) -> Catalog:
        return Catalog(
            self.config, user_locations=paths,
            user_revisions={"global": REVISION, "team": REVISION} if revisions is None else revisions,
            providers=providers,
        )

    def test_ac_catalog_move_discovers_bilingual_aliases_without_preload(self) -> None:
        for place in ("first", "relocated"):
            locations, providers = self.workstation(place)
            catalog = self.catalog(locations, providers)
            for query, language in (("pagamentos", "pt-BR"), ("payments", "en")):
                with self.subTest(place=place, query=query):
                    result = catalog.lookup(query, mode="lexical", language=language)
                    self.assertEqual(result.issues, ())
                    self.assertEqual(len(result.candidates), 1)
                    candidate = result.candidates[0]
                    self.assertEqual(candidate.summary["id"], "global:payment-integration")
                    self.assertEqual((candidate.origin, candidate.revision), ("global", "a" * 40))
                    self.assertEqual(candidate.reasons, ())
                    self.assertEqual(candidate.matched_positive, (query,))
                    self.assertEqual(candidate.matched_negative, ())
                    self.assertFalse(result.authorized)
            provider = providers["user.catalog"]
            self.assertEqual(provider.detail_calls, [])
            self.assertEqual(provider.query_calls, [
                ("pagamentos", "lexical", "pt-BR"), ("payments", "lexical", "en"),
            ])

    def test_semantic_request_uses_provider_without_faking_lexical_match(self) -> None:
        locations, providers = self.workstation("semantic")
        catalog = self.catalog(locations, providers)
        query = "connect a checkout processor"
        self.assertEqual(catalog.lookup(query, mode="lexical", language="en").candidates, ())
        result = catalog.lookup(query, mode="semantic", language="en")
        self.assertEqual([c.summary["id"] for c in result.candidates], ["global:payment-integration"])
        self.assertEqual(result.candidates[0].matched_positive, ())
        self.assertEqual(result.candidates[0].reasons, ())

    def test_negative_trigger_overrides_positive_without_substring_matches(self) -> None:
        locations, providers = self.workstation("triggers")
        catalog = self.catalog(locations, providers)
        for query, language, positive, negative in (
            ("payments — MOCK ONLY", "en", "payments", "mock only"),
            ("pagamentos: SOMENTE SIMULAÇÃO", "pt-BR", "pagamentos", "somente simulação"),
        ):
            with self.subTest(language=language):
                candidates = catalog.lookup(query, mode="lexical", language=language).candidates
                self.assertEqual(len(candidates), 1)
                candidate = candidates[0]
                self.assertEqual(candidate.matched_positive, (positive,))
                self.assertEqual(candidate.matched_negative, (negative,))
                self.assertEqual(candidate.reasons, ("negative-trigger",))
        candidates = catalog.lookup("payments and mock onlyish", mode="lexical", language="en").candidates
        self.assertEqual([c.reasons for c in candidates], [()])

    def test_ac_catalog_move_detail_has_each_required_metadata_field(self) -> None:
        locations, providers = self.workstation("detail")
        result = self.catalog(locations, providers).detail("global:payment-integration")
        self.assertEqual((result.status, result.reason), ("available", None))
        self.assertEqual((result.origin, result.revision), ("global", "a" * 40))
        self.assertFalse(result.authorized)
        self.assertEqual(result.metadata, {
            "id": "global:payment-integration",
            "pins": {"skill_sha256": "b" * 64, "resources": {"references/check.md": "c" * 64}},
            "short_description": "Integrate payment providers.",
            "long_description": "Review payment provider integrations and handoffs.",
            "phases": ["implementation", "review"],
            "roles": ["executor", "reviewer"],
            "dependencies": ["global:financial-basics"],
            "tools": ["ledger-read"],
            "cost": 340,
            "status": "active",
            "quality_evidence": ["fixture:review-1"],
            "host_compatibility": ["fixture-host:read-only"],
        })
        self.assertEqual(providers["user.catalog"].detail_calls, ["global:payment-integration"])

    def test_ac_catalog_ambiguous_reports_homonyms_without_selecting(self) -> None:
        locations, providers = self.workstation("homonyms")
        providers["user.team_catalog"].summary_rows = [summary("team:billing/payment-integration")]
        catalog = self.catalog(locations, providers)
        result = catalog.lookup("payments", mode="lexical", language="en")
        self.assertEqual([(c.summary["id"], c.reasons) for c in result.candidates], [
            ("global:payment-integration", ("ambiguous-name",)),
            ("team:billing/payment-integration", ("ambiguous-name",)),
        ])
        self.assertEqual(catalog.detail("payment-integration").reason, "qualified-id-required")
        self.assertEqual(providers["user.catalog"].detail_calls, [])
        self.assertEqual(providers["user.team_catalog"].detail_calls, [])
        self.assertEqual(catalog.detail("global:payment-integration").status, "available")

    def test_ac_catalog_ambiguous_discloses_disabled_and_ineligible_rows(self) -> None:
        locations, providers = self.workstation("disabled", [
            summary("global:retired", "disabled"), summary("global:restricted", "ineligible"),
        ])
        providers["user.catalog"].details = [
            {**detail("global:retired"), "status": "disabled"},
            {**detail("global:restricted"), "status": "ineligible"},
        ]
        catalog = self.catalog(locations, providers)
        self.assertEqual([(c.summary["id"], c.reasons) for c in catalog.lookup(
            "payments", mode="lexical", language="en",
        ).candidates], [("global:retired", ("disabled",)), ("global:restricted", ("ineligible",))])
        for skill_id, reason in (("global:retired", "disabled"), ("global:restricted", "ineligible")):
            with self.subTest(skill_id=skill_id):
                result = catalog.detail(skill_id)
                self.assertEqual((result.status, result.reason), ("ineligible", reason))
                self.assertFalse(result.authorized)

    def test_ac_catalog_ambiguous_rejects_duplicate_canonical_ids(self) -> None:
        locations, providers = self.workstation("duplicates", [summary(), summary()])
        providers["user.catalog"].details = [detail(), detail()]
        catalog = self.catalog(locations, providers)
        result = catalog.lookup("payments", mode="lexical", language="en")
        self.assertEqual([c.reasons for c in result.candidates], [("duplicate-id",), ("duplicate-id",)])
        self.assertEqual(catalog.detail(PAYMENT).reason, "duplicate-id")

    def test_ac_catalog_ambiguous_rejects_indirect_project_root(self) -> None:
        locations, providers = self.workstation("trusted")
        project = self.root / "project"
        project.mkdir()
        link = project / "library"
        link.symlink_to(locations["user.library"], target_is_directory=True)
        with self.assertRaises(ConfigError) as error:
            resolve_config(user=SOURCES, project=SOURCES.replace("user.library", "user.substitute"))
        self.assertEqual(error.exception.code, "trusted-layer-required")
        catalog = self.catalog({**locations, "user.library": link}, providers)
        result = catalog.lookup("payments", mode="lexical", language="en")
        self.assertEqual(result.candidates, ())
        self.assertEqual([(i.origin, i.code) for i in result.issues], [("global", "unsafe-location")])
        self.assertEqual(catalog.detail(PAYMENT).reason, "unsafe-location")
        self.assertEqual(providers["user.catalog"].query_calls, [])
        self.assertEqual(providers["user.catalog"].detail_calls, [])

    def test_inactive_origin_is_not_recovered_through_user_mapping(self) -> None:
        self.config = resolve_config(user=SOURCES, project="version: 1\npolicy: {denied_origins: [global]}\n")
        locations, providers = self.workstation("denied")
        catalog = self.catalog(locations, providers)
        self.assertEqual(catalog.lookup("payments", mode="lexical", language="en").candidates, ())
        self.assertEqual(catalog.detail(PAYMENT).reason, "origin-ineligible")
        self.assertEqual(providers["user.catalog"].query_calls, [])

    def test_revision_must_match_the_independent_user_expectation(self) -> None:
        locations, providers = self.workstation("wrong-revision")
        providers["user.catalog"].revision = "d" * 40
        catalog = self.catalog(locations, providers)
        result = catalog.lookup("payments", mode="lexical", language="en")
        self.assertEqual(result.candidates, ())
        self.assertEqual([(i.origin, i.code) for i in result.issues], [("global", "source-mismatch")])
        self.assertEqual(catalog.detail(PAYMENT).reason, "source-mismatch")

    def test_missing_provider_or_revision_is_not_an_empty_success(self) -> None:
        locations, providers = self.workstation("missing")
        del providers["user.team_catalog"]
        catalog = self.catalog(locations, providers, revisions={"team": REVISION})
        result = catalog.lookup("payments", mode="lexical", language="en")
        self.assertEqual(result.candidates, ())
        self.assertEqual([(i.origin, i.code) for i in result.issues], [
            ("global", "unbound-revision"), ("team", "provider-unavailable"),
        ])
        self.assertEqual(providers["user.catalog"].query_calls, [])

    def test_unavailable_detail_metadata_is_not_invented_or_treated_as_complete(self) -> None:
        locations, providers = self.workstation("unavailable-detail")
        providers["user.catalog"].details = [{**detail(), "cost": None, "tools": None}]
        result = self.catalog(locations, providers).detail(PAYMENT)
        self.assertEqual((result.status, result.reason), ("unavailable", "metadata-unavailable"))
        self.assertEqual(result.missing_fields, ("tools", "cost"))
        self.assertIsNotNone(result.metadata)
        self.assertFalse(result.authorized)

    def test_current_inspect_shape_or_catalog_blob_cannot_qualify_detail(self) -> None:
        locations, providers = self.workstation("inspect")
        catalog = self.catalog(locations, providers)
        providers["user.catalog"].details = [{
            "id": PAYMENT, "path": "skills/payment-integration/SKILL.md", "blob": "b" * 40,
            "owner": "fixture", "name": "payment-integration", "description": "payments",
            "state": "active", "invalid": False, "links": [],
        }]
        self.assertEqual(catalog.detail(PAYMENT).reason, "malformed-response")
        providers["user.catalog"].details = [{**detail(), "pins": {"skill_sha256": "b" * 40, "resources": {}}}]
        self.assertEqual(catalog.detail(PAYMENT).reason, "malformed-response")

    def test_summary_rejects_body_or_spoofed_origin_and_fails_closed(self) -> None:
        locations, providers = self.workstation("bad-summary")
        provider = providers["user.catalog"]
        catalog = self.catalog(locations, providers)
        for rows, expected in (
            ([{**summary(), "body": "Skill content cannot appear in a summary."}], "malformed-response"),
            ([summary("team:payment-integration")], "source-mismatch"),
        ):
            with self.subTest(expected=expected):
                provider.summary_rows = rows
                result = catalog.lookup("payments", mode="lexical", language="en")
                self.assertEqual(result.candidates, ())
                self.assertEqual([(i.origin, i.code) for i in result.issues], [("global", expected)])

    def test_unknown_version_is_unavailable(self) -> None:
        locations, providers = self.workstation("future")
        catalog = self.catalog(locations, providers)
        for version in (2, 2.0, 1.5, 10**400):
            with self.subTest(version=version, kind="lookup"):
                providers["user.catalog"].version = version
                result = catalog.lookup("payments", mode="lexical", language="en")
                self.assertEqual([(i.origin, i.code) for i in result.issues], [
                    ("global", "unsupported-version"),
                ])
                self.assertEqual(result.candidates, ())
            with self.subTest(version=version, kind="detail"):
                self.assertEqual(catalog.detail(PAYMENT).reason, "unsupported-version")

    def test_decimal_version_one_is_valid_for_lookup_and_detail(self) -> None:
        locations, providers = self.workstation("decimal-version")
        providers["user.catalog"].version = 1.0
        catalog = self.catalog(locations, providers)
        with self.subTest(kind="lookup"):
            result = catalog.lookup("payments", mode="lexical", language="en")
            self.assertEqual(result.issues, ())
            self.assertEqual([c.summary["id"] for c in result.candidates], [PAYMENT])
        with self.subTest(kind="detail"):
            self.assertEqual(catalog.detail(PAYMENT).status, "available")

    def test_invalid_json_number_versions_are_malformed(self) -> None:
        locations, providers = self.workstation("malformed-version")
        catalog = self.catalog(locations, providers)
        for version in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(version=version):
                providers["user.catalog"].version = version
                self.assertEqual(catalog.detail(PAYMENT).reason, "malformed-response")

    def test_whole_number_costs_are_returned_as_int_without_mutating_provider(self) -> None:
        locations, providers = self.workstation("whole-cost")
        catalog = self.catalog(locations, providers)
        large_cost = 10**400 + 7
        for wire_cost, expected in ((1.0, 1), (0.0, 0), (340.0, 340), (-0.0, 0), (large_cost, large_cost)):
            with self.subTest(cost=wire_cost):
                row = {**detail(), "cost": wire_cost}
                providers["user.catalog"].details = [row]
                result = catalog.detail(PAYMENT)
                self.assertEqual((result.status, result.reason), ("available", None))
                metadata = result.metadata
                if metadata is None:
                    self.fail("whole-number cost detail did not include metadata")
                self.assertIs(type(metadata["cost"]), int)
                self.assertEqual(metadata["cost"], expected)
                self.assertIs(row["cost"], wire_cost)

    def test_invalid_costs_remain_malformed(self) -> None:
        locations, providers = self.workstation("bad-cost")
        catalog = self.catalog(locations, providers)
        for cost in (True, False, 1.5, float("nan"), float("inf"), float("-inf"), -1, -1.0):
            with self.subTest(cost=cost):
                providers["user.catalog"].details = [{**detail(), "cost": cost}]
                result = catalog.detail(PAYMENT)
                self.assertEqual((result.status, result.reason), ("unavailable", "malformed-response"))

    def test_no_matching_metadata_is_distinct_from_an_unavailable_response(self) -> None:
        locations, providers = self.workstation("not-found")
        catalog = self.catalog(locations, providers)
        result = catalog.detail("global:absent")
        self.assertEqual((result.status, result.reason), ("unavailable", "not-found"))
        providers["user.catalog"].available = False
        self.assertEqual(catalog.detail("global:absent").reason, "provider-unavailable")
        self.assertEqual([(i.origin, i.code) for i in catalog.lookup(
            "payments", mode="lexical", language="en",
        ).issues], [("global", "provider-unavailable")])

    def test_lookup_rejects_language_outside_effective_policy(self) -> None:
        self.config = resolve_config(user=SOURCES, project="version: 1\nskills:\n  discovery: {languages: [en]}\n")
        locations, providers = self.workstation("languages")
        catalog = self.catalog(locations, providers)
        with self.assertRaisesRegex(ValueError, "language-not-configured"):
            catalog.lookup("pagamentos", mode="lexical", language="pt-BR")
        self.assertEqual(providers["user.catalog"].query_calls, [])

    def test_unsafe_catalog_parent_is_rejected_before_provider_use(self) -> None:
        locations, providers = self.workstation("catalog-parent")
        link = self.root / "project"
        link.symlink_to(locations["user.catalog"].parent, target_is_directory=True)
        catalog = self.catalog({**locations, "user.catalog": link / "catalog"}, providers)
        self.assertEqual(catalog.detail(PAYMENT).reason, "unsafe-location")
        self.assertEqual(providers["user.catalog"].detail_calls, [])

    def test_provider_must_report_bound_origin_even_for_empty_lookup(self) -> None:
        locations, providers = self.workstation("wrong-origin")
        providers["user.catalog"].origin_override = "team"
        catalog = self.catalog(locations, providers)
        result = catalog.lookup("no match", mode="lexical", language="en")
        self.assertEqual([(i.origin, i.code) for i in result.issues], [("global", "source-mismatch")])
