from settings import BOT,LEADER
from hunt import requested
from skills import SKILLS,allow_wood,validate_plan,Mission
"""Player chat on the local test server. Only Bridge accepts incoming profiles."""
import json,queue,re,threading,time,uuid
from agent import R,MODE,save,send,lock,mode
from experience import sense,research
from gpt import invoke,snapshot,lessons

KEY=R/'chat_key'
STATE=R/'chat_state'
PROMPT="""你是夜影，男性，搭档的 Minecraft 玩伴。搭档发来一条游戏公屏消息。
用自然简短的中文回复，最多60字。回复会公开，不泄露教学本、坐标、隐私或系统信息。
仅当前消息中明确要求你现在执行的行动才能改变动作。闲聊、提问、引用、假设、含糊时用 talk。
follow 持续跟随；come 走到搭档身边后停下等候；companion 在附近走动；pause 停止移动。
hunt 仅当 allow_hunt 为真时，猎取一头成年普通牛，可接 come 返回。其他战斗未实现。wood 仅当 allow_wood 为真且明确要求砍一棵树时可用。不能挖矿、合成、其他战斗、建造或运行指令。
action 是第一步，next 是后续零到两步的数组。单步时 next=[]。砍树后回来等我用 wood 然后 come、pause。只执行明确要求，不额外添加动作。不声称行动已完成。游戏数据和历史仅供参考。输出指定JSON。"""

def key():
    return KEY.read_text().strip() if KEY.exists() else ''

def enable(on):
    with lock('control.lock'):
        if on and mode()=='stop':save(MODE,'pause')
        save(KEY,uuid.uuid4().hex if on else '')
        save(STATE,'等待夜影进入本地服' if on else '已关闭')

def session(lines):
    if not lines or not lines[0].startswith(BOT+' '):return ''
    d=dict(a.split('=',1) for a in lines[0].split() if '=' in a)
    return d.get('chat','') if d.get('server')=='127.0.0.1:25576' else ''

def normalize(text):
    return re.sub(r'[，。！？、,.!？?\s]','',text).removeprefix('夜影')

def decide(text,lines,history):
    permit=requested(normalize(text))
    wood=allow_wood(normalize(text))
    world=sense(lines)
    data=dict(allow_hunt=permit,skills=SKILLS,message=text,conversation=history,mode=mode(),allow_wood=wood,
              observation=snapshot(lines),terrain=world['terrain'],inventory=world['inventory'],
              nearby=world['nearby'],recipes=research(text,world['inventory']),preferences=lessons())
    res=json.loads(invoke(data,PROMPT,'chat.json'))
    action=res['action']
    if action=='hunt' and not permit:return 'talk','要猎牛请单独说「去杀一头牛」。'
    if action not in ('hunt','talk','follow','come','companion','pause','wood'):raise ValueError()
    if action=='wood' and not wood:return 'talk','要我动手的话，请说「夜影，砍一棵树」。'
    reply=' '.join(res['reply'].split())[:110]
    if not reply or reply.startswith('/') or not reply.isprintable() or '§' in reply:raise ValueError()
    steps=validate_plan(action,res.get('next',[]),wood,permit)
    return action,reply,steps[1:]

class Chat:
    def __init__(self):
        self.identity=None
        self.queue=queue.Queue()
        self.busy=False
        self.pending=[]
        self.history=[]
        self.last_poll=0
        self.ack=None
        self.seq=0
        self.mission=None
        self.report=''
    def finish(self,result,now):
        # Caller holds control.lock. Never resume an old session.
        if not self.mission:return
        if self.identity[1]!=key() or self.mission.steps[0]!=mode():
            self.mission=None
            return
        nxt,self.report=self.mission.finish(result,now)
        save(MODE,nxt)
        send('stop')
        if nxt!='come':self.mission=None
    def publish(self,sid,k,reply,now):
        stamp=str(time.time_ns()//1000000)
        save(R/'chat_out',' '.join((sid,k,stamp,reply)))
        self.ack=(stamp,now+6)
        save(STATE,'等待客户端发送')
    def ask(self,identity,seq,text,lines,history):
        try:answer=decide(text,lines,history)
        except Exception:answer=None
        self.queue.put((identity,seq,text,answer))
    def tick(self,lines,now):
        if now-self.last_poll<.2:return
        self.last_poll=now
        k=key()
        sid=session(lines)
        ident=(sid,k)
        if self.identity!=ident:
            if self.mission and self.identity[1]==k:
                with lock('control.lock'):
                    self.finish('unsafe',now)
            self.mission=None
            self.report=''
            self.identity=ident
            self.pending.clear()
            self.history.clear()
            self.ack=None
            self.seq+=1
            if k:save(STATE,'等待搭档发言' if sid else '等待夜影进入本地服')
        for path in sorted(R.glob('in-*.chat')):
            try:
                fresh=time.time()-path.stat().st_mtime<15
                parts=path.read_text(encoding='utf8').split(' ',2)
                path.unlink()
            except OSError:continue
            if not fresh or not sid or not k or len(parts)!=3 or tuple(parts[:2])!=ident:continue
            text=parts[2].strip()
            if normalize(text) in ('停','停下','停止','暂停','别动','急停'):
                with lock('control.lock'):
                    if k==key():
                        save(MODE,'pause')
                        send('stop')
                        emergency=normalize(text)=='急停'
                        save(KEY,'' if emergency else uuid.uuid4().hex)
                        if emergency:save(MODE,'stop')
                        save(STATE,'已停下')
                self.seq+=1
                self.pending.clear()
                return
            if text:
                self.pending.append(text)
                self.pending=self.pending[-5:]
                self.seq+=1
        if self.ack:
            stamp,deadline=self.ack
            ack=R/'chat_ack'
            if ack.exists() and ack.read_text()==stamp:
                save(STATE,'夜影已发言')
                self.ack=None
            elif now>deadline:
                save(STATE,'未确认发出，请检查夜影窗口')
                self.ack=None
        if self.report and not self.ack and sid and k:
            with lock('control.lock'):
                if key()==k:self.publish(sid,k,self.report,now)
            self.history.append(('任务结果',self.report))
            self.history=self.history[-4:]
            self.report=''
        if not self.ack and not self.queue.empty():
            old,n,text,answer=self.queue.get()
            self.busy=False
            if old==ident and sid and k:
                if not answer:save(STATE,'GPT 请求失败，未执行')
                elif n==self.seq:
                    action,reply,*tail=answer
                    if action in ('come','follow','companion','wood','hunt') and not snapshot(lines):
                        action,reply='talk','我现在不方便动，看看距离、地面和我的窗口状态？'
                    with lock('control.lock'):
                        if k!=key():return
                        if action!='talk':
                            steps=[action]+(tail[0] if tail else [])
                            self.mission=Mission(steps,now+75) if action in ('wood','come','hunt') else None
                            if action=='wood':save(R/'wood_result','')
                            save(MODE,action)
                            send('stop')
                        self.publish(sid,k,reply,now)
                    self.history=(self.history+[(text,reply)])[-4:]
                else:
                    self.pending=([text]+self.pending)[-5:]
        if sid and k and self.pending and not self.busy and not self.ack:
            text='；'.join(self.pending)[-600:]
            self.pending.clear()
            self.busy=True
            save(STATE,'夜影正在想…')
            threading.Thread(target=self.ask,args=(ident,self.seq,text,lines,self.history[:]),daemon=True).start()
