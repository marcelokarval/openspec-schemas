"""Offline contrasts for BR-REHEARSE; no real installation or host sessions."""

from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
from importlib.util import find_spec
import json
import unittest


def simulator():
    # This slice adds the implementation after the policy tests' RED run.
    if find_spec("bridge.transition") is None:
        raise AssertionError("No simulated adoption and transition policy to evaluate")
    from bridge import transition

    return transition


class AdoptionTest(unittest.TestCase):
    def journey(self):
        sim = simulator()
        files = (("notes", "keep"), ("result", "reviewed"))
        candidate = sha256(json.dumps(files, separators=(",", ":")).encode("ascii")).hexdigest()
        change = sim.Change(("1.3", "3.3"), ("AC-PROOF-VALID", "AC-PROOF-INVALID"), candidate, "pass")
        plan = sim.Handoff("planner-host", "plan-session", "planner", "plan-root", change)
        consumer = sim.Handoff("consumer-host", "fresh-session", "executor", "isolated-root", change)
        fixture = sim.Workspace("isolated-root", (("notes", "keep"), ("result", "pending")))
        grant = sim.FixtureGrant("consumer-host", "fresh-session", "isolated-root", candidate, ("result",))
        proof = (
            sim.Readback("review", "review-id", "review-session", "reviewer", candidate, "pass"),
            sim.Readback("verify", "first-id", "verify-session", "verifier", candidate, "pass"),
            sim.Readback("retrospective", "retro-id", "verify-session", "verifier", candidate, "pass"),
            sim.Readback("reverify", "second-id", "verify-session", "verifier", candidate, "pass"),
        )
        return plan, consumer, fixture, grant, proof

    def test_ac_rehearse_ok_clean_install_and_remove_leave_original_tools(self) -> None:
        sim = simulator()
        original = (("native-tool", "original"),)
        installed = sim.install(original, "reviewed")
        self.assertEqual(installed.settings, (("bridge", "reviewed"), ("native-tool", "original")))
        removed = sim.restore(installed, installed.settings, approved=True)
        self.assertEqual((removed.status, removed.settings), ("restored", original))

    def test_ac_rehearse_ok_upgrade_and_remove_preserve_unrelated_settings(self) -> None:
        sim = simulator()
        original = (("bridge", "previous"), ("plugins", "keep-plugin"))
        installed = sim.install(original, "reviewed")
        self.assertEqual(installed.settings, (("bridge", "reviewed"), ("plugins", "keep-plugin")))
        current = (*installed.settings, ("new-unrelated", "retain"))
        self.assertEqual(sim.restore(installed, current, approved=True).settings,
                         (("bridge", "previous"), ("new-unrelated", "retain"), ("plugins", "keep-plugin")))

    def test_ac_rehearse_ok_fresh_cross_host_scope_and_exact_two_verifies(self) -> None:
        sim = simulator()
        plan, consumer, fixture, grant, proof = self.journey()
        result = sim.rehearse(plan, consumer, fixture, grant, (("result", "reviewed"),), proof)
        self.assertEqual(result.status, "rehearsed")
        self.assertEqual(result.workspace.files, (("notes", "keep"), ("result", "reviewed")))
        self.assertEqual(fixture.files, (("notes", "keep"), ("result", "pending")))
        self.assertEqual(result.completed, ("consume", "execute", "review", "verify", "retrospective", "reverify"))
        self.assertEqual(result.change, plan.change)
        self.assertFalse(result.execution_authorized)
        self.assertIsNone(result.live_level)

    def test_ac_rehearse_hold_when_fresh_consumer_is_missing_or_not_equivalent(self) -> None:
        sim = simulator()
        plan, consumer, fixture, grant, proof = self.journey()
        for observed in (None, replace(consumer, host=plan.host), replace(consumer, session=plan.session),
                         replace(consumer, history=("old conversation",)), replace(consumer, root=plan.root),
                         replace(consumer, change=replace(plan.change, tasks=("1.3",))),
                         replace(consumer, change=replace(plan.change, contrasts=("AC-PROOF-VALID",))),
                         replace(consumer, change=replace(plan.change, candidate="b" * 64)),
                         replace(consumer, change=replace(plan.change, verdict="hold"))):
            with self.subTest(observed=observed):
                result = sim.rehearse(plan, observed, fixture, grant, (("result", "reviewed"),), proof)
                self.assertEqual((result.status, result.workspace, result.completed),
                                 ("consumer-unproven", fixture, ()))

    def test_ac_rehearse_hold_rejects_ungranted_or_out_of_fixture_execution(self) -> None:
        sim = simulator()
        plan, consumer, fixture, grant, proof = self.journey()
        for scoped_grant, edits in (
            (None, (("result", "reviewed"),)),
            (replace(grant, session="old-session"), (("result", "reviewed"),)),
            (replace(grant, root="other-root"), (("result", "reviewed"),)),
            (replace(grant, candidate="0" * 64), (("result", "reviewed"),)),
            (grant, (("result", "reviewed"), ("notes", "overwritten"))),
        ):
            with self.subTest(grant=scoped_grant, edits=edits):
                result = sim.rehearse(plan, consumer, fixture, scoped_grant, edits, proof)
                self.assertEqual((result.status, result.workspace, result.completed),
                                 ("fixture-scope", fixture, ("consume",)))

    def test_ac_rehearse_hold_candidate_drift_before_review(self) -> None:
        sim = simulator()
        plan, consumer, fixture, grant, proof = self.journey()
        result = sim.rehearse(plan, consumer, fixture, grant, (("result", "different"),), proof)
        self.assertEqual((result.status, result.completed), ("candidate-drift", ("consume",)))
        self.assertEqual(result.workspace, fixture)

    def test_ac_rehearse_hold_never_admits_an_ambiguous_fixture_operand(self) -> None:
        sim = simulator()
        plan, consumer, fixture, grant, proof = self.journey()
        for path in ("../escape", "/absolute", "sub//result", "./result"):
            with self.subTest(path=path):
                workspace = replace(fixture, files=((path, "pending"),))
                scoped = replace(grant, writes=(path,))
                result = sim.rehearse(plan, consumer, workspace, scoped, ((path, "reviewed"),), proof)
                self.assertEqual((result.status, result.workspace), ("fixture-scope", workspace))

    def test_ac_rehearse_hold_missing_conflicting_or_replayed_readback(self) -> None:
        sim = simulator()
        plan, consumer, fixture, grant, proof = self.journey()
        for readback, expected in (
            (proof[:0], "review"), (proof[:1], "verify"), (proof[:2], "retrospective"), (proof[:3], "reverify"),
            ((replace(proof[0], actor=consumer.actor), *proof[1:]), "review"),
            ((replace(proof[0], session=plan.session), *proof[1:]), "review"),
            ((proof[0], replace(proof[1], actor=proof[0].actor), *proof[2:]), "verify"),
            ((proof[0], proof[2], proof[1], proof[3]), "verify"),
            ((*proof[:3], replace(proof[3], id=proof[1].id)), "reverify"),
            ((*proof[:3], replace(proof[3], candidate="b" * 64)), "reverify"),
            ((*proof[:3], replace(proof[3], verdict="hold")), "reverify"),
            ((*proof, proof[3]), "extra"),
        ):
            with self.subTest(expected=expected, readback=readback):
                result = sim.rehearse(plan, consumer, fixture, grant, (("result", "reviewed"),), readback)
                self.assertEqual(result.status, f"readback-{expected}")
                self.assertIsNone(result.change)
                self.assertFalse(result.execution_authorized)

    def test_ac_rehearse_hold_interrupted_install_recovers_only_unchanged_owned_state(self) -> None:
        sim = simulator()
        original = (("bridge", "previous"), ("tool", "usable"))
        interrupted = sim.install(original, "candidate", interrupted=True)
        self.assertEqual(interrupted.status, "install-interrupted")
        safe = sim.restore(interrupted, interrupted.settings, approved=True)
        self.assertEqual((safe.status, safe.settings), ("restored", original))
        unique = (("bridge", "new unique setting"), ("tool", "usable"))
        refused = sim.restore(interrupted, unique, approved=True)
        self.assertEqual((refused.status, refused.settings), ("unique-settings", unique))
        self.assertEqual(sim.restore(interrupted, interrupted.settings).status, "recovery-unapproved")
