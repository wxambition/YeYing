"""Optional push-to-talk. Audio stays in memory; pass text to the chat queue."""
import sys,os,time,ctypes,base64,subprocess,uuid,wave,re
from agent import R,BASE,save,read
from gamechat import key,session,normalize
from skills import allow_wood
sys.path.insert(0,str(R/'voice_deps'))
MODEL=R/'sensevoice'
MF=os.getenv('YEYING_SESSION')
PREFIX='mf_' if MF else ''
STATUS=R/(PREFIX+'voice_status')
if MF:
    def key():
        return MF if (R/'mf_session').read_text().strip()==MF else ''
    def session(_):
        path=R/'mf_status'
        if path.exists() and time.time()-path.stat().st_mtime<3 and path.read_text().startswith(MF+' '):return MF
        return ''


def engine():
    import sherpa_onnx
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(MODEL/'verified.onnx'),tokens=str(MODEL/'tokens.txt'),
        num_threads=4,use_itn=True,language='zh')

def decode(rec,pcm,rate):
    import numpy as np
    data=np.frombuffer(pcm,dtype='<i2').astype('float32')/32768
    if len(data)<rate*.32 or np.max(np.abs(data))<.006:return ''
    stream=rec.create_stream()
    stream.accept_waveform(rate,data)
    rec.decode_stream(stream)
    text=re.sub(r'<\|.*?\|>','',stream.result.text).strip()
    return re.sub(r'^(夜颖|叶影|夜莹|夜营|叶颖|叶英|夜鹰|夜樱)[，, ]?', '夜影，',text)[:240]

def speak(text):
    payload=base64.b64encode(text.encode()).decode()
    return subprocess.Popen(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
        str(BASE/'local_tts.ps1'),payload],creationflags=subprocess.CREATE_NO_WINDOW)

def active(token):
    return (R/(PREFIX+'voice_on')).read_text().strip()==token and bool(key())

def run(token):
    import sounddevice as sd
    rec=engine()
    device=sd.query_devices(kind='input')
    rate=int(device['default_samplerate'])
    save(STATUS,'就绪 · 按住 F8 说话')
    pressed=lambda:bool(ctypes.windll.user32.GetAsyncKeyState(0x77)&0x8000)
    sound=None
    out=R/(PREFIX+'voice_reply')
    armed=False
    try:
        while active(token):
            time.sleep(.035)
            if sound and sound.poll() is not None:
                if sound.returncode:save(STATUS,'语音播放失败，请检查中文语音包')
                sound=None
            if out.exists() and not sound:
                data=out.read_text(encoding='utf8').split(' ',2)
                out.unlink(missing_ok=True)
                if len(data)==3 and data[:2]==[token,key()]:sound=speak(data[2])
            if not pressed():
                armed=True
                continue
            if not armed:continue
            armed=False
            sid=session(read())
            k=key()
            if not sid:
                save(STATUS,'等待夜影进服并关闭游戏菜单')
                continue
            if sound:
                sound.terminate()
                sound=None
            save(STATUS,'正在听 · 松开 F8 发送')
            chunks=[]
            with sd.RawInputStream(samplerate=rate,channels=1,dtype='int16') as mic:
                start=time.monotonic()
                while active(token) and pressed() and time.monotonic()-start<15:
                    chunks.append(bytes(mic.read(rate//20)[0]))
            if not active(token):break
            save(STATUS,'本地识别中…')
            text=decode(rec,b''.join(chunks),rate)
            if not text:
                save(STATUS,'没听清，请按住 F8 重说')
                continue
            if not active(token) or sid!=session(read()) or k!=key():continue
            if allow_wood(normalize(text)):
                save(STATUS,'采树请用 T 确认 · '+text[:18])
                continue
            if not re.search(r'[\w一-龥]',text):continue
            save(STATUS,'听到 · '+text[:32])
            if MF:
                if not text.startswith(('!','/')):save(R/'mf_input',MF+' '+text)
                continue
            save(R/f'in-{time.time_ns()//1000000}-{uuid.uuid4()}.voice.chat',f'{sid} {k} {text}')
    finally:
        if sound and sound.poll() is None:sound.terminate()

if __name__=='__main__':
    if sys.argv[1]=='test':
        with wave.open(str(R/'voice_test.wav')) as wav:
            print(decode(engine(),wav.readframes(wav.getnframes()),wav.getframerate()))
    else:
        try:run(sys.argv[1])
        except Exception as e:
            save(STATUS,'语音异常 '+type(e).__name__+' '+str(e)[:36])
            raise
