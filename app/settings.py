from pathlib import Path
import re

RUNTIME=Path(__file__).resolve().parents[1]/'runtime'

def player(file,default):
    path=RUNTIME/file
    name=path.read_text(encoding='utf-8-sig').strip() if path.exists() else default
    if not re.fullmatch('[a-zA-Z0-9_]{1,16}',name):raise ValueError('Invalid player name')
    return name

BOT=player('account','DemoBot')
LEADER=player('leader','DemoPlayer')
if BOT.lower()==LEADER.lower():raise ValueError('Use two different players')
