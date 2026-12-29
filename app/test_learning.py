import tempfile,unittest,json
from unittest.mock import patch
from pathlib import Path
import experience as xp
from gpt import Planner,validate,snapshot
from test_agent import scene

class Learning(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=patch.object(xp,'DB',Path(tmp.name)/'memory.sqlite')
        db.start()
        self.addCleanup(db.stop)

    def test_observe(self):
        w=xp.sense(scene()+['near zombie@3,5;','items 0:3 minecraft:oak_log;'])
        self.assertEqual(len(w['terrain']),9)
        self.assertIn('zombie',w['nearby'])
        fake={'wooden_pickaxe':{},'oak_planks':{'result':{'count':4}}}
        with patch.object(xp,'recipes',return_value=fake):
            r=xp.research('木镐',w['inventory'])
        self.assertIn('wooden_pickaxe',r)
        self.assertEqual(r['oak_planks']['result']['count'],4)

    def test_chain(self):
        p=Planner()
        p.next=300
        p.answers.put((p.generation,('follow','靠近','rest',40,'等搭档'),snapshot(scene())))
        self.assertEqual(p.tick(scene(),0,True)[0],'follow')
        self.assertEqual(p.tick(scene(2),1,True)[0],'rest')
        self.assertIn(('跟随近',1,1),xp.memory()['attempts_and_successes'])
        self.assertIsNone(p.phase)

    def test_abort(self):
        p=Planner()
        p.next=300
        p.answers.put((p.generation,('rest','等','follow',10,'一起走'),snapshot(scene())))
        p.tick(scene(),0,True)
        p.tick(None,1,False)
        self.assertEqual(p.tick(scene(),15,True)[0],'rest')

    def test_adapt(self):
        for i in range(2):xp.memory(('跟随远','未达标'))
        self.assertIn('休息',xp.advice(xp.memory(),13))
        self.assertNotIn('休息',xp.advice(xp.memory(),4))
        plan=('follow','跟上','companion',60,'靠近')
        self.assertEqual(xp.adapt(plan,xp.memory(),13)[2:4],('rest',15))
        self.assertEqual(xp.adapt(plan,xp.memory(),4),plan)

    def test_whitelist(self):
        d=dict(action='follow',note='x',goal='x',then='wood',seconds=900)
        with self.assertRaises(ValueError):validate(json.dumps(d))
        d['then']='rest'
        self.assertEqual(validate(json.dumps(d))[3],120)
