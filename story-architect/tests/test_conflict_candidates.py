import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from conflict_candidates import episode_in_scope, scan


class ConflictCandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        root = Path(self.tmp.name)
        self.incoming = root / 'incoming'
        self.incoming.mkdir()

        (self.incoming / 'S02E04.md').write_text(
            'Banshee 已完成並出廠。\n'
            'Banshee 尚未出廠。\n'
            'Banshee 正式部署。\n',
            encoding='utf-8'
        )
        (self.incoming / 'S02E05.md').write_text(
            'PROJECT BANSHEE\n'
            '原型研發工作仍在進行。\n'
            '系統已正式部署。\n',
            encoding='utf-8'
        )
        (self.incoming / 'S02E06.md').write_text(
            'Banshee 正式部署。\n',
            encoding='utf-8'
        )

        self.registry = root / 'rules.json'
        self.data = {
            'schema_version': '0.9',
            'policy': {'automatic_canon_mutation': False},
            'rules': [{
                'rule_id': 'r1',
                'subject': 'Banshee',
                'predicate': 'prototype_status',
                'value': 'NOT_COMPLETED',
                'scope': {'through_episode': 'S02E05'},
                'status': 'REVIEW_REQUIRED',
                'sources': [],
            }]
        }
        self.save()

    def save(self):
        self.registry.write_text(
            json.dumps(self.data), encoding='utf-8'
        )

    def test_unverified_excluded_by_default(self):
        result = scan(self.registry, self.incoming)
        self.assertEqual(result['candidate_count'], 0)

    def test_opt_in_provisional_candidates(self):
        result = scan(
            self.registry, self.incoming,
            include_unverified=True
        )
        self.assertGreaterEqual(result['candidate_count'], 4)
        self.assertTrue(all(
            not x['canon_conflict_verified']
            for x in result['candidates']
        ))
        self.assertTrue(all(
            x['candidate_status'] == 'REVIEW_REQUIRED'
            for x in result['candidates']
        ))
        self.assertTrue(all(
            x['episode_key'] in ('S02E04', 'S02E05')
            for x in result['candidates']
        ))

    def test_nearby_context_is_detected(self):
        result = scan(
            self.registry, self.incoming,
            include_unverified=True,
            context_lines=2
        )
        nearby = [
            x for x in result['candidates']
            if x['episode_key'] == 'S02E05'
            and x['match_relation'] == 'NEARBY_CONTEXT'
        ]
        self.assertTrue(nearby)
        self.assertTrue(all(
            'context_window' in x for x in nearby
        ))

    def test_negation_is_not_interpreted(self):
        result = scan(
            self.registry, self.incoming,
            include_unverified=True
        )
        self.assertTrue(any(
            '尚未出廠' in x['source_text']
            for x in result['candidates']
        ))

    def test_episode_scope_not_story_date(self):
        self.assertTrue(episode_in_scope(
            'S02E04', {'through_episode': 'S02E05'}
        ))
        self.assertTrue(episode_in_scope(
            'S02E05', {'through_episode': 'S02E05'}
        ))
        self.assertFalse(episode_in_scope(
            'S02E06', {'through_episode': 'S02E05'}
        ))
        self.assertFalse(episode_in_scope(
            '2025-04-01', {'through_episode': 'S02E05'}
        ))

    def test_context_limit(self):
        with self.assertRaises(ValueError):
            scan(
                self.registry, self.incoming,
                include_unverified=True, context_lines=21
            )

    def test_verified_rule_requires_source(self):
        self.data['rules'][0]['status'] = 'VERIFIED'
        self.save()
        with self.assertRaises(ValueError):
            scan(self.registry, self.incoming)

    def test_read_only(self):
        files = [self.registry, *self.incoming.glob('*.md')]
        before = {str(p): p.read_bytes() for p in files}

        scan(
            self.registry, self.incoming,
            include_unverified=True
        )

        after = {str(p): p.read_bytes() for p in files}
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
