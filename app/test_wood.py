import unittest
from test_agent import scene
from agent import Brain

def view(mask=7,logs=0,ok=1,x=2):
    lines=scene(2)
    lines[0]+=' wood='+str(logs)
    return lines+['trees '+(f'{x},-60,0,oak_log,{mask},{ok};' if mask else ''),'aim 2,-59,0 -58.38 true']
class Timber(unittest.TestCase):
    def test_sequence(self):
        b=Brain()
        for t,(mask,expected) in enumerate([(7,-59),(5,-60),(4,-58)]):
            cmd=b.decide(view(mask,ok=int(t==0),x=1),'wood',t)[1]
            self.assertEqual(int(cmd.split()[5]),expected)
        self.assertEqual(b.decide(view(0,0),'wood',4)[0],'pickup')
        self.assertEqual(b.decide(view(0,3),'wood',6)[0],'collected 3')
    def test_no_building(self):
        self.assertEqual(Brain().decide(view(ok=0),'wood',0),('no tree',None))
    def test_missed(self):
        b=Brain()
        self.assertEqual(b.decide(view(),'wood',0)[0],'approach')
        b.decide(view(0),'wood',4)
        self.assertEqual(b.decide(view(0),'wood',12),('pickup missed',None))
    def test_timeout(self):
        b=Brain()
        b.decide(view(),'wood',0)
        self.assertEqual(b.decide(view(),'wood',13),('wood timeout',None))
    def test_no_mining_in_other_modes(self):
        for mode in ['follow','companion']:
            self.assertNotIn('chop',str(Brain().decide(view(),mode,0)))
