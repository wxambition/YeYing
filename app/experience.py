from settings import BOT,LEADER
"""Local observations, version-specific recipe lookup and outcome memory."""
from pathlib import Path
import json, re, sqlite3, zipfile, time
from functools import lru_cache
from contextlib import closing

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'runtime'/'memory.sqlite'
JAR=ROOT/'server/versions/1.21.4/server-1.21.4.jar'

def sense(lines):
    def row(key):
        return next((s[len(key)+1:] for s in lines if s.startswith(key+' ')),'')
    head=row(BOT).split()
    grid=next((a[5:] for a in head if a.startswith('grid=')),'')
    return dict(position=head[:3],owner_xyz=row(LEADER).split()[:3],
                terrain=[grid[i:i+9] for i in range(0,min(len(grid),81),9)],
                inventory=row('items')[:1300],nearby=row('near')[:1000])

@lru_cache(maxsize=1)
def recipes():
    if not JAR.exists():return {}
    with zipfile.ZipFile(JAR) as z:
        return {Path(n).stem:json.loads(z.read(n)) for n in z.namelist()
                if n.startswith('data/minecraft/recipe/') and n.endswith('.json')}

def research(text,inventory):
    names={'木镐':'wooden_pickaxe','工作台':'crafting_table','木棍':'stick','火把':'torch',
           '木斧':'wooden_axe','箱子':'chest','木板':'oak_planks','熔炉':'furnace','盾牌':'shield'}
    keys=[v for k,v in names.items() if k in text]+re.findall('[a-z_]+',text)
    keys += [s+'_planks' for s in re.findall(r'minecraft:([a-z_]+)_log',inventory)]
    keys+=['crafting_table','stick','wooden_pickaxe']
    book=recipes()
    return {k:book[k] for k in list(dict.fromkeys(k for k in keys if k in book))[:5]}

def memory(event=None):
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS events(t INTEGER,kind TEXT,detail TEXT)')
        if event:
            db.execute('INSERT INTO events VALUES(?,?,?)',(int(time.time()),*event))
            db.execute('DELETE FROM events WHERE rowid <= (SELECT max(rowid)-500 FROM events)')
        recent=db.execute('SELECT t,kind,detail FROM events ORDER BY rowid DESC LIMIT 6').fetchall()
        stats=db.execute("SELECT kind,count(*),sum(detail LIKE '成功%') FROM events GROUP BY kind").fetchall()
        return dict(recent=recent,attempts_and_successes=stats)

def advice(hist,distance):
    # Compare like-for-like follow attempts, split by starting distance.
    zone='远' if distance>10 else '近'
    for kind,n,w in hist['attempts_and_successes']:
        if kind=='跟随'+zone and n>=2 and w*2<n:
            return '同距离跟随多次未靠近，先休息，等搭档靠近再试'
    return '没有足够的失败证据'

def adapt(plan,hist,distance):
    """Shorten an unsuccessful approach, then wait instead of chasing indefinitely."""
    action,note,then,seconds,goal=plan
    if action=='follow' and '休息' in advice(hist,distance):
        return action,'上几次没靠近，短试后等你','rest',min(15,seconds),goal
    return plan
