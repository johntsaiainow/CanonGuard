"""CanonGuard v1.1 Beta 1: real CLI end-to-end acceptance (synthetic corpus)."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from event_evidence import make_evidence, candidate, new_registry
from character_participation import make_link as participation_link, new_graph as participation_graph
from temporal_relationship import make_link as temporal_link, new_graph as temporal_graph
from cross_episode_link import make_link as cross_link, new_graph as cross_graph


class Beta1Acceptance(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.incoming = self.base / 'incoming'
        self.incoming.mkdir()
        self.data = self.base / 'data'
        self.data.mkdir()
        self.reports = self.base / 'reports'
        self.reports.mkdir()
        self.lines = {
            'S01E01.md': b'Ballroom collapses.\n',
            'S01E02.md': b'Before the dance, the team prepares.\n',
            'S01E30.md': b'The collapse from another viewpoint.\n',
        }
        for name, contents in self.lines.items():
            (self.incoming / name).write_bytes(contents)
        a = make_evidence(self.incoming, 'S01E01.md', 1)
        b = make_evidence(self.incoming, 'S01E02.md', 1)
        c = make_evidence(self.incoming, 'S01E30.md', 1)
        self.events = new_registry([
            candidate(self.incoming, event_id='dance', summary='Opening account', evidence=a,
                      evidence_kind='depicted_event', episode_key='S01E01'),
            candidate(self.incoming, event_id='prep', summary='Preparation', evidence=b,
                      evidence_kind='depicted_event', episode_key='S01E02'),
            candidate(self.incoming, event_id='finale', summary='Other viewpoint', evidence=c,
                      evidence_kind='depicted_event', episode_key='S01E30'),
        ])
        self.characters = [{'character_id': 'carrie', 'canonical_name': 'Carrie', 'aliases': ['Carrie']}]
        self.participation = participation_graph([participation_link(
            link_id='p1', event_id='dance', character_id='carrie',
            relation='participant', evidence=a)])
        self.temporal = temporal_graph([temporal_link(
            link_id='t1', left_event_id='prep', right_event_id='dance',
            relation='BEFORE', evidence=b)])
        self.cross = cross_graph([cross_link(
            link_id='x1', left_event_id='dance', right_event_id='finale',
            relation='SAME_EVENT_CANDIDATE', left_evidence=a, right_evidence=c)])
        for name, value in [('events', self.events), ('characters', {'characters': self.characters}),
                            ('participation', self.participation), ('temporal', self.temporal),
                            ('cross', self.cross)]:
            (self.data / (name + '.json')).write_text(json.dumps(value), encoding='utf-8')

    def run_cli(self, *extra):
        args = [sys.executable, str(ROOT / 'story_intelligence.py'),
                '--incoming', str(self.incoming), '--events', str(self.data / 'events.json'),
                '--characters', str(self.data / 'characters.json'),
                '--participation', str(self.data / 'participation.json'),
                '--temporal', str(self.data / 'temporal.json'),
                '--cross-episode', str(self.data / 'cross.json'), *map(str, extra)]
        return subprocess.run(args, capture_output=True, text=True, check=False)

    def snapshot(self):
        return {str(p.relative_to(self.incoming)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.incoming.rglob('*') if p.is_file()}

    def test_full_pipeline_four_engines(self):
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report['summary']['module_count'], 4)
        self.assertEqual(report['summary']['status'], 'VERIFIED')
        self.assertEqual(set(report['validations']), {'events', 'participation', 'temporal', 'cross_episode'})
        self.assertEqual(report['skipped'], [])

    def test_candidate_identity_not_promoted(self):
        report = json.loads(self.run_cli().stdout)
        row = report['validations']['cross_episode']['results'][0]
        self.assertTrue(row['verified'])
        self.assertFalse(row['identity_confirmed'])
        self.assertFalse(row['canon_confirmed'])
        self.assertFalse(row['merge_performed'])
        self.assertFalse(report['policy']['automatic_canon_mutation'])
        self.assertFalse(report['policy']['verified_evidence_is_canon'])

    def test_event_and_character_filters(self):
        proc = self.run_cli('--event-id', 'dance', '--character-id', 'carrie',
                            '--episode-key', 'S01E30')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report['queries']['participation']['result_count'], 1)
        self.assertEqual(report['queries']['temporal']['result_count'], 1)
        self.assertEqual(report['queries']['cross_episode']['result_count'], 1)

    def test_modified_source_fails_closed(self):
        (self.incoming / 'S01E30.md').write_bytes(b'Edited account.\n')
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertEqual(report['summary']['status'], 'EVIDENCE_INVALID')
        self.assertFalse(report['validations']['cross_episode']['results'][0]['verified'])

    def test_order_cycle_requires_review(self):
        graph = self.temporal
        graph['links'].append(temporal_link(link_id='t2', left_event_id='dance',
                            right_event_id='prep', relation='BEFORE',
                            evidence=self.events['events'][0]['evidence'][0]))
        (self.data / 'temporal.json').write_text(json.dumps(graph), encoding='utf-8')
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertEqual(report['summary']['status'], 'REVIEW_REQUIRED')
        self.assertIn('ORDER_CYCLE', [d['type'] for d in report['validations']['temporal']['diagnostics']])

    def test_conflicting_cross_accounts_require_review(self):
        graph = self.cross
        graph['links'].append(cross_link(link_id='x2', left_event_id='dance',
                            right_event_id='finale', relation='CONTRADICTORY_ACCOUNT',
                            left_evidence=self.events['events'][0]['evidence'][0],
                            right_evidence=self.events['events'][2]['evidence'][0]))
        (self.data / 'cross.json').write_text(json.dumps(graph), encoding='utf-8')
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertEqual(report['summary']['status'], 'REVIEW_REQUIRED')
        self.assertIn('MULTIPLE_RELATION_CANDIDATES',
                      [d['type'] for d in report['validations']['cross_episode']['diagnostics']])

    def test_manuscripts_and_inputs_remain_unchanged(self):
        before = self.snapshot()
        data_before = {p.name: p.read_bytes() for p in self.data.glob('*.json')}
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual({p.name: p.read_bytes() for p in self.data.glob('*.json')}, data_before)

    def test_report_written_outside_corpus(self):
        target = self.reports / 'acceptance.json'
        proc = self.run_cli('--report', target)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(target.is_file())
        self.assertEqual(json.loads(target.read_text())['summary']['module_count'], 4)

    def test_existing_report_never_overwritten(self):
        target = self.reports / 'acceptance.json'
        target.write_bytes(b'KEEP EXISTING REPORT')
        proc = self.run_cli('--report', target)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(target.read_bytes(), b'KEEP EXISTING REPORT')

    def test_report_inside_corpus_rejected(self):
        target = self.incoming / 'report.json'
        proc = self.run_cli('--report', target)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(target.exists())

    def test_invalid_canon_promotion_rejected(self):
        graph = self.cross
        graph['links'][0]['identity_confirmed'] = True
        (self.data / 'cross.json').write_text(json.dumps(graph), encoding='utf-8')
        proc = self.run_cli()
        self.assertEqual(proc.returncode, 2)
        self.assertIn('story_intelligence:', proc.stderr)


if __name__ == '__main__':
    unittest.main()
