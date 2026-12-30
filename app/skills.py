"""Finite skill plans. Model text is never an executable instruction."""
import re
from dataclasses import dataclass

SKILLS={
    'hunt':'仅在明确要求时追踪一头普通成年牛并尝试拾取',
    'talk':'只回复，不改变现有任务',
    'come':'靠近玩家至三格内，可完成',
    'wood':'砍一棵小树并确认拾取，可完成，仅限 allow_wood',
    'follow':'持续跟随，只能作为最后一步',
    'companion':'附近活动，只能作为最后一步',
    'pause':'停止移动等候，只能作为最后一步',
}
FAIL={'no cow':'附近没找到合适的成年牛','cow lost':'目标跟丢了，未确认死亡','drop missed':'看到牛倒下了，没确认掉落物入包','missing hunt':'缺少新版客户端扫描','no tree':'附近没有可以采的小树','pickup missed':'没确认捡到原木','tree lost':'找不到原来的树了',
      'tree changed':'树干变了','wood timeout':'采集超时了','blocked':'路被挡住了','no path':'没找到平地路线',
      'timeout':'靠近超时了','unsafe':'当前条件不适合继续','missing scan':'没收到树木扫描结果'}

def allow_wood(text):
    return bool(re.fullmatch(r'(?:请|麻烦你)?(?:帮我|去)?(?:砍|采)一棵树(?:(?:然后|再|之后|接着)?(?:回来|回到我身边|过来)(?:等我|等我一下|跟着我|待命)?)?',text))

def validate_plan(first,tail,allowed,permit=False):
    if not isinstance(tail,list) or len(tail)>2:raise ValueError('plan length')
    steps=[first,*tail]
    if any(s not in SKILLS for s in steps):raise ValueError('unknown skill')
    if any(s not in ('wood','come','hunt') for s in steps[:-1]) or ('talk' in steps and len(steps)>1):
        raise ValueError('unreachable step')
    if len(set(steps))!=len(steps):raise ValueError('duplicate')
    if 'wood' in steps and (not allowed or first!='wood'):raise ValueError('wood permission')
    if 'hunt' in steps and (not permit or first!='hunt'):raise ValueError('hunt permission')
    return steps

@dataclass
class Mission:
    steps:list
    deadline:float
    collected:int=0
    hunted:bool=False

    def finish(self,result,now):
        current=self.steps.pop(0)
        if current=='hunt' and result=='hunted':self.hunted=True
        elif current=='wood' and re.fullmatch(r'collected [1-9][0-9]*',result):
            self.collected=int(result.split()[1])
        elif current!='come' or result!='arrived':
            self.steps.clear()
            return 'pause',FAIL.get(result,'我没法继续了')+'，先停下。'
        nxt=self.steps[0] if self.steps else 'pause'
        self.deadline=now+60
        if nxt=='come':return nxt,''
        msg=f'捡到了 {self.collected} 个原木。' if self.collected else ''
        if self.hunted:msg='牛倒下了，已捡到掉落物。'
        if current=='come':msg+='我到你身边了。'
        return nxt,msg
