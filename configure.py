"""Set player names only. No account tokens or passwords."""
from pathlib import Path
import argparse,re,sys
parser=argparse.ArgumentParser()
parser.add_argument('--bot',required=True)
parser.add_argument('--leader',required=True)
args=parser.parse_args()
if not all(re.fullmatch('[a-zA-Z0-9_]{1,16}',s) for s in (args.bot,args.leader)) or args.bot.lower()==args.leader.lower():
    parser.error('Provide two distinct Java player names.')
root=Path(__file__).resolve().parent
runtime=root/'runtime'
runtime.mkdir(exist_ok=True)
for filename,value in [('account',args.bot),('leader',args.leader)]:
    (runtime/filename).write_text(value,encoding='ascii')
print('Mineflayer ready. Only for legacy PCL mode use: "-Dyeying.home='+str(root)+'"')
