"""Marked verify requires a coordinator, not a statement in the workspace."""
import hashlib
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from test_bridge_guard import GuardFixture
from test_task_dag import MARKER, SCRIPT, microcontract


class ReceiptTests(GuardFixture):
    def setUp(self):
        super().setUp()
        self.artifacts()
        self.enterContext(patch.dict(os.environ, HOME=self.tmp.name))
        self.enterContext(patch.object(sys, 'path', [str(SCRIPT.parent), *sys.path]))
        import bridge_guard as guard
        self.guard = guard
        doc = Path(self.tmp.name) / '.agents/skills/sample/SKILL.md'
        doc.parent.mkdir(parents=True)
        doc.write_text('check result')
        registry = Path(self.tmp.name) / '.config/openspec/bridge-skills.tsv'
        registry.parent.mkdir(parents=True)
        registry.write_text('global:sample\t' + hashlib.sha256(doc.read_bytes()).hexdigest() + '\texecutor,reviewer\n')
        (self.change / 'plan.md').write_text(MARKER + 'Bridge skill contract: 1\n' +
            microcontract('1.1', writes='implementation.py') + '- Skills executor: global:sample\n'
            '- Skills reviewer: global:sample\n- Skills qa: none\n')
        code, result = self.run_guard('candidate')
        self.assertEqual(code, 0, result)
        self.digest = result['candidate']
        self.verdict(self.digest)
        self.args = guard.Arguments(command='verify', repo=str(self.repo), change=str(self.change),
                                    base='custom-base', require_coverage=False, require_skills=True)

    def test_claim_only_rejected(self):
        code, result = self.run_guard('verify')
        self.assertNotEqual(code, 0)
        self.assertIn('skill receipt', result['message'])

    def test_coordinator(self):
        def observe(root, change, candidate, plan):
            self.assertEqual((root, change, candidate), (self.repo, self.change, self.digest))
            self.assertEqual(plan, {'1.1': {'executor': ('global:sample',), 'reviewer': ('global:sample',), 'qa': ()}})
            return {('1.1', 'executor'): 'a'*64, ('1.1', 'reviewer'): 'b'*64}
        result = self.guard.run(self.args, receipts=observe)
        self.assertEqual(result['candidate'], self.digest)
        for bad in (True, {}, {('1.1', 'executor'): 'a'*64}, {('1.1', r): 'a'*64 for r in ('executor','reviewer')}):
            with self.assertRaises(self.guard.Invalid):
                self.guard.run(self.args, receipts=lambda *args: bad)

    def test_candidate_drift(self):
        def change(*args):
            (self.repo / 'implementation.py').write_text('drift')
            return {('1.1', 'executor'): 'a'*64, ('1.1', 'reviewer'): 'b'*64}
        with self.assertRaises(self.guard.Invalid):
            self.guard.run(self.args, receipts=change)
