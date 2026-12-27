import sys
from animation_sc import blend
import diagnostics_sc
import vitals
import time, math, json, hashlib
from pathlib import Path

def clock(seconds):
    n=max(0,int(seconds))
    return f'{n//3600:02}:{n//60%60:02}:{n%60:02}'

class Record:
    def __init__(self,path):
        self.path=Path(path)
        self.key=self.contract=self.day=self.start=self.owner=self.last=None
        self.elapsed=0
        self.state=(None,None,0)
    def update(self,f,epoch,t):
        a=f.actor.state
        if not f.actor.HasField('state'):
            self.key=self.contract=self.last=None
            self.state=(None,None,self.elapsed)
            return
        q=a.tracked_contract
        key=(epoch,a.player_name,q.revision) if a.HasField('tracked_contract') else None
        if key!=self.key or not key:
            self.key,self.contract=key,None
        if q.HasField('details'):self.contract=q.details
        if self.owner and a.player_name and self.owner!=a.player_name:
            self.elapsed=0
            self.last=None
        if a.player_name:self.owner=a.player_name
        if self.last is not None and 0<t-self.last<2:self.elapsed+=t-self.last
        self.last=t
        gain=None
        if a.player_name:
            day=time.strftime('%Y-%m-%d')
            user=hashlib.sha256(a.player_name.encode()).hexdigest()
            if self.day!=(day,user):
                self.day=(day,user)
                try:
                    data=json.loads(self.path.read_text(encoding='utf8'))
                    if not isinstance(data,dict) or data.get('date')!=day:data={}
                except (OSError,ValueError):data={}
                data['date']=day
                if type(data.get(user))!=int:data[user]=a.uec_balance
                self.start=data[user]
                try:
                    tmp=self.path.with_suffix('.tmp')
                    tmp.write_text(json.dumps(data),encoding='utf8')
                    tmp.replace(self.path)
                except OSError:pass
            gain=a.uec_balance-self.start
        self.state=(self.contract,gain,self.elapsed)

record=Record(Path(sys.executable if getattr(sys,"frozen",False) else __file__).with_name('daily.json'))
demo_end=time.time()+2700
def mock(f):
    a=f.actor.state
    a.player_name='ORION'
    a.location.armistice_zone=True
    a.location.jurisdiction.display_name='Hurston Dynamics'
    for n in ('Stanton','Hurston','Lorville'):a.location.hierarchy.add(display_name=n)
    f.actor.vitals.pressure=1.01
    f.actor.environment.external_temperature=23.8
    f.actor.environment.breathable_atmosphere=True
    q=a.tracked_contract.details
    q.title='緊急醫療物資運送'
    q.giver_name='Covalex'
    q.current_objective.text='將剩餘 2 箱醫療物資送至 Lorville 貨運中心'
    q.objectives_completed=3;q.objectives_total=5
    q.ends_at_unix_ms=int(demo_end*1000)

circle=tuple((math.cos(k*math.pi/6),math.sin(k*math.pi/6)) for k in range(13))
turn_start=turn_last=None
def turn_angle(seconds):
    return math.pi*.5*(1-math.cos(seconds*math.pi/8))
beat=last_beat=0.0
def render(f,demo,mode,t,txt,stroke,panel,btn,other,mute,voice,note):
    import stops
    stops.sidebar(f,mode,t,txt,stroke,panel,diagnostics_sc)
    # Compress the left panel grid while preserving the height of its text.
    original_text,original_line,original_panel=txt,stroke,panel
    def left(x):return 40+(x-40)*.775
    def txt(x,y,value,n,col,anchor='center'):
        original_text(left(x),y,value,max(14,round(n*.87)),col,anchor)
    def stroke(*points,**style):
        original_line(*(left(value) if j%2==0 else value for j,value in enumerate(points)),**style)
    def panel(x,y,w,h,*args):
        original_panel(left(x),y,w*.775,h,*args)
    mint='#60f5b7';white='#ddfff5';soft='#88b6be';amber='#ffc572';red='#ff7966';grid='#154453'
    a=f.actor.vitals;st=f.actor.state;env=f.actor.environment
    state=f.actor.HasField('state');has=f.actor.HasField('environment')
    loc=st.location;located=st.HasField('location')
    task,gain,elapsed=(st.tracked_contract.details,78400,3672) if demo else record.state
    def fit(text,limit,tail=False):
        text=' '.join(text.split())
        units=0
        for j,ch in enumerate(text[::-1] if tail else text):
            units+=1 if ch.isascii() else 2
            if units>limit:return '…'+text[-j:] if tail else text[:j]+'…'
        return text
    for x,title in [(40,'01   /   生理監測'),(1130,'02   /   環境監測')]:
        panel(x,126,430,420,'#061f27')
        txt(x+28,161,title,22,mint,'w');stroke(x+26,190,x+404,190,col=grid)
    for j,(name,g) in enumerate(zip(['生命值','血氧','飽食度','水分'],[a.health,a.oxygen,a.hunger,a.thirst])):
        y=219+57*j
        v=g.current/g.max if g.max>0 else None
        color=vitals.gauge_color(tuple(vitals.names)[j],g) or mint
        txt(68,y,name,19,color if color!=mint else white,'w');txt(442,y,vitals.display(g),23,color,'e')
        for k in range(34):stroke(68+11*k,y+21,76+11*k,y+21,col=color if v!=None and k<round(34*v) else grid,b=6)
    for j,(k,value) in enumerate([('核心體溫',f'{a.body_temperature.current:.1f} °C' if a.HasField('body_temperature') else '—'),('藥物中毒', {0:'無',1:'輕微',2:'中毒',3:'過量'}.get(a.intoxication_level,'—'))]):
        txt(68,456+j*49,k,19,white,'w');txt(442,456+j*49,value,21,amber if j and a.intoxication_level else mint,'e')
    rows=[('外部溫度',f'{env.external_temperature:.1f} °C' if has else '—'),('大氣壓力',f'{a.pressure:.2f} atm'),('當地重力',f'{a.gravity:.2f} G'),('輻射率',f'{env.ambient_radiation_rate:.4g}' if has else '—'),('大氣呼吸','可呼吸' if env.breathable_atmosphere else '不可呼吸' if has else '—'),('停火區',('區內' if loc.armistice_zone else '區外') if located else '—')]
    for j,(k,val) in enumerate(rows):
        y=220+55*j
        txt(1158,y,k,19,white,'w');txt(1531,y,val,22,red if val=='不可呼吸' else mint if val!='—' else soft,'e')
        if j<5:stroke(1158,y+27,1531,y+27,col=grid)
    txt(510,145,mode,21,mint,'w');txt(1090,145,fit(st.player_name,18),18,soft,'e')
    # Ease through a half-turn about the vertical axis, then return.
    global turn_start,turn_last
    if turn_last is None or t-turn_last>1:turn_start=t
    turn_last=t
    yaw=turn_angle(t-turn_start)
    co,si=math.cos(yaw),math.sin(yaw)
    breath=math.sin(t*1.65)
    scan=305.5-139.5*math.cos(t*.91)
    def project(x,y,z):
        side=x*co+z*si
        depth=z*co-x*si
        scale=850/(850-depth)
        return 800+1.24*side*scale,300+(y-300)*scale+depth*.08
    def mesh(rows,far=False):
        rings=[]
        for x,y,w,d,z in rows:
            ring=[project(x+w*u,y,z+d*v) for u,v in circle]
            rings.append(ring)
            color=blend('#175149' if far else '#309e88','#328472' if far else mint,math.exp(-((y-scan)/18)**2))
            stroke(*(val for pt in ring for val in pt),col=color)
        for k,(u,v) in enumerate(circle[:-1]):
            depth=v*co-u*si
            col=('#174a43' if far else '#20584f') if depth<-.2 else ('#27786a' if far else mint if abs(depth)<.32 else '#36b598')
            stroke(*(val for row in rings for val in row[k]),col=col,b=1.25)
    def limb(sign):
        far=sign>0 and si>.32
        mesh([(sign*x,y,w,d,z) for x,y,w,d,z in [
            (33,221,6,8,0),(39,230,11,12,0),(44,248,9,10,-1),(50,265,6,7,-4),
            (55,276,8,9,-1),(63,298,4,5,6),(67,308,6,5,9),(71,320,2,3,12)]],far)
        mesh([(sign*x,y,w,d,z) for x,y,w,d,z in [
            (15,304,14,17,0),(17,319,15,17,1),(19,337,13,15,2),(20,364,8,10,3),
            (22,376,10,12,-1),(23,388,10,11,-3),(24,417,5,6,-1),(27,427,9,14,6),(30,432,10,17,8)]],far)
    limb(1)
    mesh([(0,166,5,6,0),(0,171,14,15,0),(0,183,17,19,1),(0,195,15,17,3),
          (0,207,7,10,5),(0,214,9,9,0),(0,220,32,13,0),(0,233,36+breath*2,19+breath,2),
          (0,247,33+breath*2,21+breath,2),(0,262,27,17,0),(0,278,23,14,0),
          (0,293,28,17,0),(0,307,29,18,-2),(0,315,19,13,-1)])
    # The visor and dorsal seam distinguish front and back.
    for points,visible in [
        ([(-14,182,12),(0,181,21),(14,182,12),(11,191,15),(0,193,21),(-11,191,15),(-14,182,12)],co),
        ([(0,214,-10),(0,233,-19),(0,247,-20),(0,278,-15),(0,304,-20)],-co)]:
        stroke(*(v for point in points for v in project(*point)),col=blend('#164439',white,max(0,visible)),b=2)
    limb(-1)
    for sign in (-1,1):
        for k in range(25):
            x=800+sign*131;y=175+10*k
            stroke(x,y,x+sign*(15 if k%4==0 else 6),y,col=soft if k%4==0 else grid)
    stroke(647,scan,953,scan,col=mint,b=2)
    txt(552,272,'PULSE',16,soft);txt(552,318,f'{a.heart_rate:.0f}',45,vitals.pulse_color(a.heart_rate) or mint);txt(552,355,'BPM',16,soft)
    txt(1045,272,'OXYGEN',16,soft);txt(1045,318,vitals.display(a.oxygen),28,vitals.gauge_color('oxygen',a.oxygen) or mint);txt(1045,355,'SpO₂',16,soft)
    # Integrate frequency so a new heart rate never jumps the waveform.
    global beat,last_beat
    beat=(beat+min(.1,max(0,t-last_beat))*a.heart_rate/60)%1
    last_beat=t
    wave=[]
    for j in range(301):
        phase=(j/100-beat)%1
        y=sum(h*math.exp(-((phase-x)/width)**2) for x,h,width in [(.14,4,.038),(.32,-7,.02),(.36,27,.014),(.4,-11,.02),(.64,6,.065)]) if a.heart_rate else 0
        wave.extend((515+j*1.9,484-y))
    stroke(*wave,col=vitals.pulse_color(a.heart_rate) or mint,b=2)
    txt(800,526,'心率動態示意   /   PULSE LINK',15,soft)
    panel(40,563,1520,65)
    path='   ›   '.join(stops.station.local(o.display_name or o.id) for o in loc.hierarchy)
    txt(68,595,'所在位置',19,mint,'w');txt(200,595,fit(path,49,True) or '位置未知',21,white,'w')
    txt(1532,595,fit(loc.jurisdiction.display_name,25) or '管轄區未知',18,soft,'e')
    panel(40,644,1520,135)
    txt(68,678,'追蹤任務',19,mint,'w')
    if task is not None:
        txt(200,678,fit(task.title,41),22,white,'w')
        txt(68,721,fit(task.current_objective.text,53) or '等待目標更新',20,white,'w')
        txt(68,754,fit(task.giver_name,56),16,soft,'w')
        total=task.objectives_total;done=task.objectives_completed
        txt(970,683,f'目標進度   {done} / {total}' if total else '目標數量未知',18,soft,'w')
        stroke(970,730,1230,730,col=grid,b=10)
        if total and done:stroke(970,730,970+260*min(1,done/total),730,col=mint,b=10)
        deadline=task.ends_at_unix_ms/1000-time.time() if task.HasField('ends_at_unix_ms') else None
        txt(1405,682,'剩餘時間',18,soft)
        txt(1405,728,clock(math.ceil(deadline)) if deadline!=None else '無時限',30,amber if deadline!=None and deadline<300 else white)
    else:txt(200,678,'等待任務資料' if st.HasField('tracked_contract') else '目前沒有追蹤任務',21,soft,'w')
    for x,k,value in [(45,'帳戶餘額  /  aUEC',f'{st.uec_balance:,}' if state else '—'),(340,'今日淨收益  /  aUEC',f'{gain:+,}' if gain!=None else '—'),(648,'本次遊戲時間',clock(elapsed)),(927,'犯罪等級',str(st.crime_stat) if state else '—')]:
        txt(x,824,k,17,soft,'w');txt(x,866,value,26,white,'w')
    if demo:btn(888,816,151,'切換預覽',other)
    btn(1052,816,166,'中文語音  '+('ON' if voice else 'OFF'),mute)
    original_text(800,929,note,18,amber if note else mint)
