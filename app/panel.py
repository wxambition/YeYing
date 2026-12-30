from settings import BOT,LEADER
import tkinter as tk
import subprocess,sys,time,math
from agent import R,BASE,mode,control,read,lock
bg='#141522'
root=tk.Tk()
root.title('夜影  /  搭档控制台')
root.minsize(450,690)
root.configure(bg=bg)
root.resizable(False,False)
def label(text,size,color='#eeeaff'):
    w=tk.Label(root,text=text,bg=bg,fg=color,font=('Microsoft YaHei UI',size),anchor='w')
    w.pack(fill='x',padx=24,pady=3)
    return w
tk.Frame(root,height=14,bg=bg).pack()
label('YE YING    /    01     •     本机控制',10,'#b3a1ff')
title=label('夜影',21)
info=label('',11)
detail=label('',10,'#b4b8ce')
action=label('',10,'#b4b8ce')
modes=dict(hunt='猎牛',come='靠近后等候',gpt="GPT",wood='采一棵树',companion='陪伴',follow='跟随',pause='暂停',manual='手动',stop='已急停')
states={'nearby':'在搭档身边','scanning':'看看周围','wandering':'在附近走动','moving':'移动中','following':'跟上搭档','waiting':'等待进入世界','waiting for leader':'等待搭档','no path':'未找到平地路线','manual focus':'夜影窗口在前台','unsafe':'地面、饥饿或服务器检查未通过','low health':'血量较低','out of range':'距离或高差过大','needs terrain mod':'等待地形数据','blocked':'路线受阻',**modes}
states.update({'need scan':'搜索树冠','approach':'走向树干','aiming':'瞄准原木','cutting':'正在采集','pickup':'捡取掉落物','no tree':'附近没有符合条件的小树','wood timeout':'超时，已停手','tree lost':'目标超出视野','tree changed':'树干已改变','missing scan':'请启动 0.4.0 客户端','pickup missed':'未确认拾取','offline':'离线'})
states['rest']='原地休息'
buttons={}
row=tk.Frame(root,bg=bg)
row.pack(fill='x',padx=20,pady=10)
def select(m):
    control(m)
    refresh(False)
for i,m in enumerate(['companion','follow','pause','manual']):
    w=tk.Button(row,text=modes[m],command=lambda k=m:select(k),font=('Microsoft YaHei UI',12),relief='flat',width=17,pady=7)
    w.grid(row=i//2,column=i%2,padx=4,pady=4)
    buttons[m]=w
buttons['gpt']=tk.Button(root,text='GPT 自主模式 · 每 5 分钟最多一次 · 发送位置和观察',command=lambda:select('gpt'),font=('Microsoft YaHei UI',10),relief='flat',pady=6)
buttons['gpt'].pack(fill='x',padx=24,pady=3)
thought=label('',9,'#cabaff')
def notebook():
    from gpt import lessons,teach
    from tkinter import messagebox
    win=tk.Toplevel(root)
    win.title('教夜影 · 搭档的笔记')
    win.grab_set()
    tk.Label(win,text='例如「我离你超过 10 格再跟来，平时你自己逛。」\n保存后下次 GPT 决策会发送这些文字，请勿填写隐私。\n只影响陪伴、跟随和休息。清空后保存即可忘掉。').pack(padx=14,pady=10)
    box=tk.Text(win,width=50,height=12,wrap='char',font=('Microsoft YaHei UI',11))
    box.pack(padx=12)
    box.insert('1.0',lessons())
    def commit():
        try:teach(box.get('1.0','end-1c'))
        except (OSError,ValueError) as exc:
            messagebox.showerror('保存失败',str(exc),parent=win)
            return
        win.destroy()
    tk.Button(win,text='保存教导（最多 800 字）',command=commit).pack(pady=10)
from room import open_room
tools=tk.Frame(root,bg=bg)
tools.pack(fill='x',padx=24)
for caption,fn in [('教夜影',notebook),('文字问答 · 经历',lambda:open_room(root,select))]:
    tk.Button(tools,text=caption,command=fn,relief='flat',bg='#302e46',fg='white',pady=6).pack(side='left',expand=True,fill='x',padx=2)
thought.config(wraplength=396)
import gamechat
chatbutton=tk.Button(root,command=lambda:gamechat.enable(not gamechat.key()),relief='flat',pady=6)
chatbutton.pack(fill='x',padx=24,pady=4)
label('仅本地服 · 搭档公屏发言交给 GPT · 回复全服可见',9,'#b4b8ce')
buttons['wood']=tk.Button(root,text='采一棵树  ·  完成后暂停',command=lambda:select('wood'),font=('Microsoft YaHei UI',11),relief='flat',pady=6)
buttons['wood'].pack(fill='x',padx=24,pady=4)
result=label('',10,'#aff3ce')
tk.Button(root,text='紧急停止     ESC',command=lambda:select('stop'),bg='#a2354d',fg='white',relief='flat',font=('Microsoft YaHei UI',12),pady=8).pack(fill='x',padx=24)
root.bind('<Escape>',lambda e:select('stop'))
label('关闭面板后后台继续运行。退出前可先点急停。',9,'#b4b8ce')
def refresh(loop=True):
    try:
        p=R/'agent'
        live=p.exists() and time.time()-p.stat().st_mtime<3
        m=mode()
        enabled=bool(gamechat.key())
        status=gamechat.STATE.read_text(encoding='utf8') if enabled and gamechat.STATE.exists() else ''
        chatbutton.config(text='关闭 T 聊天  ·  '+status if enabled else '开启 T 聊天  ·  GPT 对话与行动',bg='#aff3ce' if enabled else '#302e46',fg=bg if enabled else 'white')
        data=read()
        note=R/'gpt_note'
        thought.config(text=note.read_text(encoding='utf8').partition(' ')[2] if m=='gpt' and note.exists() else 'GPT 仅选择陪伴、跟随或休息。切换模式即可关闭。')
        path=R/'wood_result'
        last=path.read_text() if path.exists() else ''
        msg=('已拾取 '+last.split()[-1]+' 个原木') if last.startswith('collected ') else states.get(last,last)
        result.config(text='上次采集  ·  '+msg if last else '仅采集附近树冠完整的直干小树')
        state=p.read_text().partition(' ')[2] if live else ''
        title.config(text='夜影   /   '+modes.get(m,'未知'))
        action.config(text=states.get(state,state[:36]) if live else '后台未连接')
        info.config(text='等待夜影进入游戏')
        detail.config(text='本机授权   ·   '+LEADER)
        if data and data[0].startswith(BOT+' '):
            a=data[0].split()
            d=dict(v.split('=',1) for v in a if '=' in v)
            info.config(text='生命 '+d['hp']+'     饥饿 '+d.get('food','—')+'     '+('后台' if d['focused']=='false' else '前台'))
            q=next((l.split() for l in data if l.startswith(LEADER+' ')),None)
            dist='%.1f 格'%math.dist(list(map(float,a[1:4])),list(map(float,q[1:4]))) if q else '未找到'
            detail.config(text='搭档  '+dist+'     地形  '+('9 × 9' if len(d.get('grid',''))==81 else '未接入'))
        for k,b in buttons.items():b.config(bg='#cabaff' if m==k else '#302e46',fg=bg if m==k else 'white')
    except (OSError,ValueError,KeyError):pass
    if loop:root.after(400,refresh)
try:
    with lock('daemon.lock',False):
        control('stop')
        subprocess.Popen([sys.executable,str(BASE/'agent.py'),'run'],cwd=BASE,creationflags=subprocess.CREATE_NO_WINDOW)
except OSError:pass
refresh()
root.mainloop()
