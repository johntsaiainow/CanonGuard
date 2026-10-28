import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_evidence import make_evidence, candidate, new_registry, validate_registry
from character_participation import new_graph as participation_graph, make_link as participation_link, validate_graph as participation_validate
from temporal_relationship import new_graph as temporal_graph, make_link as temporal_link, validate_graph as temporal_validate
from cross_episode_link import new_graph as cross_graph, make_link as cross_link, validate_graph as cross_validate
from story_intelligence import build_report

class SchemaCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/'S1.md').write_bytes(b'First event\n')
        (self.root/'S2.md').write_bytes(b'Second event\n')
        a=make_evidence(self.root,'S1.md',1)
        b=make_evidence(self.root,'S2.md',1)
        self.events=new_registry([
            candidate(self.root,event_id='e1',summary='First',evidence=a,evidence_kind='mention',episode_key='S01E01'),
            candidate(self.root,event_id='e2',summary='Second',evidence=b,evidence_kind='mention',episode_key='S02E00')])
        self.characters=[{'character_id':'c1'}]
        self.part=participation_graph([participation_link(link_id='p1',event_id='e1',character_id='c1',relation='mentioned',evidence=a)])
        self.temp=temporal_graph([temporal_link(link_id='t1',left_event_id='e1',right_event_id='e2',relation='UNKNOWN',evidence=a)])
        self.cross=cross_graph([cross_link(link_id='x1',left_event_id='e1',right_event_id='e2',relation='RELATED_EVENT',left_evidence=a,right_evidence=b)])

    def test_alpha_defaults_unchanged(self):
        self.assertEqual(self.events['schema_version'], '1.1.0')
        self.assertEqual(
            __import__('event_evidence').new_registry(schema_version='1.1.0-alpha1')['schema_version'],
            '1.1.0-alpha1'
        )
        self.assertEqual(self.part['schema_version'],'1.1.0')
        self.assertEqual(self.temp['schema_version'],'1.1.0')
        self.assertEqual(self.cross['schema_version'],'1.1.0')

    def test_stable_registry_accepts_alpha_events_without_rewriting(self):
        stable=copy.deepcopy(self.events)
        stable['schema_version']='1.1.0'
        original=copy.deepcopy(stable)
        self.assertTrue(validate_registry(self.root,stable)['all_verified'])
        self.assertEqual(stable,original)

    def test_stable_graphs_accept_alpha_registry(self):
        for graph,validate,args in [
            (self.part,participation_validate,(self.root,self.events,self.characters)),
            (self.temp,temporal_validate,(self.root,self.events)),
            (self.cross,cross_validate,(self.root,self.events))]:
            with self.subTest(graph=graph['schema_version']):
                stable=copy.deepcopy(graph)
                stable['schema_version']='1.1.0'
                original=copy.deepcopy(stable)
                self.assertTrue(validate(self.root,stable,self.events,*args[2:])['all_verified'])
                self.assertEqual(stable,original)

    def test_four_engines_stable_inputs(self):
        registry=copy.deepcopy(self.events)
        registry['schema_version']='1.1.0'
        graphs=[copy.deepcopy(x) for x in (self.part,self.temp,self.cross)]
        for graph in graphs:
            graph['schema_version']='1.1.0'
        report=build_report(self.root,registry,characters=self.characters,participation=graphs[0],temporal=graphs[1],cross_episode=graphs[2])
        self.assertEqual(report['summary']['module_count'],4)
        self.assertEqual(report['summary']['status'],'VERIFIED')
        self.assertFalse(report['policy']['verified_evidence_is_canon'])

    def test_unknown_versions_rejected(self):
        for graph,validate,extras in [
            (self.events,validate_registry,()),
            (self.part,participation_validate,(self.events,self.characters)),
            (self.temp,temporal_validate,(self.events,)),
            (self.cross,cross_validate,(self.events,))]:
            with self.subTest(graph=graph['schema_version']):
                unknown=copy.deepcopy(graph)
                unknown['schema_version']='1.1.0-unknown'
                with self.assertRaises(ValueError):
                    validate(self.root,unknown,*extras)

    def test_stable_rejects_canon_promotion(self):
        registry=copy.deepcopy(self.events)
        registry['schema_version']='1.1.0'
        registry['events'][0]['canon_confirmed']=True
        with self.assertRaises(ValueError):
            validate_registry(self.root,registry)
        for graph,validate,extras in [
            (self.part,participation_validate,(self.events,self.characters)),
            (self.temp,temporal_validate,(self.events,)),
            (self.cross,cross_validate,(self.events,))]:
            with self.subTest(graph=graph['schema_version']):
                stable=copy.deepcopy(graph)
                stable['schema_version']='1.1.0'
                stable['links'][0]['canon_confirmed']=True
                with self.assertRaises(ValueError):
                    validate(self.root,stable,*extras)

    def test_stable_cross_rejects_identity_or_merge(self):
        for field in ('identity_confirmed','merge_performed'):
            stable=copy.deepcopy(self.cross)
            stable['schema_version']='1.1.0'
            stable['links'][0][field]=True
            with self.subTest(field=field),self.assertRaises(ValueError):
                cross_validate(self.root,stable,self.events)

if __name__=='__main__':
    unittest.main()
