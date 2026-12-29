import tkinter as tk
import threading,queue,time
from agent import read
from gpt import respond,teach,lessons
from experience import memory,research

def open_room(root,select):
    w=tk.Toplevel(root)
    w.title('夜影  /  对话与经历')
    w.configure(bg='#141522')
    w.bind('<Escape>',lambda e:select('stop'))
    out=tk.Text(w,width=52,height=14,bg='#222236',fg='white',wrap='char',font=('Microsoft YaHei UI',11))
    out.pack(padx=15,pady=12)
    def show(s):
        out.config(state='normal')
        out.insert('end',s+'\n\n')
        out.see('end')
        out.config(state='disabled')
    show('这里的文字问答仅在面板显示。\n问夜影会调用一次 GPT，发送文字、本窗口最近四轮问答、教学本、近期经历及游戏观察（含坐标和背包）。')
    conversation=[]
    entry=tk.Entry(w,font=('Microsoft YaHei UI',12))
    entry.pack(fill='x',padx=15)
    entry.focus_set()
    state=tk.StringVar(value='输入文字')
    tk.Label(w,textvariable=state,bg='#141522',fg='#cabaff').pack(pady=6)
    jobs=queue.Queue()
    busy=False
    def run(msg,fn,done):
        nonlocal busy
        if busy:return
        busy=True
        state.set(msg)
        def worker():
            try:jobs.put((done,fn()))
            except Exception as e:jobs.put((show,'操作失败，请检查设备或 Codex 登录。'+type(e).__name__))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal busy
        if not jobs.empty():
            done,value=jobs.get()
            busy=False
            state.set('就绪')
            done(value)
        w.after(100,poll)
    poll()
    def ask():
        text=entry.get().strip()[:500]
        if not text or busy:return
        show('搭档  '+text)
        def reply(s):
            conversation.append((text,s))
            del conversation[:-4]
            show('夜影  '+s)
        run('夜影正在想…',lambda:respond(text,read(),conversation),reply)
    def remember():
        text=entry.get().strip()
        if text:
            try:teach((lessons()+'\n'+text).strip())
            except (ValueError,OSError):return show('未保存，请在教学本检查长度和权限。')
            show('已加入教学本  '+text)
    def history():
        h=memory()
        show('\n'.join(time.strftime('%m-%d %H:%M',time.localtime(t))+' '+k+' '+v for t,k,v in h['recent']) or '还没有记录。')
    def order():
        k=entry.get().strip(' ，。！？').removeprefix('夜影').strip(' ，')
        m={'跟随':'follow','跟着我':'follow','过来':'follow','陪伴':'companion','休息':'pause','暂停':'pause','停止':'stop','急停':'stop'}.get(k)
        if m:select(m);show('已切换  '+k)
        else:show('支持跟随、过来、陪伴、休息、暂停、急停。')
    def lookup():
        show('本地配方（含基础参考）\n'+ '\n'.join(k+' '+str(v) for k,v in research(entry.get(),'').items()))
    row=tk.Frame(w,bg='#141522')
    row.pack(pady=6)
    for i,(name,fn) in enumerate([('问夜影',ask),('保存教导',remember),('执行口令',order),('最近经历',history),('本地查配方',lookup)]):
        tk.Button(row,text=name,width=14,command=fn).grid(row=i//3,column=i%3,padx=4,pady=4)
    tk.Button(w,text='紧急停止',command=lambda:select('stop'),bg='#a2354d',fg='white').pack(fill='x',padx=14,pady=8)
