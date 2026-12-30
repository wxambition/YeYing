from settings import BOT,LEADER
from pathlib import Path
import os,time,math,random,heapq,sys,msvcrt
from contextlib import contextmanager

BASE=Path(__file__).resolve().parent
R=BASE.parent/'runtime'
R.mkdir(exist_ok=True)
MODE=R/'mode'
def save(path,value):
    tmp=path.with_suffix('.'+str(os.getpid())+'.tmp')
    tmp.write_text(value,encoding='utf8')
    for i in range(10):
        try:
            os.replace(tmp,path)
            return
        except PermissionError:time.sleep(.01)
    os.replace(tmp,path)

@contextmanager
def lock(name,wait=True):
    with (R/name).open('a+b') as f:
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK,1)
        try:yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def mode():
    return MODE.read_text().strip() if MODE.exists() else 'stop'

def send(cmd):
    save(R/'command',str(time.time_ns()//1000000)+' '+cmd)

def control(m):
    assert m in ('stop','follow','companion','manual','pause','wood','gpt')
    with lock('control.lock'):
        if m=='stop':save(R/'chat_key','')
        elif (R/'chat_key').exists() and (R/'chat_key').read_text().strip():
            import uuid
            save(R/'chat_key',uuid.uuid4().hex)
        if m=='wood':save(R/'wood_result','')
        save(MODE,m)
        send('stop')

def read():
    s=R/'status'
    if not s.exists() or time.time()-s.stat().st_mtime>1.3:return None
    return s.read_text(encoding='utf8').splitlines()

def route(grid,start,target):
    # 9x9 walkable cells, cardinal steps only
    x,z=start
    cells={(x+i%9-4,z+i//9-4) for i,c in enumerate(grid) if c=='.'}
    if len(grid)!=81 or start not in cells:return None
    queue=[(0,start,None)]
    seen=set()
    candidates=[]
    while queue:
        cost,cell,first=heapq.heappop(queue)
        if cell in seen:continue
        seen.add(cell)
        d=math.dist((cell[0]+.5,cell[1]+.5),target)
        candidates.append((d+.08*cost,cost,cell,first))
        for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)]:
            nxt=(cell[0]+dx,cell[1]+dz)
            if nxt in cells and nxt not in seen:
                heapq.heappush(queue,(cost+1,nxt,first or nxt))
    first=min(candidates)[3]
    return (first[0]+.5,first[1]+.5) if first else None

def direct(grid,x,z,u,w):
    # Test the player's footprint along a straight segment before taking a grid detour.
    if len(grid)!=81:return False
    length=math.hypot(u-x,w-z)
    n=max(1,math.ceil(min(3.2,length)/.18))
    for i in range(n+1):
        t=i/n*min(1,3.2/max(length,.01))
        for dx in (-.31,.31):
            for dz in (-.31,.31):
                a=math.floor(x+(u-x)*t+dx)-math.floor(x)+4
                b=math.floor(z+(w-z)*t+dz)-math.floor(z)+4
                if not (0<=a<9 and 0<=b<9 and grid[b*9+a]=='.'):return False
    return True

class Brain:
    def __init__(self):
        self.goal=None
        self.chasing=False
        self.last_mode=''
        self.idle=0
        self.last_progress=None
        self.still=0
        self.gaze=None
        self.rest=0
        self.scan_at=0
        self.turn_until=0
        self.started=None
        self.tree=None
        self.total=0
    def harvest(self,lines,info,grid,x,y,z,now):
        if self.started is None:self.started=now
        trees=next((l[6:] for l in lines if l.startswith('trees ')),None)
        aim=next((l.split() for l in lines if l.startswith('aim ')),None)
        if trees is None or not aim:
            return ('need scan' if now-self.started<2 else 'missing scan'),None
        inventory=int(info['wood'])
        choices=[]
        known={}
        for row in filter(None,trees.split(';')):
            a,b,c,s,mask,ok=row.split(',')
            key=int(a),int(b),int(c),s
            known[key]=int(mask)
            if ok=='1':choices.append((math.hypot(x-int(a)-.5,z-int(c)-.5),key))
        if self.tree is None:
            if not choices:return 'no tree',None
            _,self.tree=min(choices)
            self.initial=inventory
            self.mask=known[self.tree]
            self.progress=now
        a,b,c,s=self.tree
        if abs(b-y)>.15 or max(abs(a-math.floor(x)),abs(c-math.floor(z)))>4:return 'tree lost',None
        mask=known.get(self.tree,0)
        if mask & ~self.mask:return 'tree changed',None
        if mask!=self.mask:
            self.progress=now
            self.mask=mask
        d=math.hypot(a+.5-x,c+.5-z)
        if now-self.started>70 or now-self.progress>12:return 'wood timeout',None
        if not mask:
            if inventory>self.initial and (inventory-self.initial>=self.total or now-self.progress>4):
                return 'collected '+str(inventory-self.initial),None
            if now-self.progress>7:return 'pickup missed',None
            if d<.68:return 'pickup','stop'
        elif self.total==0:self.total=mask.bit_count()
        if d>(1.82 if mask else .68):
            dest=(a+.5,c+.5)
            sx=x+(dest[0]-x)*max(0,1-1.12/d) if mask else dest[0]
            sz=z+(dest[1]-z)*max(0,1-1.12/d) if mask else dest[1]
            if not direct(grid,x,z,sx,sz):
                dest=route(grid,(math.floor(x),math.floor(z)),dest)
                if not dest:return 'no path',None
            yaw=math.degrees(math.atan2(x-dest[0],dest[1]-z))
            return ('approach' if mask else 'pickup'),'steer %.2f 4 1'%yaw
        level=next(k for k in (1,0,2,3,4) if mask&(1<<k))
        yaw=math.degrees(math.atan2(x-a-.5,c+.5-z))
        pitch=math.degrees(math.atan2(float(aim[2])-b-level-.5,d))
        hit=aim[1]==f'{a},{b+level},{c}'
        return ('cutting' if hit else 'aiming'),f'chop {yaw:.2f} {pitch:.2f} 0 {a} {b+level} {c} {s}'
    def decide(self,lines,m,now):
        if not lines or not lines[0].startswith(BOT+' '):return 'waiting',None
        a=lines[0].split()
        info=dict(v.split('=',1) for v in a if '=' in v)
        if info.get('focused')!='false':return 'manual focus',None
        if float(info['hp'])<16:return 'low health',None
        x,y,z=map(float,a[1:4])
        other=next((l.split() for l in lines[1:] if l.startswith(LEADER+' ')),None)
        if not other:return 'waiting for leader',None
        u,v,w=map(float,other[1:4])
        dist=math.hypot(u-x,w-z)
        if abs(v-y)>1.4 or dist>24:return 'out of range',None
        grid=info.get('grid','')
        if info.get('motion')!='3' or len(grid)!=81:return 'needs terrain mod',None
        if info.get('server')!='127.0.0.1:25576' or info.get('ground')!='true' or int(info['food'])<7 or grid[40]!='.':
            return 'unsafe',None
        if m!=self.last_mode:
            self.__init__()
            self.last_mode=m
            self.idle=now+4
        if m=='hunt':
            from hunt import hunt
            return hunt(self,lines,grid,x,y,z,now,direct,route)
        if m=='wood':return self.harvest(lines,info,grid,x,y,z,now)
        if dist>4.3 or (m=='come' and dist>3):self.chasing=True
        if dist<2.95:self.chasing=False
        if self.chasing:
            self.goal=None
            self.idle=now+6
            target=(u,w)
            action='following'
        else:
            if self.goal and (now>self.until or math.dist(self.goal,(x,z))<.8):
                self.goal=None
                self.rest=now+1.3
            if not self.goal and now>=self.idle:
                self.idle=now+random.uniform(10,18)
                if m=='companion' and 1.15<dist<3.8:
                    theta=math.atan2(z-w,x-u)
                    side=random.choice([-1,1])
                    for offset in (side,-side):
                        t=theta+offset*1.12
                        candidate=(u+3*math.cos(t),w+3*math.sin(t))
                        if direct(grid,x,z,*candidate):
                            self.goal=candidate
                            self.until=now+4
                            break
            if not self.goal:
                self.last_progress=None
                # Pick a fixed world heading, never track the player's face.
                if dist<.5 or now<self.rest:return 'nearby','stop'
                toward=math.degrees(math.atan2(x-u,w-z))
                current=float(info.get('yaw',0))
                def gap(a,b):return abs((a-b+180)%360-180)
                if self.gaze is None or now>=self.scan_at:
                    if gap(current,toward)<40:
                        step=random.choice((-1,1))*random.uniform(55,82)
                        if gap(current+step,toward)<45:step=-step
                    else:
                        step=random.choice((-1,1))*random.uniform(14,36)
                        if gap(current+step,toward)<40:step=-step
                    self.gaze=((current+step+180)%360-180,random.uniform(-6,12))
                    self.scan_at=now+random.uniform(6,12)
                    self.turn_until=now+1.35
                if now<self.turn_until:
                    return 'scanning','steer %.2f %.2f 0'%self.gaze
                return 'nearby','stop'
            target=self.goal
            action='wandering'
        self.gaze=None
        if not direct(grid,x,z,*target):
            target=route(grid,(math.floor(x),math.floor(z)),target)
            if not target:return 'no path',None
        yaw=math.degrees(math.atan2(x-target[0],target[1]-z))
        if self.last_progress is None or math.dist(self.last_progress,(x,z))>.35:
            self.last_progress=x,z
            self.still=now
        elif now-self.still>3.5:return 'blocked',None
        return action,'steer %.2f 3 1'%yaw

def run():
    from gpt import Planner
    from gamechat import Chat
    chat=Chat()
    planner=Planner()
    last_note=None
    brain=Brain()
    active=False
    previous=''
    while True:
        try:
            now=time.monotonic()
            m=mode()
            lines=read()
            if (R/'shutdown').exists():
                control('stop')
                (R/'shutdown').unlink()
                return
            chat.tick(lines,now)
            m=mode()
            pick,note=planner.tick(lines,now,m=='gpt')
            task=pick if m=='gpt' else m
            if task=='come':
                from gpt import snapshot
                obs=snapshot(lines)
                if obs:
                    bot=lines[0].split()
                    leader=next(l.split() for l in lines if l.startswith(LEADER+' '))
                    distance=math.hypot(*(float(bot[i])-float(leader[i]) for i in (1,3)))
                expired=chat.mission and now>=chat.mission.deadline
                if not obs or distance<=3 or expired:
                    with lock('control.lock'):
                        if mode()=='come':
                            if chat.mission:
                                chat.finish('unsafe' if not obs else 'timeout' if expired else 'arrived',now)
                            else:
                                save(MODE,'pause')
                                send('stop')
                    brain=Brain()
                    continue
            if m=='gpt' and (pick,note)!=last_note:
                save(R/'gpt_note',pick+' '+note)
                last_note=pick,note
            if task in ('follow','companion','wood','come','hunt'):
                state,cmd=brain.decide(lines,task,now)
            elif m=='gpt':state,cmd='rest',None
            else:state,cmd=m,None
            wood_states=('need scan','approach','aiming','cutting','pickup')
            if m=='hunt' and (not chat.mission or state not in ('tracking','dueling','pickup')):
                with lock('control.lock'):
                    if mode()=='hunt':
                        if chat.mission:chat.finish(state,now)
                        else:
                            save(MODE,'pause')
                            send('stop')
                brain=Brain()
                continue
            if m=='wood' and state not in wood_states:
                with lock('control.lock'):
                    if mode()=='wood':
                        save(R/'wood_result',state)
                        if chat.mission:chat.finish(state,now)
                        else:
                            save(MODE,'pause')
                            send('stop')
                        from experience import memory
                        memory(('采集',('成功 ' if state.startswith('collected ') else '未完成 ')+state))
                brain=Brain()
                continue
            if m=='come' and state!='following' and chat.mission:
                with lock('control.lock'):
                    chat.finish(state,now)
                brain=Brain()
                continue
            if state=='blocked':
                control('pause')
                brain=Brain()
            if state not in wood_states+('tracking','dueling','following','wandering','moving','nearby','scanning'):
                if active and m!='manual':
                    with lock('control.lock'):
                        if mode()==m:send('stop')
                active=False
                brain=Brain()
            else:active=True
            if cmd:
                with lock('control.lock'):
                    if mode()==m and (cmd!='stop' or previous!=state):send(cmd)
            if state!=previous or not (R/'agent').exists() or time.time()-(R/'agent').stat().st_mtime>.8:
                save(R/'agent',m+' '+state)
                previous=state
            time.sleep(.1)
        except Exception as e:
            control('stop')
            save(R/'agent','fault '+repr(e))
            time.sleep(1)

if __name__=='__main__':
    op=sys.argv[1] if len(sys.argv)>1 else 'status'
    if op=='run':
        with lock('daemon.lock',False):run()
    elif op=='status':
        print(mode(),(R/'agent').read_text() if (R/'agent').exists() else 'inactive',read())
    else:control(op)
