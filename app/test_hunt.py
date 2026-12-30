import unittest
from unittest.mock import patch
from agent import Brain
from test_agent import scene
from gamechat import decide,normalize
from skills import Mission,validate_plan
from hunt import requested

def view(cows,items=''):
    return scene(2)+['cows '+cows,'items '+items]

class HuntTests(unittest.TestCase):
    def test_chase_strike_pickup(self):
        b=Brain()
        def act(n,cows,items=''):return b.decide(view(cows,items),'hunt',n)
        self.assertEqual(act(1,'a,5,-60,0,10;b,8,-60,0,10;')[0],'tracking')
        self.assertTrue(act(2,'b,1,-60,0,10;a,2,-60,0,10;')[1].endswith(' 0 a'))
        self.assertEqual(act(3,'a,1,-60,0.5,0;')[0],'pickup')
        self.assertEqual(act(4,'','0:2 minecraft:beef;')[0],'hunted')
    def test_lost(self):
        b=Brain()
        b.decide(view('a,2,-60,0,10;'),'hunt',1)
        self.assertEqual(b.decide(view('b,2,-60,0,10;'),'hunt',2)[0],'cow lost')
    def test_scope(self):
        for msg in ['别杀牛','杀牛吗','去杀两头牛','杀玩家','牛']:
            self.assertFalse(requested(msg))
        self.assertTrue(requested(normalize('夜影，帮我去杀一头牛，然后回来。')))
        with self.assertRaises(ValueError):validate_plan('hunt',[],False)
        with patch('gamechat.invoke',return_value='{"action":"hunt","reply":"ok","next":[]}'):
            self.assertEqual(decide('不要杀牛',scene(),[])[0],'talk')
            self.assertEqual(decide('去杀头牛',scene(),[])[0],'hunt')
    def test_no_target(self):
        self.assertEqual(Brain().decide(view(''),'hunt',1)[0],'no cow')
    def test_return(self):
        m=Mission(['hunt','come','pause'],60)
        self.assertEqual(m.finish('hunted',1)[0],'come')
        self.assertIn('掉落物',m.finish('arrived',3)[1])
        self.assertEqual(Mission(['hunt','come'],60).finish('cow lost',1)[0],'pause')
