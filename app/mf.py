"""Mineflayer mode uses a single session marker shared by the agent and launcher."""
import json,os,shutil,socket,subprocess,sys,time,uuid
from agent import R,BASE,save,lock,control
from settings import BOT,LEADER
ROOT=R/'mindcraft-ref'
SESSION=R/'mf_session'
VOICE=R/'mf_voice_on'
STATUS=R/'mf_status'
def readfile(p):
    try:return p.read_text(encoding='utf8').strip()
    except OSError:return ''
def stop():
    save(VOICE,'')
    save(SESSION,'')
def live():
    return bool(readfile(SESSION)) and STATUS.exists() and time.time()-STATUS.stat().st_mtime<4 and readfile(STATUS).startswith(readfile(SESSION)+' ')
def start():
    with lock('mf.lock'):
        if live():return
        if not (R/'account').exists() or not (R/'leader').exists():raise RuntimeError('请先运行 configure.py')
        if not (ROOT/'yeying.js').exists():raise RuntimeError('请先运行 install.ps1')
        pcl=R/'status'
        if pcl.exists() and time.time()-pcl.stat().st_mtime<3:raise RuntimeError('请先退出夜影的 PCL 窗口')
        try:
            with socket.create_connection(('127.0.0.1',25576),timeout=.6):pass
        except OSError:raise RuntimeError('请先启动本机服务器并等待加载完成')
        with socket.socket() as sock:
            try:sock.bind(('127.0.0.1',18476))
            except OSError:raise RuntimeError('后台仍在运行或正在退出，请稍等')
        control('stop')
        token=uuid.uuid4().hex
        save(VOICE,'')
        save(SESSION,token)
        env=dict(os.environ,YEYING_SESSION=token)
        exe=shutil.which('codex.exe')
        if not exe:
            paths=list((BASE.home()/'AppData/Local/OpenAI/Codex/bin').glob('*/codex.exe'))
            if paths:exe=str(max(paths,key=lambda p:p.stat().st_mtime))
        if not exe:raise RuntimeError('未找到 Codex')
        env['YEYING_CODEX']=exe
        with (R/'mf.log').open('w',encoding='utf8') as log:
            return subprocess.Popen(['node.exe','yeying.js'],cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
def panel():
    import tkinter as tk
    from tkinter import messagebox
    from gpt import lessons,teach
    w=tk.Tk()
    w.title('夜影 / Mineflayer')
    w.configure(bg='#151727')
    def label(text,size=11):
        a=tk.Label(w,text=text,bg='#151727',fg='#e3dcff',font=('Microsoft YaHei UI',size),wraplength=430)
        a.pack(padx=22,pady=6)
        return a
    def button(text,fn,bg='#373250'):
        b=tk.Button(w,text=text,command=fn,bg=bg,fg='white',font=('Microsoft YaHei UI',11),relief='flat',pady=7)
        b.pack(fill='x',padx=24,pady=5)
        return b
    label('夜影   /   Mineflayer',17)
    label('只用 PCL 启动搭档。等服务器加载后，再让夜影上线。')
    state=label('离线')
    def launch():
        try:start()
        except Exception as e:messagebox.showerror('未启动',str(e))
    button('夜影上线 · 使用本机 Codex',launch)
    label('T 说话 · 夜影私聊回复 · !stop 中止当前任务')
    def toggle():
        if readfile(VOICE):save(VOICE,'');return
        if not live():return
        token=readfile(SESSION)
        save(VOICE,token)
        save(R/'mf_voice_status','加载中')
        subprocess.Popen([sys.executable,str(BASE/'voice.py'),token],cwd=BASE,env=dict(os.environ,YEYING_SESSION=token),creationflags=subprocess.CREATE_NO_WINDOW)
    voice=button('开启 F8 语音',toggle)
    label('按住 F8 说话，松开后将文字交给 Codex。语音也能触发游戏动作。',10)
    label('搭档的教导')
    box=tk.Text(w,height=5,width=48,wrap='char')
    box.pack(padx=20)
    box.insert('1.0',lessons())
    def remember():
        try:teach(box.get('1.0','end-1c'))
        except Exception as e:messagebox.showerror('无法保存',str(e))
    button('保存教导',remember)
    button('急停并让夜影下线',stop,'#983c51')
    label('关面板会关闭语音。后台会继续在线，STOP.cmd 可下线。',9)
    def refresh():
        try:
            if live():
                d=json.loads(readfile(STATUS).split(' ',1)[1])
                state.config(text=f"在线   生命 {d['hp']}   饥饿 {d['food']}   {d['task']}")
            else:state.config(text='未连接' if not readfile(SESSION) else '等待上线 · 诊断见 runtime/mf.log')
            voice.config(text='关闭语音 · '+readfile(R/'mf_voice_status')[:30] if readfile(VOICE) else '开启 F8 语音')
        finally:w.after(800,refresh)
    w.protocol('WM_DELETE_WINDOW',lambda:(save(VOICE,''),w.destroy()))
    refresh()
    w.mainloop()
if __name__=='__main__':
    if len(sys.argv)==1:panel()
    elif sys.argv[1]=='stop':stop()
    elif sys.argv[1]=='start':start()
