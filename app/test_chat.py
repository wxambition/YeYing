import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
import agent,gamechat as c
from test_agent import scene

class ChatTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        r=self.r=Path(tmp.name)
        for m,fields in [(agent,dict(R=r,MODE=r/'mode')),(c,dict(R=r,MODE=r/'mode',STATE=r/'state',KEY=r/'key'))]:
            ctx=patch.multiple(m,**fields)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.lines=scene()
        self.lines[0]+=' chat=sid'
        c.enable(True)
        self.bot=c.Chat()
        self.bot.tick(self.lines,1)
    def answer(self,action):
        self.bot.queue.put((self.bot.identity,self.bot.seq,'你好',(action,'好的')))
    def test_chat(self):
        self.answer('talk')
        self.bot.tick(self.lines,2)
        self.assertEqual(c.mode(),'pause')
        self.assertTrue((self.r/'chat_out').read_text(encoding='utf8').endswith(' 好的'))
    def test_follow(self):
        self.answer('come')
        self.bot.tick(self.lines,2)
        self.assertEqual(c.mode(),'come')
        self.assertEqual(agent.Brain().decide(scene(3.6),'come',1)[0],'following')
    def test_stop(self):
        self.answer('follow')
        (self.r/'in-1.chat').write_text('sid '+c.key()+' 夜影，急停！',encoding='utf8')
        self.bot.tick(self.lines,2)
        self.bot.tick(self.lines,3)
        self.assertFalse(c.key())
        self.assertEqual(c.mode(),'stop')
        self.assertFalse((self.r/'chat_out').exists())
    def test_rejoin(self):
        self.answer('follow')
        self.bot.tick(None,2)
        self.assertFalse((self.r/'chat_out').exists())
    def test_reject(self):
        with patch.object(c,'invoke',return_value=json.dumps(dict(action='wood',reply='ok'))):
            self.assertEqual(c.decide('不要砍树',self.lines,[])[0],'talk')
            self.assertEqual(c.decide('夜影，砍一棵树',self.lines,[])[0],'wood')
        with patch.object(c,'invoke',return_value=json.dumps(dict(action='talk',reply='/op x'))):
            with self.assertRaises(ValueError):c.decide('你好',self.lines,[])
    def test_harvest_return(self):
        self.bot.queue.put((self.bot.identity,self.bot.seq,'砍一棵树然后回来',('wood','好',['come','pause'])))
        self.bot.tick(self.lines,2)
        self.assertEqual(c.mode(),'wood')
        self.bot.finish('collected 3',3)
        self.assertEqual(c.mode(),'come')
        self.bot.finish('arrived',4)
        self.assertEqual(c.mode(),'pause')
        self.assertIn('3',self.bot.report)
        self.assertIsNone(self.bot.mission)

    def test_abort_harvest(self):
        self.bot.queue.put((self.bot.identity,self.bot.seq,'砍一棵树然后回来',('wood','好',['come'])))
        self.bot.tick(self.lines,2)
        self.bot.finish('pickup missed',3)
        self.assertEqual(c.mode(),'pause')
        self.assertIn('没确认',self.bot.report)

    def test_plan_limits(self):
        for args in [('wood',['come'],False),('follow',['come'],True),('wood',['wood'],True),('talk',['attack'],True)]:
            with self.assertRaises(ValueError):c.validate_plan(*args)
        self.assertTrue(c.allow_wood(c.normalize('夜影，砍一棵树，然后回来等我。')))
        self.assertFalse(c.allow_wood(c.normalize('不要砍一棵树，然后回来等我。')))
