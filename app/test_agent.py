from settings import BOT,LEADER
import unittest
from agent import Brain,route
def scene(d=6,grid='.'*81):
    return [BOT+' 0.5 -60 0.5 motion=3 hp=20 focused=false server=127.0.0.1:25576 food=20 ground=true grid='+grid,LEADER+' %s -60 0.5'%(d+.5)]
class Checks(unittest.TestCase):
    def test_follow(self):
        b=Brain()
        self.assertEqual(b.decide(scene(),'follow',1)[0],'following')
        self.assertEqual(b.decide(scene(2),'follow',2)[0],'scanning')
    def test_relaxed(self):
        for mode in ('companion','follow'):
            b=Brain()
            lines=scene(2)
            lines[0]+=' yaw=-90'
            state,cmd=b.decide(lines,mode,1)
            self.assertEqual(state,'scanning')
            self.assertGreater(abs(float(cmd.split()[1])+90),45)
            lines[1]=LEADER+' 0.5 -60 2.5'
            self.assertEqual(b.decide(lines,mode,1.5)[1],cmd)
            self.assertEqual(b.decide(lines,mode,3),('nearby','stop'))
            self.assertEqual(b.decide(scene(7),mode,3.1)[0],'following')
    def test_obstacle(self):
        g=list('.'*81)
        g[41]='#'
        self.assertIn(route(''.join(g),(0,0),(4,0)),[(.5,-.5),(.5,1.5)])
        g[31]=g[49]=g[39]='#'
        self.assertIsNone(route(''.join(g),(0,0),(4,0)))
    def test_safety(self):
        for old,new in [('hp=20','hp=5'),('false','true'),(LEADER,'Other'),('127.0.0.1','example.org'),('food=20','food=1'),('ground=true','ground=false'),('grid=','bad=')]:
            self.assertIsNone(Brain().decide([l.replace(old,new) for l in scene()],'companion',1)[1])
        for s in [None,['menu'],['offline'],scene(30),scene(6,'#'*81)]:
            self.assertIsNone(Brain().decide(s,'follow',1)[1])
    def test_stuck(self):
        b=Brain()
        for i in range(6):state,_=b.decide(scene(),'follow',i)
        self.assertEqual(state,'blocked')
    def test_roam(self):
        b=Brain()
        b.decide(scene(2),'companion',1)
        self.assertEqual(b.decide(scene(2),'companion',6)[0],'wandering')
    def test_direct(self):
        b=Brain()
        for i in range(15):
            lines=scene()
            lines[1]=LEADER+' 6.5 -60 6.5'
            self.assertEqual(b.decide(lines,'follow',i*.1)[1],'steer -45.00 3 1')
if __name__=='__main__':unittest.main()
