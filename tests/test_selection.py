"""Offline selection contrasts with real settings, routing, catalog and pins."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bridge.catalog import Catalog, CatalogDetail, CatalogSource, SearchMode
from bridge.config import EffectiveConfig, resolve_config
from bridge.registry import LibraryBinding, RegistryArtifacts, ReviewedSkill, generate_registry
from bridge.routing import Capabilities, ModelChoice, Role, RoleContext, Session, resolve_profiles
from bridge.selection import (
    DestinationTrust,
    Discovery,
    DiscoveryKind,
    HostContext,
    Phase,
    RoleSkills,
    Selection,
    qualify_selection,
)


PAYMENT = "global:payment-integration"
AID = "global:ledger-aid"
SHARED = "global:financial-basics"
UNREGISTERED = "global:unregistered"
REVISION = "a" * 40
RESOURCE = "helpers/ledger.txt"
QA_OUTCOME = "Compare normalized totals."
QA_NONE = "The fixture supplies both already-normalized values."
SOURCES = """version: 1
skills:
  sources: [{id: global, location: user.library, catalog: user.catalog, trust: pinned}]
"""
MAX_SKILL_ID = "global:Finance_1/+Checks.2/" + "x" * 485
MALFORMED_IDS = (
    ("blank", " "),
    ("bare", "payment-integration"),
    ("empty-path", "global:"),
    ("absolute-path", "global:/test"),
    ("traversal", "global:tests/../check"),
    ("invalid-origin", "Global:test"),
    ("long-origin", "a" * 65 + ":test"),
    ("invalid-segment-start", "global:-test"),
    ("trailing-newline", "global:payment-integration\n"),
    ("over-length", MAX_SKILL_ID + "x"),
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class FixtureProvider:
    def __init__(self, entries: dict[str, CatalogDetail]) -> None:
        self.entries = entries
        self.online = True
        self.requested: list[str] = []

    def lookup(
        self, source: CatalogSource, *, query: str, mode: SearchMode, language: str,
    ) -> Mapping[str, object] | None:
        raise AssertionError("Selection must not run discovery.")

    def detail(self, source: CatalogSource, *, skill_id: str) -> Mapping[str, object] | None:
        self.requested.append(skill_id)
        entry = self.entries.get(skill_id)
        if not self.online:
            return None
        return {
            "version": 1, "kind": "detail", "origin": source.origin, "revision": REVISION,
            "entries": [] if entry is None else [entry],
        }


class SelectionTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        self.library = base / "reviewed"
        self.destination = base / "destination"
        self.index = base / "index"
        self.index.mkdir()
        rows: list[ReviewedSkill] = []
        entries: dict[str, CatalogDetail] = {}
        helper = b"reviewed ledger helper\n"
        for root in (self.library, self.destination):
            path = root / RESOURCE
            path.parent.mkdir(parents=True)
            path.write_bytes(helper)
        for skill_id, cost, dependencies in (
            (PAYMENT, 40, [SHARED]), (AID, 20, [SHARED]), (SHARED, 10, []),
            (UNREGISTERED, 0, []),
        ):
            data = f"# {skill_id}\n".encode()
            name = skill_id.removeprefix("global:")
            for root in (self.library, self.destination):
                path = root / name / "SKILL.md"
                path.parent.mkdir()
                path.write_bytes(data)
            resources = {RESOURCE: digest(helper)} if skill_id == SHARED else {}
            if skill_id != UNREGISTERED:
                rows.append(ReviewedSkill(skill_id, digest(data), resources, frozenset(("reviewer",))))
            entries[skill_id] = {
                "id": skill_id, "pins": {"skill_sha256": digest(data), "resources": resources},
                "short_description": "Check payment totals",
                "long_description": "Verify payment amounts using the fixture ledger.",
                "phases": ["review"], "roles": ["reviewer"], "dependencies": dependencies,
                "tools": ["ledger-read"], "cost": cost, "status": "active",
                "quality_evidence": ["fixture:review"], "host_compatibility": ["ledger-sandbox"],
            }
        self.provider = FixtureProvider(entries)
        trusted = generate_registry(
            LibraryBinding(self.library, REVISION), reviewed_revision=REVISION,
            skills=rows, role_policy={row.id: row.allowed_roles for row in rows},
        )
        deployed = RegistryArtifacts(trusted.tsv, trusted.manifest)
        self.trust = DestinationTrust(LibraryBinding(self.destination, REVISION), deployed, trusted)
        self.host = HostContext(frozenset(("ledger-read",)), frozenset(("ledger-sandbox",)), 70, self.trust)
        self.roles: tuple[Role, ...] = ("reviewer", "qa")
        self.declarations: dict[Role, RoleSkills] = {
            "reviewer": RoleSkills("Review payment integration.", required=(PAYMENT,)),
            "qa": RoleSkills(QA_OUTCOME, none_reason=QA_NONE),
        }

    def qualify(
        self, *, phase: Phase = "review", discoveries: tuple[Discovery, ...] = (),
        host: HostContext | None = None, project: str | None = None,
        routing_config: EffectiveConfig | None = None,
    ) -> Selection:
        config = resolve_config(user=SOURCES, project=project)
        catalog = Catalog(
            config, user_locations={"user.library": self.library, "user.catalog": self.index},
            user_revisions={"global": REVISION}, providers={"user.catalog": self.provider},
        )
        order = ("medium", "high")
        routing = resolve_profiles(
            routing_config or config, "2.3", ("implementation", "review", "qa"), author_session="author",
            roles={
                "reviewer": RoleContext(
                    Capabilities((ModelChoice("sol", "high"),), order, "fixture"),
                    session=Session("review-session", fresh=True),
                ),
                "qa": RoleContext(Capabilities((ModelChoice("terra", "high"),), order, "fixture")),
            },
        )
        return qualify_selection(
            config, catalog, phase=phase, routing=routing, requested_roles=self.roles,
            declarations=self.declarations, hosts={"reviewer": host or self.host, "qa": self.host},
            discoveries=discoveries,
        )

    def test_ac_selection_none_keeps_specialist_in_review_and_retains_qa_outcome(self) -> None:
        result = self.qualify()
        self.assertEqual(tuple(role.role for role in result.roles), ("reviewer", "qa"))
        self.assertTrue(result.ready)
        review, qa = result.roles
        self.assertEqual(tuple(skill.skill_id for skill in review.required_closure), (SHARED, PAYMENT))
        self.assertEqual(qa.required_closure, ())
        self.assertEqual(qa.outcome, QA_OUTCOME)
        self.assertEqual(qa.none_reason, QA_NONE)
        self.assertFalse(result.execution_authorized)
        self.assertCountEqual(self.provider.requested, [PAYMENT, SHARED])

    def test_ac_selection_none_rejects_empty_rationale_or_omitted_role(self) -> None:
        for declaration, code in (
            (RoleSkills(QA_OUTCOME, none_reason="  "), "none-rationale-required"),
            (None, "role-declaration-missing"),
        ):
            with self.subTest(code=code):
                if declaration is None:
                    del self.declarations["qa"]
                else:
                    self.declarations["qa"] = declaration
                result = self.qualify()
                self.assertIn((code, "qa"), [(issue.code, issue.role) for issue in result.issues])
                self.assertFalse(result.ready)

    def test_ac_selection_change_records_qualified_optional_without_expanding_required_set(self) -> None:
        result = self.qualify(discoveries=(Discovery("reviewer", "optional-aid", AID),))
        self.assertEqual(
            [(item.kind, item.skill_id, item.status) for role in result.roles for item in role.decisions],
            [("required", PAYMENT, "qualified"), ("emergent", AID, "qualified")],
        )
        self.assertTrue(result.ready)
        review = result.roles[0]
        self.assertEqual(review.estimated_tokens, 70)
        self.assertEqual(tuple(skill.skill_id for skill in review.required_closure), (SHARED, PAYMENT))
        self.assertEqual(self.provider.requested.count(SHARED), 1)

    def test_ac_selection_change_holds_material_discovery_and_requires_revalidation(self) -> None:
        changes: tuple[tuple[DiscoveryKind, str, str], ...] = (
            ("required-service", "payments-api", "replan-and-revalidate"),
            ("missing-required-skill", PAYMENT, "qualify-equivalent-or-replan"),
            ("new-write-path", "ledger.csv", "replan-and-revalidate"),
        )
        for change, target, resume in changes:
            with self.subTest(change=change):
                result = self.qualify(discoveries=(Discovery("reviewer", change, target),))
                self.assertIn(
                    (change, "reviewer", target, resume),
                    [(issue.code, issue.role, issue.subject, issue.resume) for issue in result.issues],
                )
                self.assertFalse(result.ready)
                self.assertFalse(result.execution_authorized)

    def test_missing_required_skill_is_not_an_exemption_and_unavailable_is_not_missing(self) -> None:
        saved = self.provider.entries.pop(PAYMENT)
        missing = self.qualify()
        self.assertEqual(
            [(item.status, item.reason) for role in missing.roles for item in role.decisions],
            [("missing", "not-found")],
        )
        self.assertFalse(missing.ready)
        self.provider.entries[PAYMENT] = saved
        self.provider.online = False
        unavailable = self.qualify()
        self.assertEqual(unavailable.roles[0].decisions[0].status, "unavailable")
        self.assertFalse(unavailable.ready)

    def test_optional_policy_denial_does_not_hold_the_required_set(self) -> None:
        result = self.qualify(
            project="version: 1\nskills: {selection: {allow_emergent_discovery: false}}\n",
            discoveries=(Discovery("reviewer", "optional-aid", AID),),
        )
        self.assertIn(
            ("emergent", "disallowed", "emergent-discovery-denied"),
            [(item.kind, item.status, item.reason) for role in result.roles for item in role.decisions],
        )
        self.assertTrue(result.ready)
        self.assertNotIn(AID, self.provider.requested)

    def test_none_policy_and_role_routing_still_apply(self) -> None:
        result = self.qualify(project="version: 1\nskills: {selection: {allow_none: false}}\n")
        self.assertIn(("none-disallowed", "qa"), [(issue.code, issue.role) for issue in result.issues])
        self.declarations["qa"] = RoleSkills("", none_reason=QA_NONE)
        result = self.qualify()
        self.assertIn(("role-outcome-required", "qa"), [(issue.code, issue.role) for issue in result.issues])
        self.declarations["qa"] = RoleSkills(QA_OUTCOME, none_reason=QA_NONE)
        result = self.qualify(routing_config=resolve_config(
            user="version: 1\npolicy: {allowed_roles: [reviewer]}\n",
        ))
        self.assertIn(("role-not-allowed", "qa"), [(issue.code, issue.role) for issue in result.issues])

    def test_malformed_declared_ids_hold_before_resolution_with_either_on_demand_policy(self) -> None:
        self.roles = ("qa",)
        del self.declarations["reviewer"]
        for resolve in ("true", "false"):
            project = (
                "version: 1\nskills:\n  selection: {allow_none: false}\n"
                f"  context: {{resolve_on_demand: {resolve}}}\n"
            )
            for label, skill_id in MALFORMED_IDS:
                for kind, declaration in (
                    ("required", RoleSkills(QA_OUTCOME, required=(skill_id,))),
                    ("optional", RoleSkills(QA_OUTCOME, optional=(skill_id,))),
                ):
                    with self.subTest(resolve_on_demand=resolve, kind=kind, malformed=label):
                        self.declarations["qa"] = declaration
                        result = self.qualify(project=project)
                        self.assertEqual(
                            [(i.code, i.role, i.subject, i.resume) for i in result.issues],
                            [("invalid-declared-skill-id", "qa", f"{kind}[0]", "declare-canonical-skill-id")],
                        )
                        self.assertFalse(result.ready)
                        self.assertEqual(self.provider.requested, [])

    def test_canonical_optional_ids_remain_nonblocking_when_missing_disabled_or_unavailable(self) -> None:
        self.roles = ("qa",)
        del self.declarations["reviewer"]
        self.assertEqual(len(MAX_SKILL_ID), 512)
        self.provider.entries[AID]["status"] = "disabled"
        for resolve, online, skill_id, expected_status, expected_reason in (
            ("true", True, MAX_SKILL_ID, "missing", "not-found"),
            ("false", True, MAX_SKILL_ID, "disallowed", "on-demand-resolution-denied"),
            ("true", True, AID, "disallowed", "disabled"),
            ("true", False, AID, "unavailable", "provider-unavailable"),
        ):
            with self.subTest(resolve_on_demand=resolve, expected_reason=expected_reason):
                self.provider.online = online
                self.provider.requested.clear()
                self.declarations["qa"] = RoleSkills(QA_OUTCOME, optional=(skill_id,))
                result = self.qualify(project=(
                    "version: 1\nskills:\n  selection: {allow_none: false}\n"
                    f"  context: {{resolve_on_demand: {resolve}}}\n"
                ))
                self.assertTrue(result.ready)
                self.assertEqual(
                    [(item.status, item.reason) for item in result.roles[0].decisions],
                    [(expected_status, expected_reason)],
                )
                self.assertEqual(self.provider.requested, [skill_id] if resolve == "true" else [])

    def test_malformed_optional_discovery_is_not_a_dispensable_skill_decision(self) -> None:
        for allow in ("true", "false"):
            project = f"version: 1\nskills: {{selection: {{allow_emergent_discovery: {allow}}}}}\n"
            for label, skill_id in MALFORMED_IDS:
                with self.subTest(allow_emergent=allow, malformed=label):
                    self.provider.requested.clear()
                    result = self.qualify(
                        project=project, discoveries=(Discovery("reviewer", "optional-aid", skill_id),),
                    )
                    self.assertEqual(
                        [(i.code, i.role, i.subject, i.resume) for i in result.issues],
                        [("invalid-discovery-skill-id", "reviewer", "optional-aid", "report-canonical-skill-id")],
                    )
                    self.assertFalse(result.ready)
                    self.assertEqual(self.provider.requested, [PAYMENT, SHARED])
            with self.subTest(allow_emergent=allow, canonical=True):
                result = self.qualify(
                    project=project, discoveries=(Discovery("reviewer", "optional-aid", MAX_SKILL_ID),),
                )
                self.assertTrue(result.ready)
                decision = result.roles[0].decisions[-1]
                self.assertEqual(
                    (decision.kind, decision.status, decision.reason),
                    ("emergent", "missing", "not-found") if allow == "true"
                    else ("emergent", "disallowed", "emergent-discovery-denied"),
                )

    def test_catalog_metadata_cannot_grant_role_or_trust(self) -> None:
        self.declarations["reviewer"] = RoleSkills("Review payments.", required=(UNREGISTERED,))
        result = self.qualify()
        self.assertIn(
            ("missing", "unregistered-skill"),
            [(item.status, item.reason) for role in result.roles for item in role.decisions],
        )
        self.assertFalse(result.ready)
        self.declarations["reviewer"] = RoleSkills("Review payments.", required=(PAYMENT,))
        self.declarations["qa"] = RoleSkills(QA_OUTCOME, required=(PAYMENT,))
        self.provider.entries[PAYMENT]["roles"] = ["reviewer", "qa"]
        result = self.qualify()
        self.assertEqual(result.roles[1].decisions[0].reason, "role-unavailable")
        self.assertFalse(result.ready)

    def test_dependency_prerequisites_gate_handoff_and_optional_budget_is_dispensable(self) -> None:
        contrasts: tuple[tuple[HostContext, Phase, str], ...] = (
            (replace(self.host, tools=frozenset()), "review", "tools-unavailable"),
            (replace(self.host, capabilities=frozenset()), "review", "host-incompatible"),
            (replace(self.host, token_budget=49), "review", "context-budget-exceeded"),
            (self.host, "verification", "phase-not-applicable"),
            (replace(self.host, destination=None), "review", "destination-trust-unavailable"),
        )
        for host, phase, reason in contrasts:
            with self.subTest(reason=reason):
                result = self.qualify(host=host, phase=phase)
                self.assertIn(reason, [item.reason for role in result.roles for item in role.decisions])
                self.assertFalse(result.ready)
        self.declarations["reviewer"] = RoleSkills("Review payments.", required=(PAYMENT,), optional=(AID,))
        result = self.qualify(host=replace(self.host, token_budget=69))
        self.assertTrue(result.ready)
        self.assertEqual(result.roles[0].estimated_tokens, 50)
        self.assertEqual(result.roles[0].decisions[1].reason, "context-budget-exceeded")

    def test_dependency_cycle_and_changed_destination_resource_fail_closed(self) -> None:
        dependency = self.provider.entries[SHARED]
        dependency["dependencies"] = [PAYMENT]
        result = self.qualify()
        self.assertIn("dependency-cycle", [item.reason for role in result.roles for item in role.decisions])
        self.assertFalse(result.ready)
        dependency["dependencies"] = []
        (self.destination / RESOURCE).write_bytes(b"changed\n")
        result = self.qualify()
        decision = result.roles[0].decisions[0]
        self.assertEqual((decision.blocked_on, decision.reason), (SHARED, "resource-drift"))
        self.assertFalse(result.ready)

    def test_revision_and_metadata_pins_must_match_independent_destination(self) -> None:
        other_revision = replace(self.trust, binding=LibraryBinding(self.destination, "b" * 40))
        result = self.qualify(host=replace(self.host, destination=other_revision))
        self.assertIn(
            "catalog-destination-revision-mismatch", [item.reason for role in result.roles for item in role.decisions],
        )
        self.assertFalse(result.ready)
        self.provider.entries[PAYMENT]["pins"] = {"skill_sha256": "b" * 64, "resources": {}}
        result = self.qualify()
        self.assertEqual(result.roles[0].decisions[0].reason, "catalog-reviewed-pins-mismatch")
        self.assertFalse(result.ready)
