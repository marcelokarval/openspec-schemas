"""Exercise phase 5 policy contrasts using only simulated Git and directories."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
import unittest

from test_adoption import simulator
from test_benchmark import FIXTURE, add_second_host, observations

if TYPE_CHECKING:
    from bridge.transition import Files, Transition


SKILL = "skills/example/SKILL.md"
REFERENCE = "skills/example/references/rule.md"
REVIEW = "skills/review/SKILL.md"
PINS = ((SKILL, "reviewed-skill"), (REFERENCE, "reviewed-reference"), (REVIEW, "reviewed-review"))
FILES = (("catalog.json", "catalog"), *PINS)
BOOTSTRAP = (("AGENTS.md", "entry"), ("bootstrap.md", "minimal"), ("catalog.md", "lookup"), ("policy.md", "rules"))
ORDER = ("upstream", "clone", "switch", "activate")
CONSUMERS = ("service", "watcher", "hook", "launcher", "catalog", "harness", "absolute-path", "instructions")


class TransitionTest(unittest.TestCase):
    def initial(self):
        sim = simulator()
        source = sim.Source("remote:agents-global", "revision-merged", FILES)
        inventory = (
            sim.Item(SKILL, ("unpushed", "staged"), "integrate"),
            sim.Item(REFERENCE, ("unstaged", "untracked"), "integrate"),
            sim.Item("cache", ("ignored",), "exclude"),
            sim.Item("private", ("linked", "unique"), "retain"),
        )
        paths = (SKILL, REFERENCE)
        git = sim.GitFixture(
            source, source, FILES, inventory, ("approved-commit",), "pr-42",
            sim.MergeProof("pr-42", "default", ("approved-commit",), paths, True, "revision-merged"),
        )
        old = sim.Directory("old-tree", (("private", "unique-data"), *FILES))
        fs = sim.FileSystemFixture(old)
        checks = sim.SwitchChecks(CONSUMERS, CONSUMERS)
        reads = tuple(sim.Consumer(name, f"fresh-{name}", ("clone-tree",), ("pt-BR", "en"),
                                   ("global:example", "global:review"), "editorial-only", PINS)
                      for name in CONSUMERS)
        continuity = sim.Continuity(BOOTSTRAP, BOOTSTRAP, reads, sim.Benchmark("fixture", 144, "gain"),
                                    ("global:example", "global:review"), PINS)
        return sim.Transition(git, fs, checks, continuity)

    def through(self, length: int, state: Transition | None = None) -> Transition:
        advance = simulator().advance
        if state is None:
            state = self.initial()
        for stage in ORDER[:length]:
            state = advance(state, stage)
        return state

    def skill_library(self, files: Files, skills: tuple[str, ...], pins: Files) -> Transition:
        initial = self.initial()
        source = replace(initial.git.reviewed, files=files)
        git = replace(initial.git, reviewed=source, remote=source, local=files,
                      inventory=initial.git.inventory[2:], commits=(), approved_pr=None, merge=None)
        old = initial.fs.active
        assert old is not None
        fs = replace(initial.fs, active=replace(old, files=(("private", "unique-data"), *files)))
        proof = initial.continuity
        consumers = tuple(replace(item, mandatory=skills, pins=pins) for item in proof.consumers)
        return replace(initial, git=git, fs=fs, continuity=replace(
            proof, required_skills=skills, required_pins=pins, consumers=consumers))

    def test_ac_upstream_merged_requires_complete_reviewed_commit_and_tree(self) -> None:
        initial = self.initial()
        advanced = simulator().advance(initial, "upstream")
        self.assertIsNone(advanced.hold)
        self.assertEqual(advanced.completed, ("upstream",))
        self.assertEqual((advanced.fs, advanced.effects), (initial.fs, ()))

    def test_ac_upstream_merged_proves_parity_without_a_fake_pr(self) -> None:
        sim = simulator()
        initial = self.initial()
        git = replace(initial.git, inventory=initial.git.inventory[2:], commits=(), approved_pr=None, merge=None)
        advanced = sim.advance(replace(initial, git=git), "upstream")
        self.assertEqual((advanced.hold, advanced.completed, advanced.effects), (None, ("upstream",), ()))
        redundant = replace(git, approved_pr="pr-42", merge=initial.git.merge)
        self.assertEqual(sim.advance(replace(initial, git=redundant), "upstream").hold, "parity-proof")
        changed = tuple((path, "extra local edit" if path == REFERENCE else data) for path, data in FILES)
        self.assertEqual(sim.advance(replace(initial, git=replace(git, local=changed)), "upstream").hold,
                         "local-drift")

    def test_ac_upstream_stop_unmerged_wrong_tree_or_unclassified_data(self) -> None:
        sim = simulator()
        initial = self.initial()
        git = initial.git
        proof = git.merge
        assert proof is not None
        for altered, diagnostic in (
            (replace(git, merge=replace(proof, merged_revision=None)), "merge-proof"),
            (replace(git, merge=replace(proof, target="other")), "merge-proof"),
            (replace(git, merge=replace(proof, id="another-pr")), "merge-proof"),
            (replace(git, merge=replace(proof, commits=("different-commit",))), "merge-proof"),
            (replace(git, merge=replace(proof, paths=(SKILL,))), "merge-proof"),
            (replace(git, merge=replace(proof, paths=(*proof.paths, "private"))), "merge-proof"),
            (replace(git, merge=replace(proof, checks_passed=False)), "merge-proof"),
            (replace(git, remote=replace(git.remote, files=tuple(row for row in FILES if row[0] != REFERENCE))),
             "remote-tree"),
            (replace(git, inventory=(*git.inventory, sim.Item("secret", ("unique",), "unclassified"))), "inventory"),
            (replace(git, complete=False), "inventory"),
        ):
            with self.subTest(altered=altered):
                held = sim.advance(replace(initial, git=altered), "upstream")
                self.assertEqual((held.hold, held.fs, held.effects, held.completed), (diagnostic, initial.fs, (), ()))

    def test_ac_upstream_stop_late_local_change_invalidates_clone_gate(self) -> None:
        sim = simulator()
        state = self.through(1)
        late_git = replace(state.git, local=(*FILES, ("late", "new bytes")))
        held = sim.advance(replace(state, git=late_git), "clone")
        self.assertEqual((held.hold, held.fs, held.effects), ("local-drift", state.fs, ()))

    def test_ac_upstream_stop_reconciles_actual_tree_before_merge_readback_or_parity(self) -> None:
        sim = simulator()
        initial = self.initial()
        active = initial.fs.active
        assert active is not None
        private = (("private", "unique-data"),)
        without_reference = tuple(row for row in FILES if row[0] != REFERENCE)
        for parity in (False, True):
            git = initial.git
            if parity:
                git = replace(git, inventory=git.inventory[2:], commits=(), approved_pr=None, merge=None)
            for case, tree, inventory, diagnostic in (
                ("missing-tracked", (*private, *without_reference), git.inventory, "active-drift"),
                ("edited-skill", (*private, *((path, "local edit" if path == SKILL else data) for path, data in FILES)),
                 git.inventory, "active-drift"),
                ("edited-reference", (*private, *without_reference, (REFERENCE, "local edit")),
                 git.inventory, "active-drift"),
                ("duplicate-path", (*active.files, FILES[1]), git.inventory, "active-drift"),
                ("ambiguous-path", (*active.files, ("./private", "alias")), git.inventory, "active-drift"),
                ("file-parent", (*active.files, ("private/child", "unique")), git.inventory, "active-drift"),
                ("unclassified-private", active.files, git.inventory[:-1], "inventory"),
                ("unclassified-cache", (*active.files, ("cache", "ignored bytes")),
                 (*git.inventory[:-2], git.inventory[-1]), "inventory"),
                ("unclassified-extra", (*active.files, ("new", "unknown")), git.inventory, "inventory"),
            ):
                with self.subTest(parity=parity, case=case):
                    state = replace(initial, fs=replace(initial.fs, active=replace(active, files=tree)),
                                    git=replace(git, inventory=inventory))
                    held = sim.advance(state, "upstream")
                    self.assertEqual(held, replace(state, hold=diagnostic))
                    self.assertEqual(sim.advance(held, "clone"), held)

    def test_ac_upstream_merged_accepts_classified_extras_without_cloning_them(self) -> None:
        sim = simulator()
        initial = self.initial()
        active = initial.fs.active
        assert active is not None
        active = replace(active, files=(("cache", "ignored bytes"), *reversed(active.files)))
        state = replace(initial, fs=replace(initial.fs, active=active))
        accepted = sim.advance(sim.advance(state, "upstream"), "clone")
        clone = accepted.fs.clone
        assert clone is not None
        self.assertEqual((accepted.completed, accepted.hold, accepted.effects), (ORDER[:2], None, ("clone",)))
        self.assertEqual((accepted.fs.active, clone.tree.files), (active, FILES))

    def test_ac_clone_ok_independent_clean_checkout(self) -> None:
        state = self.through(2)
        clone = state.fs.clone
        assert clone is not None
        self.assertEqual((state.hold, state.completed, state.effects), (None, ("upstream", "clone"), ("clone",)))
        self.assertEqual(state.fs.active, self.initial().fs.active)
        self.assertEqual((clone.tree.files, clone.source, clone.clean), (FILES, state.git.reviewed, True))
        self.assertNotEqual(clone.tree.identity, state.fs.active.identity if state.fs.active else None)
        self.assertFalse(clone.tree.link)
        self.assertIsNone(state.fs.preserved)

    def test_ac_clone_stop_occupied_drift_or_failed_readback(self) -> None:
        sim = simulator()
        state = self.through(1)
        git = state.git
        for altered, diagnostic in (
            (replace(state, fs=replace(state.fs, destination_occupied=True)), "clone-occupied"),
            (replace(state, git=replace(git, remote=replace(git.remote, origin="other"))), "remote-tree"),
            (replace(state, git=replace(git, remote=replace(git.remote, revision="new-tip"))), "remote-tree"),
            (replace(state, fs=replace(state.fs, clone_clean=False)), "clone-readback"),
            (replace(state, fs=replace(state.fs, clone_link=True)), "clone-readback"),
            (replace(state, fs=replace(state.fs, clone_approved=False)), "clone-preconditions"),
            (replace(state, fs=replace(state.fs, space=False)), "clone-preconditions"),
        ):
            with self.subTest(altered=altered):
                held = sim.advance(altered, "clone")
                self.assertEqual((held.hold, held.completed, held.fs.active), (diagnostic, ("upstream",), state.fs.active))
                if diagnostic == "clone-readback":
                    self.assertEqual(held.effects, ("clone",))
                    self.assertIsNotNone(held.fs.clone)
                else:
                    self.assertEqual((held.effects, held.fs), ((), altered.fs))

    def test_ac_switch_order_preserves_identity_before_creating_distinct_root(self) -> None:
        sim = simulator()
        state = self.through(2)
        switched = sim.advance(state, "switch")
        self.assertEqual(switched.effects, ("clone", "rename", "observe-preserved", "mkdir"))
        self.assertEqual(switched.fs.preserved, state.fs.active)
        self.assertEqual(switched.fs.clone, state.fs.clone)
        self.assertEqual(switched.fs.active, sim.Directory("new-tree", ()))
        self.assertEqual(switched.completed, ("upstream", "clone", "switch"))

    def test_ac_switch_stop_collision_missing_window_or_late_change(self) -> None:
        sim = simulator()
        state = self.through(2)
        active = state.fs.active
        assert active is not None
        for altered, diagnostic in (
            (replace(state, fs=replace(state.fs, preserved=sim.Directory("occupied", ()))), "switch-collision"),
            (replace(state, fs=replace(state.fs, active=replace(active, files=(*active.files, ("late", "new"))))),
             "active-drift"),
            (replace(state, fs=replace(state.fs, active=replace(active, link=True))), "active-drift"),
            (replace(state, checks=replace(state.checks, quiescent=False)), "switch-preconditions"),
            (replace(state, checks=replace(state.checks, window=False)), "switch-preconditions"),
            (replace(state, checks=replace(state.checks, paired=False)), "switch-preconditions"),
            (replace(state, checks=replace(state.checks, mapped=CONSUMERS[:-1])), "switch-preconditions"),
            (replace(state, checks=replace(state.checks, filesystem_safe=False)), "switch-preconditions"),
            (replace(state, checks=replace(state.checks, recovery_entry=False)), "switch-preconditions"),
        ):
            with self.subTest(altered=altered):
                held = sim.advance(altered, "switch")
                self.assertEqual((held.hold, held.fs, held.effects), (diagnostic, altered.fs, ("clone",)))

    def test_ac_switch_stop_creation_interrupt_requires_safe_approved_restore(self) -> None:
        sim = simulator()
        state = self.through(2)
        interrupted = sim.advance(state, "switch", fault="create")
        self.assertEqual((interrupted.hold, interrupted.fs.active, interrupted.fs.preserved, interrupted.effects),
                         ("creation-interrupted", None, state.fs.active, ("clone", "rename", "observe-preserved")))
        self.assertEqual(sim.recover(interrupted).hold, "recovery-unapproved")
        recovered = sim.recover(interrupted, approved=True)
        self.assertEqual((recovered.hold, recovered.fs.active, recovered.fs.preserved, recovered.fs.clone),
                         ("restored-recheck", state.fs.active, None, state.fs.clone))
        occupied = replace(interrupted, fs=replace(interrupted.fs, active=sim.Directory("late", (("new", "data"),))))
        self.assertEqual(sim.recover(occupied, approved=True).fs, occupied.fs)
        self.assertEqual(sim.recover(occupied, approved=True).hold, "recovery-unsafe")
        preserved = interrupted.fs.preserved
        assert preserved is not None
        changed = replace(interrupted, fs=replace(interrupted.fs, preserved=replace(preserved, files=())))
        self.assertEqual(sim.recover(changed, approved=True).hold, "recovery-unsafe")

    def test_ac_switch_stop_refuses_incomplete_or_ambiguous_frozen_activation_requirements(self) -> None:
        sim = simulator()
        initial = self.initial()
        proof = initial.continuity
        for case, changed in (
            ("empty-allowlist", replace(proof, allowlist=())),
            ("duplicate-bootstrap", replace(proof, allowlist=(*BOOTSTRAP, BOOTSTRAP[0]))),
            ("ambiguous-bootstrap", replace(proof, allowlist=(*BOOTSTRAP, ("./AGENTS.md", "alias")))),
            ("bootstrap-file-parent", replace(proof, allowlist=(*BOOTSTRAP, ("AGENTS.md/child", "alias")))),
            ("empty-skills", replace(proof, required_skills=())),
            ("duplicate-skill", replace(proof, required_skills=(*proof.required_skills, proof.required_skills[0]))),
            ("ambiguous-skill", replace(proof, required_skills=("global:example/../other",))),
            ("empty-pins", replace(proof, required_pins=())),
            ("omitted-reference-pin", replace(proof, required_pins=tuple(row for row in PINS if row[0] != REFERENCE))),
            ("wrong-pin", replace(proof, required_pins=((SKILL, "wrong"), *PINS[1:]))),
            ("missing-pin-target", replace(proof, required_pins=(*proof.required_pins, ("missing", "value")))),
            ("duplicate-pin", replace(proof, required_pins=(*proof.required_pins, proof.required_pins[0]))),
            ("ambiguous-pin", replace(proof, required_pins=(*proof.required_pins, ("./" + SKILL, "reviewed-skill")))),
        ):
            with self.subTest(case=case):
                state = replace(initial, continuity=changed)
                cloned = sim.advance(sim.advance(state, "upstream"), "clone")
                self.assertEqual((cloned.hold, cloned.completed, cloned.effects), (None, ORDER[:2], ("clone",)))
                self.assertEqual(sim.advance(cloned, "switch"), replace(cloned, hold="activation-preconditions"))

    def test_ac_switch_stop_refuses_changed_expectations_even_if_still_well_formed(self) -> None:
        sim = simulator()
        state = self.through(2)
        proof = state.continuity
        for case, changed in (
            ("allowlist", replace(proof, allowlist=(("AGENTS.md", "different"), *BOOTSTRAP[1:]))),
            ("skills", replace(proof, required_skills=("global:review",))),
            ("pins", replace(proof, required_pins=(*proof.required_pins, FILES[0]))),
        ):
            with self.subTest(case=case):
                stale = replace(state, continuity=changed)
                self.assertEqual(sim.advance(stale, "switch"), replace(stale, hold="activation-preconditions"))

    def test_ac_switch_stop_requires_each_global_skill_document_even_if_readbacks_agree(self) -> None:
        sim = simulator()
        without_review = tuple(row for row in PINS if row[0] != REVIEW)
        for case, skills, pins in (
            ("absent-id-with-original-pins", ("global:absent",), PINS),
            ("missing-document", ("global:example", "global:review"), without_review),
            ("blank-document", ("global:example", "global:review"), (*without_review, (REVIEW, ""))),
            ("whitespace-document", ("global:example", "global:review"), (*without_review, (REVIEW, " \t\n"))),
            ("missing-origin", ("review",), PINS),
            ("wrong-origin", ("local:review",), PINS),
            ("catalog-only-clone", ("global:review",), ()),
        ):
            with self.subTest(case=case):
                files = (FILES[0], *pins)
                state = self.skill_library(files, skills, pins or (FILES[0],))
                cloned = self.through(2, state)
                self.assertEqual((cloned.hold, cloned.completed, cloned.effects), (None, ORDER[:2], ("clone",)))
                self.assertEqual(sim.advance(cloned, "switch"), replace(cloned, hold="activation-preconditions"))

    def test_ac_switch_order_accepts_a_pinned_nested_global_skill(self) -> None:
        sim = simulator()
        pins = (*PINS[:2], ("skills/team/review/SKILL.md", "nested review document"))
        state = self.skill_library((FILES[0], *pins), ("global:example", "global:team/review"), pins)
        final = self.through(4, state)
        self.assertEqual((final.hold, final.completed, final.effects),
                         (None, ORDER, ("clone", "rename", "observe-preserved", "mkdir", "activate")))
        self.assertEqual((final.fs.active, final.fs.preserved), (sim.Directory("new-tree", BOOTSTRAP), state.fs.active))

    def test_ac_switch_stop_requires_exact_nonblank_bootstrap_roles_even_if_readbacks_agree(self) -> None:
        sim = simulator()
        initial = self.initial()
        for case, surface in (
            ("single-blank-entry", (("AGENTS.md", ""),)),
            ("missing-policy", BOOTSTRAP[:-1]),
            ("blank-entry", (("AGENTS.md", ""), *BOOTSTRAP[1:])),
            ("whitespace-policy", (*BOOTSTRAP[:-1], ("policy.md", " \t\n"))),
            ("extra-catalog", (*BOOTSTRAP, FILES[0])),
            ("extra-skill", (*BOOTSTRAP, PINS[0])),
            ("substituted-catalog", (*BOOTSTRAP[:2], ("catalog.json", "full catalog"), BOOTSTRAP[-1])),
        ):
            with self.subTest(case=case):
                state = replace(initial, continuity=replace(initial.continuity, allowlist=surface, observed=surface))
                cloned = self.through(2, state)
                self.assertEqual((cloned.hold, cloned.completed, cloned.effects), (None, ORDER[:2], ("clone",)))
                self.assertEqual(sim.advance(cloned, "switch"), replace(cloned, hold="activation-preconditions"))

    def test_ac_switch_order_does_not_require_future_activation_observations(self) -> None:
        sim = simulator()
        state = self.through(2)
        pending = replace(state.continuity, observed=(), consumers=(), benchmark=None)
        switched = sim.advance(replace(state, continuity=pending), "switch")
        self.assertEqual((switched.hold, switched.completed, switched.effects),
                         (None, ORDER[:3], ("clone", "rename", "observe-preserved", "mkdir")))
        self.assertEqual((switched.fs.preserved, switched.fs.clone), (state.fs.active, state.fs.clone))
        activated = sim.advance(switched, "activate")
        self.assertEqual((activated.hold, activated.completed), ("bootstrap-surface", ORDER[:3]))

    def test_ac_continuity_ok_minimal_fresh_bilingual_with_synthetic_benchmark(self) -> None:
        from bridge.benchmark import compare

        sim = simulator()
        state = self.through(3)
        fixture = FIXTURE.read_bytes()
        data = observations(fixture)
        add_second_host(data)
        benchmark = compare(fixture, data)
        self.assertEqual((benchmark["pairs"], benchmark["measured_gain"]), (144, False))
        evidence = sim.Benchmark(str(benchmark["environment"]), int(str(benchmark["pairs"])),
                                 str(benchmark["verdict"]))
        result = sim.advance(replace(state, continuity=replace(state.continuity, benchmark=evidence)), "activate")
        self.assertEqual((result.hold, result.completed, result.effects[-1]), (None, ORDER, "activate"))
        self.assertEqual(result.fs.active, sim.Directory("new-tree", BOOTSTRAP))
        self.assertEqual((result.fs.preserved, result.fs.clone), (state.fs.preserved, state.fs.clone))
        self.assertFalse(result.execution_authorized)
        self.assertIsNone(result.live_level)

    def test_ac_continuity_stop_incomplete_stale_or_conflicting_readback(self) -> None:
        sim = simulator()
        state = self.through(3)
        evidence = state.continuity
        first, *rest = evidence.consumers
        for different, diagnostic in (
            (replace(evidence, consumers=tuple(rest)), "consumer-readback"),
            (replace(evidence, consumers=(replace(first, roots=("old-tree",)), *rest)), "consumer-readback"),
            (replace(evidence, consumers=(replace(first, session=""), *rest)), "consumer-readback"),
            (replace(evidence, consumers=(replace(first, languages=("en",)), *rest)), "consumer-readback"),
            (replace(evidence, consumers=(replace(first, mandatory=()), *rest)), "consumer-readback"),
            (replace(evidence, consumers=(replace(first, none_reason=""), *rest)), "consumer-readback"),
            (replace(evidence, consumers=(replace(first, pins=((SKILL, "wrong-bytes"), *PINS[1:])), *rest)),
             "consumer-readback"),
            (replace(evidence, consumers=(replace(first, links_resolved=False), *rest)), "consumer-readback"),
            (replace(evidence, benchmark=None), "benchmark-proof"),
            (replace(evidence, benchmark=sim.Benchmark("observed", 144, "gain")), "benchmark-proof"),
            (replace(evidence, benchmark=sim.Benchmark("fixture", 144, "regression")), "benchmark-proof"),
            (replace(evidence, observed=(*BOOTSTRAP, ("extra", "whole catalog"))), "bootstrap-surface"),
        ):
            with self.subTest(different=different):
                result = sim.advance(replace(state, continuity=different), "activate")
                self.assertEqual((result.hold, result.completed, result.fs.preserved, result.fs.clone),
                                 (diagnostic, ORDER[:3], state.fs.preserved, state.fs.clone))
                self.assertFalse(result.execution_authorized)
                self.assertEqual(sim.recover(result, approved=True).fs, result.fs)

    def test_ac_continuity_stop_late_unique_data_preserves_both_trees(self) -> None:
        sim = simulator()
        state = self.through(3)
        late = replace(state, fs=replace(state.fs, active=sim.Directory("new-tree", (("unique", "keep"),))))
        result = sim.advance(late, "activate")
        self.assertEqual((result.hold, result.fs, result.effects), ("active-drift", late.fs, state.effects))
        self.assertEqual(sim.recover(result, approved=True).fs, late.fs)

    def test_ac_continuity_stop_does_not_accept_a_partial_or_substituted_readback(self) -> None:
        sim = simulator()
        state = self.through(3)
        evidence = state.continuity
        first, *rest = evidence.consumers
        for changed in (
            replace(first, mandatory=first.mandatory[:1]),
            replace(first, mandatory=("global:other", *first.mandatory[1:])),
            replace(first, pins=tuple(row for row in first.pins if row[0] != REFERENCE)),
            replace(first, languages=("en", "en", "pt-BR")),
        ):
            with self.subTest(changed=changed):
                result = sim.advance(replace(state, continuity=replace(evidence, consumers=(changed, *rest))),
                                     "activate")
                self.assertEqual((result.hold, result.completed), ("consumer-readback", ORDER[:3]))

    def test_out_of_order_and_interruptions_at_every_stage_advance_no_gate(self) -> None:
        sim = simulator()
        for index, stage in enumerate(ORDER):
            state = self.through(index)
            next_stage = ORDER[(index + 1) % len(ORDER)]
            with self.subTest(stage=stage, fault="order"):
                self.assertEqual(sim.advance(state, next_stage).hold, "out-of-order")
            for where in ("before", "after"):
                with self.subTest(stage=stage, fault=where):
                    interrupted = sim.advance(state, stage, fault=where)
                    self.assertEqual((interrupted.hold, interrupted.completed), (f"{stage}-interrupted", ORDER[:index]))
                    if where == "before":
                        self.assertEqual((interrupted.fs, interrupted.effects), (state.fs, state.effects))
                    self.assertEqual(sim.advance(interrupted, next_stage), interrupted)
