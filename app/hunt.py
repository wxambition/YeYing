"""Melee subset adapted from Mindcraft attackNearest/attackEntity, MIT.
https://github.com/mindcraft-bots/mindcraft/blob/a678dd2a9a63a701b5b6de41af6f2fc021310947/src/agent/library/skills.js
See Mindcraft-LICENSE.txt. Fabric checks the crosshair and cooldown each tick.
"""
import math,re

def requested(text):
    return bool(re.fullmatch(r'(?:请)?(?:帮我|给我)?(?:去)?(?:杀|宰|猎杀|打死|击杀|杀掉)(?:一|1)?(?:头|只|个)?(?:成年|普通)?牛(?:(?:然后|再)?回来(?:等我)?)?',text))

def loot(lines):
    items=next((s for s in lines if s.startswith('items ')),'')
    return sum(map(int,re.findall(r':(\d+) minecraft:(?:beef|cooked_beef|leather);',items)))

def hunt(b,lines,grid,x,y,z,now,direct,route):
    if b.started is None:
        b.started=now
        b.victim=None
        b.dead=None
        b.initial=loot(lines)
    if now-b.started>45:return 'timeout',None
    scan=next((s[5:] for s in lines if s.startswith('cows ')),None)
    if scan is None:return ('tracking' if now-b.started<2 else 'missing hunt'),None
    cows={}
    for row in filter(None,scan.split(';')):
        uid,u,v,w,h=row.split(',')
        cows[uid]=tuple(map(float,(u,v,w,h)))
    if b.victim is None:
        choices=[(math.hypot(u-x,w-z),uid) for uid,(u,v,w,h) in cows.items()
                 if h>0 and abs(v-y)<.7 and math.hypot(u-x,w-z)<=10]
        if not choices:return 'no cow',None
        b.victim=min(choices)[1]
    if b.dead is None:
        if b.victim not in cows:return 'cow lost',None
        u,v,w,h=cows[b.victim]
        if abs(v-y)>1.5:return 'cow lost',None
        b.destination=(u,w)
        if h<=0:b.dead=now
    u,w=b.destination
    d=math.hypot(u-x,w-z)
    if b.dead is not None:
        if loot(lines)>b.initial:return 'hunted',None
        if now-b.dead>6:return 'drop missed',None
        if d<.65:return 'pickup','stop'
    elif d<=2.55:
        yaw=math.degrees(math.atan2(x-u,w-z))
        pitch=math.degrees(math.atan2(y+1.62-v-.83,max(.1,d)))
        return 'dueling',f'hunt {yaw:.2f} {pitch:.2f} 0 {b.victim}'
    if not direct(grid,x,z,u,w):
        dest=route(grid,(math.floor(x),math.floor(z)),(u,w))
        if not dest:return 'no path',None
        u,w=dest
    yaw=math.degrees(math.atan2(x-u,w-z))
    return 'tracking',f'steer {yaw:.2f} 4 1'
