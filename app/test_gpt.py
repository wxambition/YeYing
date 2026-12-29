import unittest
from gpt import Planner,validate,snapshot
from test_agent import scene
class Decisions(unittest.TestCase):
    def test_policy(self):
        for name in ['wood','attack','run']:
            with self.assertRaises(ValueError):validate('{"action":"'+name+'","note":"x"}')
    def test_inputs(self):
        self.assertIsNone(snapshot(None))
        self.assertIsNone(snapshot(scene()[:1]))
        self.assertEqual(set(snapshot(scene())),{'distance','logs','hp','food','walkable_of_81'})
    def test_stale(self):
        p=Planner()
        p.busy=True
        p.next=300
        previous=p.generation
        p.tick(None,2,False)
        p.answers.put((previous,('follow','x')))
        self.assertEqual(p.tick(scene(),3,True)[0],'rest')
        self.assertFalse(p.busy)
        self.assertEqual(p.next,300)

    def test_teaching(self):
        import gpt,tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.object(gpt,'BOOK',gpt.Path(tmp)/'book'), patch.object(gpt,'choose',return_value=('follow','跟上')) as model:
            gpt.teach('远了再跟')
            p=Planner()
            p.next=300
            p.ask(p.generation,dict(observation=snapshot(scene())))
            self.assertEqual(model.call_args.args[0]['lessons'],'远了再跟')
            p.tick(scene(),1,True)
            self.assertEqual(p.last['action'],'follow')
            p.tick(None,2,False)
            self.assertIsNone(p.last)
            gpt.teach('')
            self.assertEqual(gpt.lessons(),'')
