from __future__ import annotations

import unittest

from bridge.config import Layer, resolve_config
from bridge.routing import (
    Capabilities,
    ModelChoice,
    Observation,
    RoleContext,
    RoleRequirement,
    Session,
    resolve_profiles,
)


PROFILES = ("implementation", "review", "qa")
ORDER = ("low", "medium", "high")
SUGGESTED = ModelChoice("sol", "medium")
REQUIRED_OBSERVATION = "version: 1\nevidence: {observe_model: required}\n"


class RoutingTest(unittest.TestCase):
    def test_ac_profile_fallback_discloses_equivalent_with_unknown_observation(self) -> None:
        equivalent = ModelChoice("equivalent", "medium")
        result = resolve_profiles(
            resolve_config(), "1.4", PROFILES,
            roles={"executor": RoleContext(
                Capabilities((equivalent,), ORDER, "host-fixture"), alternatives=(equivalent,),
                required=RoleRequirement("operator-fixture", minimum_reasoning="medium"),
            )},
        )
        executor = result.roles[0]
        self.assertEqual(executor.fallback_reason, "preferred-unavailable")
        self.assertIsNone(executor.issue)
        self.assertEqual(executor.recommended, ModelChoice("sol", "medium"))
        self.assertEqual(executor.required, RoleRequirement("operator-fixture", minimum_reasoning="medium"))
        self.assertEqual(executor.resolved, ModelChoice("equivalent", "medium"))
        self.assertIsNone(executor.observed)
        self.assertEqual(executor.capability_source, "host-fixture")
        self.assertEqual(executor.config_provenance[0].layers, (Layer.DEFAULTS,))
        self.assertIsNone(result.challenge)

    def test_ac_profile_block_does_not_lower_reasoning_floor(self) -> None:
        lower = ModelChoice("equivalent", "low")
        role = resolve_profiles(
            resolve_config(), "1.4", PROFILES,
            roles={"executor": RoleContext(
                Capabilities((lower,), ORDER, "host-fixture"), alternatives=(lower,),
                required=RoleRequirement("operator-fixture", minimum_reasoning="medium"),
            )},
        ).roles[0]
        issue = role.issue
        self.assertEqual(issue and issue.code, "reasoning-floor-not-met")
        assert issue is not None
        self.assertIsNone(role.resolved)
        self.assertIn("floor", issue.resume)

    def test_ac_profile_block_requires_observation_when_policy_requires_it(self) -> None:
        role = resolve_profiles(
            resolve_config(user=REQUIRED_OBSERVATION), "1.4", PROFILES,
            roles={"executor": RoleContext(Capabilities((SUGGESTED,), ORDER, "host-fixture"))},
        ).roles[0]
        issue = role.issue
        self.assertEqual(issue and issue.code, "observation-required")
        assert issue is not None
        self.assertIsNone(role.observed)
        self.assertIn("observation", issue.resume)

    def test_ac_profile_block_does_not_count_same_session_review(self) -> None:
        role = resolve_profiles(
            resolve_config(), "1.4", PROFILES, author_session="author-session",
            roles={"reviewer": RoleContext(
                Capabilities((ModelChoice("sol", "high"),), ORDER, "host-fixture"),
                session=Session("author-session", fresh=True),
            )},
        ).roles[1]
        issue = role.issue
        self.assertEqual(issue and issue.code, "review-not-independent")
        assert issue is not None
        self.assertIs(role.independent, False)
        self.assertIn("fresh", issue.resume)

    def test_ac_profile_block_requires_review_session_distinct_from_executor_and_author(self) -> None:
        caps = Capabilities((SUGGESTED, ModelChoice("sol", "high")), ORDER, "host-fixture")
        for session, author, fresh, independent in (
            ("shared", "author", True, False),
            ("independent", "author", True, True),
            ("independent", None, True, None),
            ("independent", "author", None, None),
            ("independent", "author", False, False),
        ):
            with self.subTest(session=session, author=author, fresh=fresh):
                reviewer = resolve_profiles(
                    resolve_config(), "2.3", PROFILES, author_session=author,
                    roles={
                        "executor": RoleContext(caps, session=Session("shared")),
                        "reviewer": RoleContext(caps, session=Session(session, fresh=fresh)),
                    },
                ).roles[1]
                self.assertIs(reviewer.independent, independent)
                expected = None if independent is True else "review-not-independent"
                self.assertEqual(reviewer.issue and reviewer.issue.code, expected)

    def test_profiles_preserve_order_and_preferences_use_the_effective_layer(self) -> None:
        config = resolve_config(
            project='version: 1\nmodels: {profiles: {discovery: {preferred: "local#deep"}}}\n',
        )
        caps = Capabilities(
            (ModelChoice("local", "deep"), ModelChoice("sol", "high"), ModelChoice("terra", "high")),
            ("high", "deep"), "host-fixture",
        )
        result = resolve_profiles(
            config, "3.2", ("discovery", "planning", "qa"), author_session="author",
            roles={
                "executor": RoleContext(caps),
                "reviewer": RoleContext(caps, session=Session("review", fresh=True)),
                "qa": RoleContext(caps),
            },
        )
        self.assertEqual(result.task_id, "3.2")
        self.assertEqual(tuple(role.role for role in result.roles), ("executor", "reviewer", "qa"))
        self.assertEqual(tuple(role.profile for role in result.roles), ("discovery", "planning", "qa"))
        self.assertEqual(tuple(role.issue for role in result.roles), (None, None, None))
        self.assertEqual(result.roles[0].resolved, ModelChoice("local", "deep"))
        self.assertEqual(result.roles[0].config_provenance[0].layers, (Layer.PROJECT,))
        self.assertIs(result.roles[1].independent, True)

    def test_narrowed_roles_are_blocked_and_report_policy_layers(self) -> None:
        config = resolve_config(project="version: 1\npolicy: {allowed_roles: [reviewer]}\n")
        role = resolve_profiles(
            config, "1.4", PROFILES,
            roles={"executor": RoleContext(Capabilities((SUGGESTED,), ORDER, "host-fixture"))},
        ).roles[0]
        self.assertEqual(role.issue and role.issue.code, "role-not-allowed")
        provenance = {entry.field: entry.layers for entry in role.config_provenance}
        self.assertEqual(provenance["policy.allowed_roles"], (Layer.DEFAULTS, Layer.PROJECT))

    def test_no_implicit_equivalent_and_no_substitution_for_locked_preference(self) -> None:
        for lock, code in ((False, "unapproved-substitution"), (True, "required-profile-unavailable")):
            with self.subTest(lock=lock):
                config = resolve_config(user=(
                    "version: 1\npolicy: {locked_fields: [models.profiles.implementation]}\n" if lock else None
                ))
                alternative = ModelChoice("alternate", "high")
                role = resolve_profiles(
                    config, "1.4", PROFILES,
                    roles={"executor": RoleContext(
                        Capabilities((alternative,), ORDER, "host-fixture"),
                        alternatives=(alternative,) if lock else (),
                    )},
                ).roles[0]
                self.assertEqual(role.issue and role.issue.code, code)
                self.assertIsNone(role.resolved)
                self.assertEqual(role.locked_preference, lock)

    def test_observations_must_be_independent_and_bind_session_and_candidate(self) -> None:
        for source, independent, session, candidate, expected in (
            ("receipt", True, "run", "candidate", None),
            ("self", False, "run", "candidate", "observation-required"),
            ("receipt", True, "other-run", "candidate", "observation-required"),
            ("receipt", True, "run", "other-candidate", "observation-required"),
        ):
            with self.subTest(source=source, session=session, candidate=candidate):
                role = resolve_profiles(
                    resolve_config(user=REQUIRED_OBSERVATION), "1.4", PROFILES, candidate_id="candidate",
                    roles={"executor": RoleContext(
                        Capabilities((SUGGESTED,), ORDER, "host-fixture"), session=Session("run"),
                        observation=Observation(SUGGESTED, session, candidate, source, independent),
                    )},
                ).roles[0]
                self.assertEqual(role.issue and role.issue.code, expected)
                if expected is None:
                    self.assertEqual(role.observed, ModelChoice("sol", "medium"))
                    self.assertEqual(role.observation_source, "receipt")
                else:
                    self.assertIsNone(role.observed)

    def test_explicit_exact_requirement_can_replace_preference_but_not_the_floor(self) -> None:
        for floor, code in (("high", None), ("maximum", "reasoning-floor-not-met")):
            with self.subTest(floor=floor):
                exact = ModelChoice("explicit", "high")
                role = resolve_profiles(
                    resolve_config(), "1.4", PROFILES,
                    roles={"executor": RoleContext(
                        Capabilities((SUGGESTED, exact), (*ORDER, "maximum"), "host-fixture"),
                        required=RoleRequirement("operator", exact, floor),
                    )},
                ).roles[0]
                self.assertEqual(role.issue and role.issue.code, code)
                if code is None:
                    self.assertEqual(role.resolved, ModelChoice("explicit", "high"))
                    self.assertEqual(role.fallback_reason, "exact-profile-required")
                else:
                    self.assertIsNone(role.resolved)

    def test_challenger_is_only_a_recommendation_for_material_uncertainty(self) -> None:
        config = resolve_config(
            user='version: 1\nmodels: {profiles: {challenge: {preferred: "second#deep"}}}\n',
        )
        result = resolve_profiles(config, "1.4", PROFILES, roles={}, material_uncertainty=True)
        challenge = result.challenge
        self.assertIsNotNone(challenge)
        assert challenge is not None
        self.assertEqual(challenge.recommended, ModelChoice("second", "deep"))
        self.assertEqual(challenge.provenance.layers, (Layer.USER,))
        self.assertEqual(tuple(role.role for role in result.roles), ("executor", "reviewer", "qa"))
