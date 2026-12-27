import json,sys,tkinter as tk
from pathlib import Path
names={'health':'生命值','oxygen':'血氧','hunger':'飽食度','thirst':'水分'}
path=Path(sys.executable if getattr(sys,'frozen',False) else __file__).with_name('vitals.json')

def load():
    try:
        raw=json.loads(path.read_text(encoding='utf8'))
    except (OSError,ValueError):raw={}
    return {k:raw[k] if isinstance(raw,dict) and type(raw.get(k))==int and 0<=raw[k]<=100 else 50 for k in names}

limits=load()
def low(key,g):
    return g.max>0 and round(g.current/g.max*100,5)<limits[key]
def display(g):
    if g.max<=0:return '—'
    n=round(g.current/g.max*100,5)
    return f'{int(n)}%' if n.is_integer() else f'{int(n*10)/10:.1f}%'

def gradient(level):
    if level<0:return None
    level=min(1,level)
    return '#ff%02x%02x'%(round(158-126*level),round(40+8*level))

def pulse_color(bpm):
    return gradient((bpm-120)/40)

def gauge_color(key,g):
    if g.max<=0:return None
    start=50 if key=='oxygen' else 60
    return gradient(1-round(g.current/g.max*100,5)/start)

def settings(p,bg,cyan,ice,gold):
    info=tk.StringVar(p,value='設定語音提醒門檻，顏色依生理數值漸變')
    box=tk.Frame(p,bg=bg);box.pack(pady=(12,0))
    tk.Label(box,text='生理警報門檻   /   0–100 %',bg=bg,fg=cyan,font=('Microsoft JhengHei UI',12,'bold')).grid(row=0,columnspan=4)
    fields={}
    def save(*_):
        values={}
        for k,e in fields.items():
            v=e.get().strip()
            if not v.isdecimal() or len(v)>3 or int(v)>100:
                info.set(names[k]+' 請填 0 到 100 的整數，尚未儲存')
                return False
            values[k]=int(v)
        if values!=limits:
            try:
                tmp=path.with_suffix('.tmp')
                tmp.write_text(json.dumps(values),encoding='utf8')
                tmp.replace(path)
            except OSError:
                info.set('無法寫入設定，本次執行仍有效')
                limits.update(values)
                return True
            limits.update(values)
        info.set('已套用。低於門檻時播放語音')
        return True
    timer=None
    def change(*_):
        nonlocal timer
        if timer:p.after_cancel(timer)
        timer=p.after(500,save)
    for i,(k,title) in enumerate(names.items()):
        tk.Label(box,text=title,bg=bg,fg=ice,font=('Microsoft JhengHei UI',11)).grid(row=1,column=i)
        var=tk.StringVar(box,value=str(limits[k]))
        e=tk.Entry(box,textvariable=var,width=6,justify='center',font=('Consolas',14),bg='#0b3042',fg=cyan,insertbackground=ice)
        e.grid(row=2,column=i,padx=9,pady=4)
        fields[k]=var
        var.trace_add('write',change)
        e.bind('<Return>',lambda event:(save(),'break')[1])
    tk.Label(box,textvariable=info,bg=bg,fg=gold,font=('Microsoft JhengHei UI',10)).grid(row=3,columnspan=4)
    p.protocol('WM_DELETE_WINDOW',lambda:(save(),p.destroy()))
    return save
