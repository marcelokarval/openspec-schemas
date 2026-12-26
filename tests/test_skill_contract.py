"""End-to-end skill policy checks through the two installed entry points."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_task_dag import MARKER, SCRIPT, microcontract

HEADER = 'Bridge skill contract: 1\n'
ROLES = ('- Skills executor: global:db/design\n'
         '- Skills reviewer: global:review\n'
         '- Skills qa: none\n')


class SkillContractTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.change = self.root / 'change'
        self.change.mkdir()
        (self.change / 'tasks.md').write_text('- [ ] 1.2 Design\n- [ ] 2.7 Check\n')
        self.plan = MARKER + HEADER + microcontract('1.2') + ROLES + microcontract('2.7') + ROLES
        self.registry = self.root / '.config/openspec/bridge-skills.tsv'
        self.registry.parent.mkdir(parents=True)
        rows: list[str] = []
        for skill, roles in [('db/design', 'executor'), ('review', 'reviewer'), ('off', 'disabled')]:
            doc = self.root / '.agents/skills' / skill / 'SKILL.md'
            doc.parent.mkdir(parents=True)
            doc.write_text(f'---\nname: {doc.parent.name}\n---\n')
            digest = hashlib.sha256(doc.read_bytes()).hexdigest()
            rows.append(f'global:{skill}\t{digest}\t{roles}\n')
        self.registry.write_text(''.join(rows))

    def check(self, text: str, good: bool, *, strict: bool = False) -> None:
        (self.change / 'plan.md').write_text(text)
        for script, args in [(SCRIPT, []), (SCRIPT.with_name('bridge_guard.py'), ['planning'])]:
            if strict and not args:
                continue
            command = [sys.executable, '-B', str(script), *args, '--change', str(self.change)]
            if strict:
                command.append('--require-skills')
            proc = subprocess.run(command, text=True, capture_output=True, env={**os.environ, 'HOME': str(self.root)})
            self.assertNotIn('Traceback', proc.stderr)
            self.assertEqual(proc.returncode == 0, good, proc.stdout + proc.stderr)

    def test_two_ids_and_legacy(self) -> None:
        self.check(self.plan, True)
        legacy = self.plan.replace(HEADER, '').replace(ROLES, '')
        self.check(legacy, True)
        self.check(legacy, False, strict=True)
        self.check(self.plan, True, strict=True)

    def test_every_task_and_role(self) -> None:
        for bad in [self.plan.replace(ROLES, '', 1), self.plan.replace(ROLES, ROLES * 2, 1),
                    self.plan.replace('Skills qa', 'Skills other'), self.plan.replace(HEADER, ''),
                    self.plan.replace(HEADER, HEADER * 2), self.plan.replace(HEADER, HEADER + ROLES),
                    self.plan.replace(ROLES, '```\n' + ROLES + '```\n', 1)]:
            with self.subTest(plan=bad):
                self.check(bad, False)

    def test_origin_and_availability(self) -> None:
        for bad in ['global:unknown', 'global:off', 'global:review', 'other:db/design', 'global:../design',
                    'global:db/design, global:db/design', 'global:accelerate/x', 'design']:
            with self.subTest(skill=bad):
                self.check(self.plan.replace('global:db/design', bad, 1), False)

    def test_missing_changed_and_linked(self) -> None:
        doc = self.root / '.agents/skills/db/design/SKILL.md'
        data = doc.read_bytes()
        doc.write_text('changed')
        self.check(self.plan, False)
        doc.unlink()
        self.check(self.plan, False)
        foreign = self.root / 'outside'
        foreign.write_bytes(data)
        doc.symlink_to(foreign)
        self.check(self.plan, False)
        doc.unlink()
        doc.write_bytes(data)
        self.registry.unlink()
        self.check(self.plan, False)
