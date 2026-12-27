import station,stops
import animation_sc
import vitals
import personnel
import os,sys,ctypes,threading,time,math,tkinter as tk
import grpc
from sc.game.telemetry.v1 import api_pb2 as api,api_pb2_grpc as rpc
u=ctypes.windll.user32
from ctypes import wintypes as wt
try:u.SetThreadDpiAwarenessContext(-4)
except AttributeError:u.SetProcessDPIAware()
def monitors():
 class Info(ctypes.Structure):
  _fields_=[('cbSize',wt.DWORD),('monitor',wt.RECT),('work',wt.RECT),('flags',wt.DWORD)]
 result=[]
 @ctypes.WINFUNCTYPE(wt.BOOL,wt.HANDLE,wt.HDC,ctypes.POINTER(wt.RECT),wt.LPARAM)
 def read(handle,dc,rect,param):
  info=Info();info.cbSize=ctypes.sizeof(info)
  if u.GetMonitorInfoW(wt.HANDLE(handle),ctypes.byref(info)):
   b=info.work
   result.append((bool(info.flags&1),b.left,b.top,b.right-b.left,b.bottom-b.top))
  return True
 u.EnumDisplayMonitors(None,None,read,0)
 return result
r=tk.Tk()
r.title('AETHER IV   /   2.0.0 Beta   •   SC SDK 5.0.4')
screens=monitors()
_,mx,my,mw,mh=next((m for m in screens if not m[0]),screens[0] if screens else (True,0,0,r.winfo_screenwidth(),r.winfo_screenheight()))
r.geometry(f'{int(mw*.85)}x{int(mh*.8)}+{mx+mw//15}+{my+mh//15}')
r.update()
r.after(250,lambda:r.state('zoomed'))
bg='#030e19'; cyan='#50eafa'; ice='#dcfaff'; dim='#78abbf'; gold='#ffbc65'; line='#16465c'
c=animation_sc.Display(r,bg=bg,highlightthickness=0)
c.pack(fill='both',expand=True)
demo=True; frame=None; last=0; epoch=0; status=''; actions=[]; client=None; meta=None; note=''; until=0
import winsound,queue
voice=True
class AlertQueue(queue.Queue):
 # Keep at most one pending announcement of each type in the current session.
 def put(self,item,block=True,timeout=None):
  with self.not_empty:
   if item in self.queue:return
   if len(self.queue)>=24:self.queue.popleft()
   self.queue.append(item)
   self.not_empty.notify()
sounds=AlertQueue()
latched=set()
cool={}
pending={}
results=queue.Queue()
systems=['powerplants','engines','weapons','shield_generators','shield_emitters','coolers','life_support','gravity_generators','sensors']
titles=['起落架','引擎','總電源','全部艙門','VTOL','雷達 PING','耦合飛行','交錯射擊','飛船燈光','G-SAFE','SCM / NAV']
order=(0,3,4,8,5,10,6,9,7,1,2)
ping_until=0
def powerbits(v):return tuple(getattr(v.power,k) for k in systems) if v.HasField('power') else ()
def observed(v,j,f=None):
 if j==8:return v.lights_enabled if f is not None and f.vehicle.HasField('state') else None
 if j==9:return v.flight.settings.ifcs_g_safe.active if v.flight.settings.HasField('ifcs_g_safe') else None
 if j==10:return v.master_mode.mode
 if j==3:return v.doors.open_state or None
 if j==4:return v.flight.state.vtol or None
 if j==5:return None
 if j==6:return v.flight.settings.ifcs_coupled.active if v.flight.settings.HasField('ifcs_coupled') else None
 if j==7:return f.weapons.settings.staggered_fire if f is not None and f.weapons.HasField('settings') else None
 if j==0:return v.flight.state.gear
 bits=powerbits(v)
 return (bits[1] if bits else None) if j==1 else bits
def update_pending(v,ok,f):
 global ping_until
 if not ok:ping_until=0
 while not results.empty():
  j,req,error=results.get()
  if pending.get(j) is not req:continue
  if error:
   del pending[j];notify(titles[j]+' · '+error)
  elif j==5:
   del pending[j]
   if ok and req['epoch']==epoch and req['ship']==v.name:
    ping_until=time.monotonic()+.85
    notify('雷達 PING · 遊戲已受理')
  else:req['accepted']=True
 for j,req in list(pending.items()):
  if not ok or req['epoch']!=epoch or v.name!=req['ship']:
   del pending[j];continue
  now=observed(v,j,f)
  if j==10:
   target=1 if req['before']==2 else 2
   if now==target:
    del pending[j];notify('飛船主模式 · '+('NAV' if target==1 else 'SCM'))
   elif time.monotonic()-req['start']>8:
    del pending[j];notify('主模式未變更，請確認遊戲狀態')
   continue
  if j>=3:
   if now is not None and now!=req['before'] and (j!=4 or now in (1,3)):
    del pending[j];notify(titles[j]+' · '+controls(v,f)[j][1])
   elif j in (6,8,9) and req.get('accepted') and time.monotonic()-req['start']>=.55:
    del pending[j];notify(titles[j]+' · 指令已受理，尚未確認狀態')
   elif time.monotonic()-req['start']>6 and not (j==4 and now in (2,4)):
    del pending[j];notify(titles[j]+' · 未收到狀態變更')
   continue
  if j==0 and (now in (2,4) or (now==0 and req.get('moving'))):
   req['moving']=True;continue
  if j==0:done=now in (1,3) and (now!=req['before'] or req.get('moving'))
  elif j==1:done=now is not None and now!=req['before']
  else:done=bool(now) and (not any(now) if any(req['before']) else now[0])
  if done:
   del pending[j];notify(titles[j]+' · '+({1:'已收起',3:'已放下'}[now] if j==0 else ('已開啟' if now else '已關閉') if j==1 else '反應爐已啟動' if any(now) else '九個系統已斷電'))
  elif time.monotonic()-req['start']>6:
   del pending[j];notify(titles[j]+' · '+('仍有系統供電，未確認整機斷電' if j==2 and any(req['before']) and any(now) else '未收到狀態變更，請確認遊戲畫面'))
preview=0
manual=0
event=(None,0,'')
previous=None
recent_missile=0
pulse=(None,0,0)
weapon_watch=(None,0,None,None,False)
def watch_weapon(f,t,e):
 global weapon_watch
 v=f.vehicle.state
 key=(e,v.name,v.class_name)
 old,last_seen,start,clear,reported=weapon_watch
 if old!=key or t-last_seen>1 or not f.HasField('vehicle'):
  start=clear=None
  reported=False
 level=v.annunciators.wpn
 if level in (5,6):
  clear=None
  if start is None:start=t
 else:
  start=None
  if clear is None:clear=t
  if t-clear>=10:reported=False
 weapon_watch=(key,t,start,clear,reported)
def reserve(i):
 if not i.HasField('boost') or not math.isfinite(i.boost.reserves):return None
 return min(1,max(0,round(i.boost.reserves,6)))
def boost_text(val):
 if val is None:return '—'
 if .99<val<1:return '>99%'
 if .19<val<.2:return '<20%'
 return f'{val:.0%}'
flight_memory=None
def propulsion(f,t,e):
 global flight_memory
 v=f.vehicle.state;i=v.flight.instruments
 if not v.HasField('flight'):
  flight_memory=None;return
 key=(e,v.name,v.class_name)
 m=v.master_mode.mode
 val=reserve(i)
 if not flight_memory or flight_memory[0]!=key or t-flight_memory[1]>3:
  flight_memory=(key,t,m,None,False,False)
 _,_,prev_mode,prev_val,low,below80=flight_memory
 def play(k):
  if voice:sounds.put((e,k))
 if m==1 and prev_mode in (2,3):play('nav_enter')
 if m==2 and prev_mode==1:play('nav_exit')
 if val is not None:
  if val<.8:below80=True
  if val==0:
   low=True
   if prev_val is not None and prev_val>0:play('boost_off')
  elif val<.2 and not low:
   low=True;play('boost_hot')
  elif val==1 and prev_val is not None and prev_val<1:
   low=False
   if below80:play('boost_ready')
   below80=False
  elif val>.2 and low:
   low=False;play('boost_available')
  prev_val=val
 flight_memory=(key,t,m or prev_mode,prev_val,low,below80)
g_run=None
def sustained_g(f,t,e):
 global g_run
 v=f.vehicle.state
 i=v.flight.instruments
 value=i.g_meter.current
 if not i.HasField('g_meter') or not math.isfinite(value) or abs(value)<=7:
  g_run=None
  return
 key=(e,v.name,v.class_name)
 if g_run is None or key!=g_run[0] or t-g_run[2]>1:
  g_run=(key,t,t,False)
 _,start,_,announced=g_run
 due=t-start>=5 and not announced
 g_run=(key,start,t,announced or due)
 if due and voice:sounds.put((e,'sustained_g'))
def boarding_values(v):
 i=v.flight.instruments
 return {'board_hull':v.health if v.HasField('health') else None,
         'board_hydrogen':i.hydrogen_fuel if v.flight.HasField('instruments') else None,
         'board_quantum':i.quantum_fuel if i.HasField('quantum_fuel') else None}

class Boarding:
 def __init__(self):
  self.session=None;self.armed=False;self.pending=set();self.until=0;self.onboard=False
 def check(self,v,mode,walking,ok,t,e):
  if not ok or e!=self.session:
   self.__init__();self.session=e
   if not ok:return
  if walking:
   self.armed=True;self.pending.clear();self.onboard=False;return
  if mode not in ('飛行','戰鬥') or v.type not in (0,1):return
  values=boarding_values(v)
  if self.armed:
   self.armed=False;self.onboard=True;self.until=t+5
   self.pending=set(values) if voice else set()
  if t>self.until or not voice:self.pending.clear()
  for k,val in values.items():
   if k not in self.pending or val is None or not math.isfinite(val) or val<0:continue
   self.pending.remove(k)
   if val<.8:sounds.put((e,k))
boarding=Boarding()

def sound_current(k):
 current=frame
 if current is None:return False
 v=current.vehicle.state
 if k.startswith('board_'):
  value=boarding_values(v).get(k)
  return boarding.onboard and value is not None and 0<=value<.8
 if k=='sustained_g':
  run_state=g_run
  return bool(run_state and run_state[3] and time.monotonic()-run_state[2]<1 and abs(v.flight.instruments.g_meter.current)>7)
 if k=='nav_enter':return v.master_mode.mode==1
 if k=='nav_exit':return v.master_mode.mode==2
 if k in ('shield','rear','thr') and v.master_mode.mode==1:return False
 if k.startswith('boost_'):
  i=v.flight.instruments;x=reserve(i)
  if x is None:return False
  return {'boost_off':x<=.2,'boost_hot':0<x<.2,'boost_ready':x==1,'boost_available':.2<x<1}.get(k,False)
 return k in latched
def capture(f,t,e):
 watch_weapon(f,t,e)
 global pulse
 v=f.vehicle.state;key=(e,v.name)
 _,miss,hit=pulse if pulse[0]==key and f.HasField("vehicle") else (None,0,0)
 pulse=(key,t+2 if v.annunciators.misl>=3 else miss,t+.35 if v.annunciators.hit>=3 else hit)
def cycle():
 global manual
 manual=(manual+1)%3
def ammo(w,kind):
 amounts=[x.amount for x in w.countermeasures if x.type==kind]
 return sum(amounts) if amounts else None
def detect(f,t):
 global event,previous,recent_missile
 v=f.vehicle.state;op=f.actor.state.operator_mode
 valid=f.HasField('vehicle') or f.HasField('turret') or (f.actor.state.locomotion==3 and f.HasField('weapons'))
 key=(epoch,v.name)
 if not valid:
  event=(None,0,'');previous=None;recent_missile=0
  return ''
 ann=v.annunciators
 hp=v.health if v.HasField('health') else None
 sh=v.shields.level if v.HasField('shields') and v.power.shield_generators else None
 m=v.master_mode.mode
 if previous is None or previous[0]!=key or t-previous[4]>3:
  previous=None;recent_missile=0;event=(None,0,'')
 if pulse[0]==key:recent_missile=max(recent_missile,pulse[1])
 if ann.misl>=3:recent_missile=t+2
 why='飛彈來襲' if t<recent_missile else '遭受命中' if ann.hit>=3 or (pulse[0]==key and t<pulse[2]) else ''
 if not why and previous:
  _,h,b,old,_=previous
  if hp!=None and h!=None and h-hp>.001:why='船體完整度下降'
  elif m==old==2 and sh!=None and b!=None and b-sh>.025:why='護盾快速下降'
 previous=key,hp,sh,m,t
 if why:event=(key,t+15,why)
 direct={3:'戰鬥操作',4:'砲塔操作',5:'飛彈操作'}.get(op)
 return why or direct or (event[2]+'  ·  '+str(math.ceil(event[1]-t))+' s' if event[0]==key and t<event[1] else '')
extra={'missile':'飛彈來襲','critical':'船體危急','rear':'後盾失效','decoy':'熱誘彈不足','empty':'熱誘彈耗盡','noise':'干擾彈耗盡','wpn':'武器嚴重警示','thr':'推進異常','cool':'冷卻異常'}
thr_nav_muted=False
def tactical(f,t):
 global weapon_watch,thr_nav_muted
 snapshot=weapon_watch
 key,seen,start,clear,reported=snapshot
 ship=f.vehicle.state
 if key==(epoch,ship.name,ship.class_name) and ship.annunciators.wpn in (5,6) and start is not None and seen-start>=2:
  latched.add('wpn')
  if not reported:
   weapon_watch=(key,seen,start,clear,True)
   if voice:sounds.put((epoch,'wpn'))
 else:latched.discard('wpn')
 v=f.vehicle.state;w=f.weapons;ann=v.annunciators
 if thr_nav_muted and v.master_mode.mode!=1:latched.discard('thr')
 thr_nav_muted=v.master_mode.mode==1 and ann.thr>=3
 n=ammo(w,1)
 for k,on in [('missile',t<recent_missile),('critical',v.HasField('health') and v.health<.2),('rear',v.master_mode.mode!=1 and v.power.shield_generators and len(v.shields.faces)>=2 and v.shields.faces[1]<=0),('empty',n==0),('decoy',n!=None and 0<n<=5),('noise',ammo(w,2)==0),('thr',ann.thr>=3),('cool',ann.cool>=3)]:
  if not on:latched.discard(k)
  elif k not in latched:
   latched.add(k)
   if voice and t>=cool.get(k,0) and not (k=='thr' and thr_nav_muted):
    cool[k]=t+(5 if k=='missile' else 30);sounds.put((epoch,k))

mode='待機'
def speak():
 while True:
  e,k=sounds.get()
  if voice and e==epoch and (k=='test' or (live() and sound_current(k))):
   try:winsound.PlaySound(os.path.join(os.path.dirname(os.path.abspath(__file__)),'voice',k+'.wav'),winsound.SND_FILENAME|winsound.SND_NODEFAULT)
   except RuntimeError:notify('無法播放，請檢查音訊輸出')
def mute():
 global voice
 voice=not voice
 if voice:notify('語音已開啟')
def ratio(g):return g.current/g.max if g.max>0 else None
def warnings(v,a,ship,ok):
 if not ok:latched.clear();return
 now=time.monotonic()
 for k in vitals.names:
  if not vitals.low(k,getattr(a,k)):latched.discard(k)
  elif k not in latched:
   latched.add(k)
   if voice and now>=cool.get(k,0):
    cool[k]=now+30;sounds.put((epoch,k))
 for k,val,limit in [('hull',v.health if v.HasField('health') and v.health>=.2 else None,.5),('shield',v.shields.level if v.master_mode.mode!=1 and v.HasField('shields') and (not v.HasField('power') or v.power.shield_generators) else None,.25),('fuel',v.flight.instruments.hydrogen_fuel if ship else None,.15)]:
  if val is None or val>=limit+.04:latched.discard(k)
  elif val<limit and k not in latched:
   latched.add(k)
   if voice and now>=cool.get(k,0):
    cool[k]=now+30;sounds.put((epoch,k))
def controls(v,f=None):
 gear=v.flight.state.gear
 power=v.HasField('power')
 door=observed(v,3);vtol=observed(v,4);coupled=observed(v,6);stagger=observed(v,7,f)
 lights=observed(v,8,f);safe=observed(v,9,f)
 mm=v.master_mode.mode
 switch={1:'v_master_mode_set_scm',2:'v_master_mode_set_nav'}.get(mm,'')
 current_mode={1:'NAV → SCM',2:'SCM → NAV',3:'STEALTH'}.get(mm,'無資料')
 if switch and actions and switch not in actions:
  current_mode='NAV' if mm==1 else 'SCM'
 ping=time.monotonic()<ping_until
 def label(value):return '已開啟' if value else '已關閉' if value is False else '無資料'
 return [
 (titles[0],{1:'已收起',2:'放下中',3:'已放下',4:'收起中'}.get(gear,'無資料'),'v_toggle_landing_system' if gear in (1,3) else '',gear==3),
 (titles[1],label(v.power.engines if power else None),'v_power_toggle_thrusters' if power else '',v.power.engines),
 (titles[2],('已開啟' if v.power.powerplants else '部分供電' if any(powerbits(v)) else '已關閉') if power else '無資料',power_action(v) if power else '',v.power.powerplants),
 (titles[3],{1:'已開啟',2:'已關閉'}.get(door,'無資料'),'v_toggle_all_doors' if door else '',door==1),
 (titles[4],{1:'已收起',2:'展開中',3:'已展開',4:'收起中'}.get(vtol,'無資料'),'v_vtol_toggle' if vtol in (1,3) else '',vtol==3),
 (titles[5],'已受理' if ping else '點按掃描','v_invoke_ping' if v.HasField('flight') and not ping else '',ping),
 (titles[6],'已耦合' if coupled else '已解耦' if coupled is False else '無資料','v_ifcs_vector_decoupling_toggle' if v.HasField('flight') else '',bool(coupled)),
 (titles[7],label(stagger),'v_weapon_staggered_fire_toggle' if stagger is not None else '',bool(stagger)),
 (titles[8],label(lights),'v_lights' if lights is not None else '',bool(lights)),
 (titles[9],label(safe),'v_ifcs_toggle_gforce_safety' if v.HasField('flight') else '',bool(safe)),
 (titles[10],current_mode,switch,mm==1)]
def button_data(f,ok):
 v=f.vehicle.state
 for j,(title,state,name,on) in enumerate(controls(v,f)):
  enabled=ok and f.HasField('vehicle') and bool(name) and name in actions and not locked(j)
  key=(epoch,v.name,state,name) if enabled else None
  if j in pending and name:state='等待回報'
  elif ok and name and name not in actions:state=(state.split(' → ')[0] if j==10 else state)+' · 不支援'
  yield title,state,key,on
def power_action(v):
 explicit='v_power_off' if any(powerbits(v)) else 'v_power_on'
 return explicit if explicit in actions else 'v_power_toggle'
def locked(j):return j in pending or (j in (1,2) and (1 in pending or 2 in pending))
def command(index,expected=None):
 current=frame
 if not live() or current is None or locked(index):return
 v=current.vehicle.state
 title,label,name,_=controls(v,current)[index]
 if expected and expected!=(epoch,v.name,label,name):return
 if not name or name not in actions:return
 req=dict(before=observed(v,index,current),start=time.monotonic(),epoch=epoch,ship=v.name)
 pending[index]=req;notify(title+' · 指令送出，等待遊戲回報')
 fire(name,index,req)
def other():
 global preview
 if demo:preview=(preview+1)%3
def run(fn,*args): threading.Thread(target=fn,args=args,daemon=True).start()
run(speak)
def stream(key,e):
 global frame,last,status,actions,client,meta
 while e==epoch:
  try:
   with grpc.insecure_channel(endpoint,options=[('grpc.enable_http_proxy',0)]) as ch:
    stub=rpc.GameTelemetryServiceStub(ch)
    md=(('authorization','Bearer '+key),)
    try: names=sorted(x.action_name for x in stub.ListTriggerableActions(api.ListTriggerableActionsRequest(),metadata=md,timeout=2).actions)
    except grpc.RpcError: names=[]
    if e!=epoch:return
    actions=names;client=stub;meta=md
    for f in stub.TelemetryStream(api.TelemetryStreamRequest(),metadata=md,timeout=3600):
     if e!=epoch:return
     stops.log.update(f,time.monotonic())
     personnel.record.update(f,e,time.monotonic())
     capture(f,time.monotonic(),e);frame=f;last=time.monotonic()
     sustained_g(f,last,e)
     propulsion(f,last,e)
  except grpc.RpcError as err:
   if e!=epoch:return
   status={'UNAUTHENTICATED':'通行碼錯誤','PERMISSION_DENIED':'存取遭拒','UNAVAILABLE':'等待遊戲 · 自動重連'}.get(err.code().name,err.code().name)
  if e==epoch:frame=None;time.sleep(2)
def live():return not demo and frame is not None and time.monotonic()-last<3
def notify(s):
 global note,until
 note=s;until=time.time()+5
def fire(name,index=None,req=None):
 if not live() or name not in actions:notify('請先連線並啟用 Game Telemetry Actions');return
 stub,md,e=client,meta,epoch
 def send():
  if e!=epoch or not live():return
  try:
   res=stub.TriggerGameAction(api.TriggerGameActionRequest(action_name=name),metadata=md,timeout=2)
   code=api.TriggerGameActionStatus.Name(res.status).replace('TRIGGER_GAME_ACTION_STATUS_','')
   err={'OK':'','UNKNOWN_ACTION':'遊戲未提供此操作','MAP_INACTIVE':'目前座位無法使用','RATE_LIMITED':'操作太快','FAILED':'遊戲執行失敗','FILTERED':'遊戲已阻擋操作'}.get(code,code)
   if err and res.message:err+='  '+res.message[:60]
  except (grpc.RpcError,ValueError) as ex:err=ex.code().name if isinstance(ex,grpc.RpcError) else '連線已變更'
  if index is None:notify(err or '指令已接受')
  else:results.put((index,req,err))
 run(send)
def dialog():
 global popup
 if hasattr(r,'popup') and r.popup.winfo_exists():r.popup.lift();return
 p=r.popup=tk.Toplevel(r);p.configure(bg=bg);p.transient(r);p.title('AETHER')

 def label(t):tk.Label(p,text=t,bg=bg,fg=ice,font=('Microsoft JhengHei UI',15),justify='left').pack(padx=32,pady=8)
 def button(t,fn):tk.Button(p,text=t,command=fn,bg=line,fg=cyan,font=('Microsoft JhengHei UI',14),width=24).pack(pady=6)
 label('連接遊戲  /  LOCAL  127.0.0.1:2942\n\nOptions → Comms, FOIP, VR & Head Tracking\n開啟 Game Telemetry，貼上遊戲通行碼。\n通行碼只在記憶體中使用。')
 entry=tk.Entry(p,show='●',width=32,font=('Consolas',18));entry.pack();entry.focus_set()
 save_limits=vitals.settings(p,bg,cyan,ice,gold)
 from tkinter import ttk
 bar=tk.Frame(p,bg=bg);bar.pack(pady=4)
 tk.Label(bar,text='地點屏蔽清單',bg=bg,fg=ice,font=('Microsoft JhengHei UI',12)).pack(side='left',padx=6)
 choices=ttk.Combobox(bar,state='readonly',width=23,font=('Microsoft JhengHei UI',12))
 choices.pack(side='left')
 def refresh_blocks():
  if not bar.winfo_exists():return
  items=stops.log.blocked
  if getattr(bar,'items',None)!=items:
   bar.items=items;choices.configure(values=items)
   if choices.get() not in items:choices.set(items[0] if items else '尚無屏蔽地點')
   undo.configure(state='normal' if items else 'disabled')
  bar.after(400,refresh_blocks)
 undo=tk.Button(bar,text='解除屏蔽',command=lambda:stops.log.block(choices.get(),False),bg=line,fg=cyan,font=('Microsoft JhengHei UI',12))
 undo.pack(side='left',padx=6);refresh_blocks()
 def connect(test=False):
  global epoch,demo,frame,status,actions
  if not save_limits():return
  key=entry.get().strip()
  if not test and (not key or not key.isascii() or not key.isprintable()):entry.bell();return
  epoch+=1;demo=test;frame=None;actions=[];status='連線中'
  if not test:run(stream,key,epoch)
  p.destroy()
 button('連線',connect);button('切回模擬預覽',lambda:connect(True));p.bind('<Return>',lambda _:connect())
 p.update_idletasks()
 p.geometry(f'+{r.winfo_rootx()+max(0,(r.winfo_width()-p.winfo_reqwidth())//2)}+{r.winfo_rooty()+max(0,(r.winfo_height()-p.winfo_reqheight())//2)}')
def sample():
 f=api.TelemetryStreamResponse();v=f.vehicle.state;i=v.flight.instruments;a=f.actor.vitals
 v.lights_enabled=preview==1
 v.flight.settings.ifcs_g_safe.enabled=True;v.flight.settings.ifcs_g_safe.active=True
 v.doors.open_state=2;v.flight.state.vtol=1
 v.flight.settings.ifcs_coupled.enabled=True;v.flight.settings.ifcs_coupled.active=True
 f.weapons.settings.staggered_fire=preview==1
 v.power.weapons=True;v.power.coolers=True;v.power.sensors=True;v.power.engines=True;v.power.powerplants=True;v.power.shield_generators=True
 v.name='RSI  /  CONSTELLATION';v.health=.96;v.shields.level=.84;v.shields.faces.extend([.98,.72,.86,.8])
 i.boost.reserves=.78
 i.g_meter.current=4.8;i.g_meter.max=6.2
 i.speed=235+12*math.sin(time.time()/4);i.hydrogen_fuel=.74;i.quantum_fuel=.92;v.master_mode.mode=2;v.flight.state.gear=1
 for g,n in zip([a.health,a.oxygen,a.hunger,a.thirst],[98,99,76,62]):g.current=n;g.max=100
 a.body_temperature.current=36.7;a.gravity=1;a.heart_rate=74;f.actor.state.uec_balance=1258400
 d=f.game.debug;d.fps=87;d.server.fps=27;d.network.ping_ms=43
 if preview!=2:
  for place in ('Pyro','Terminus','Ruin Station'):f.actor.state.location.hierarchy.add(display_name=place)
 if preview==2:personnel.mock(f);f.ClearField('vehicle');f.actor.state.locomotion=1
 else:f.actor.state.locomotion=3
 if preview==1:
  f.actor.state.operator_mode=3
  w=f.weapons;w.preset_name='ALPHA'
  for j in range(5):w.weapons.add(name=['Lynx  /  Repeater','Ion  /  Cannon'][j%2],is_powered=j!=3,ready_to_fire=j<3,contained_in_preset=j<3)
  w.countermeasures.add(type=1,amount=38);w.countermeasures.add(type=2,amount=5)
  for k in ['pwr','wpn','thr','shld','cool','qdrv','radr']:setattr(v.annunciators,k,1)
  v.annunciators.cool=3
 return f
web=None
banner=''
def location_path(loc):
 return ' › '.join(stops.station.local(o.display_name or o.id) for o in loc.hierarchy if o.display_name or o.id)[-140:] or '位置未知'

def location_label(path):
 width=0
 for j,ch in enumerate(reversed(path)):
  width+=1 if ch.isascii() else 2
  if width>44:return '…'+path[-j:]
 return path

def tablet_hud(f,ok,walking):
 v=f.vehicle.state;i=v.flight.instruments;st=f.actor.state;d=f.game.debug
 a=f.actor.vitals;env=f.actor.environment;loc=st.location
 ship=v.flight.HasField('instruments')
 nav=v.master_mode.mode==1
 def pct(x):return '—' if x is None else f'{x:.0%}'
 task,gain,elapsed=personnel.record.state if ok and f.actor.HasField('state') else (None,None,None)
 if demo:
  example=api.TelemetryStreamResponse();personnel.mock(example)
  task,gain,elapsed=example.actor.state.tracked_contract.details,78400,3672
 mission=['追蹤任務','等待任務資料' if st.HasField('tracked_contract') else '目前沒有追蹤任務','','','']
 if task is not None:
  remaining=math.ceil(task.ends_at_unix_ms/1000-time.time()) if task.HasField('ends_at_unix_ms') else None
  mission=[task.title[:100] or '追蹤任務',task.current_objective.text[:160] or '等待目標更新',task.giver_name[:60],
   f'{task.objectives_completed} / {task.objectives_total}' if task.objectives_total else '',personnel.clock(remaining) if remaining is not None else '無時限']
 site=stops.navigation_site(loc,mode)
 hud=dict(blocked=stops.log.blocked,stops=[[station.visit(p),stamp,landed] for p,stamp,landed in stops.log.rows],stopError=stops.log.error,station=station.chart(site) if site else None,location=location_path(loc),mission=mission,balance=f'{st.uec_balance:,}' if f.actor.HasField('state') else '—',gain=f'{gain:+,}' if gain is not None else '—',
  pulseColor=vitals.pulse_color(a.heart_rate),bpm=round(a.heart_rate) if f.actor.HasField('vitals') else '—',alert=' / '.join(({**extra,**{k:n+'偏低' for k,n in vitals.names.items()},'hull':'船體受損','shield':'護盾過低','fuel':'燃料不足'}).get(k,'') for k in sorted(latched)).strip(' /'))
 if f.game.HasField('debug'):
  n=d.network;s=d.server;net=d.HasField('network');server=d.HasField('server')
  now=int(time.monotonic())
  hud['server']=dict(name=d.shard_name or '—',id=d.shard_id or '—',fps=f'{s.fps:.1f}' if server else '—',pc=f'{d.fps:.0f}',ping=f'{n.ping_ms:.0f} ms' if net else '—',
    rows=[['封包遺失率',f'{n.packet_loss_percent:.2f} %' if net else '—'],['下載',f'{n.bits_per_second_in/1e6:.2f} Mbps' if net else '—'],['上傳',f'{n.bits_per_second_out/1e6:.2f} Mbps' if net else '—'],['幀時間 ms',f'{s.min_frame_time_ms:.1f} / {s.max_frame_time_ms:.1f}' if server else '—'],['伺服器卡頓',str(s.hitch_count) if server else '—']],
    history=[[now-int(t),round(x,2) if x is not None else None,round(y,2) if y is not None else None] for t,x,y in personnel.diagnostics_sc.history.samples])
 if walking:
  has=f.actor.HasField('environment')
  hud.update(elapsed=personnel.clock(elapsed) if elapsed is not None else '—',crime=st.crime_stat if f.actor.HasField('state') else '—',
   zone=loc.jurisdiction.display_name,
   drug={0:'無',1:'輕微',2:'中毒',3:'過量'}.get(a.intoxication_level,'—'),
   env=[['外部溫度',f'{env.external_temperature:.1f} °C' if has else '—'],['大氣壓力',f'{a.pressure:.2f} atm'],['當地重力',f'{a.gravity:.2f} G'],['輻射率',f'{env.ambient_radiation_rate:.4g}' if has else '—'],['呼吸', '可呼吸' if env.breathable_atmosphere else '不可呼吸' if has else '—'],['停火區',('區內' if loc.armistice_zone else '區外') if st.HasField('location') else '—']])
 else:
  items=f.weapons.weapons
  hud.update(master={1:'NAV',2:'SCM',3:'STEALTH'}.get(v.master_mode.mode,'—'),power=powerbits(v),
   g=round(i.g_meter.current,3) if i.HasField('g_meter') and math.isfinite(i.g_meter.current) else None,
   ready=f'{sum(w.ready_to_fire for w in items)}/{len(items)}' if items else '—',
   gauges=[['船體完整度',pct(v.health if v.HasField('health') else None)],['護盾總量','關閉' if nav else pct(v.shields.level if v.HasField('shields') else None)],['氫燃料',pct(i.hydrogen_fuel if ship else None)],['量子燃料',pct(i.quantum_fuel if i.HasField('quantum_fuel') else None)]])
 return hud

def sync_tablet(f,ok,walking):
 v=f.vehicle.state;sh=v.shields;i=v.flight.instruments;a=f.actor.vitals
 buttons=[];keys=[]
 for title,state,key,on in button_data(f,ok and not walking):
  keys.append(key)
  buttons.append([title,state,bool(key),on])
 def percent(x):return f'{x:.0%}' if x is not None else '—'
 if walking:
  metrics=[[name,vitals.display(getattr(a,k)),vitals.low(k,getattr(a,k)),vitals.gauge_color(k,getattr(a,k))] for k,name in vitals.names.items()]
  extra=[['體溫',f'{a.body_temperature.current:.1f} °C' if a.HasField('body_temperature') else '—'],['重力',f'{a.gravity:.2f} G'],['大氣','可呼吸' if f.actor.environment.breathable_atmosphere else '不可呼吸' if f.actor.HasField('environment') else '—']]
  main=[round(a.heart_rate),'BPM']
 else:
  metrics=[[k,percent(sh.faces[j] if j<len(sh.faces) else None)] for j,k in enumerate(['前盾','後盾','左盾','右盾'])]
  if len(sh.faces)==1:metrics=[['全向護盾',percent(sh.faces[0])]]
  extra=[['船體',percent(v.health if v.HasField('health') else None)],['熱誘彈',ammo(f.weapons,1)],['干擾彈',ammo(f.weapons,2)]]
  if v.master_mode.mode==1:metrics=[['護盾','關閉']]
  main=[round(i.speed) if v.flight.HasField('instruments') else '—','m/s']
 msg=note if ok and time.time()<until else ''
 if demo:msg='模擬預覽 · 實機連線後才可操作'
 elif not ok:msg='等待電腦連接遊戲'
 elif not msg and not any(keys) and not walking:msg='請確認座位及 Game Telemetry Actions'
 web.publish(dict(hud=tablet_hud(f,ok,walking),boost=reserve(i),boostText=boost_text(reserve(i)),burning=i.boost.engaged,status='DEMO' if demo else 'LIVE' if ok else 'OFFLINE',mode=mode,title=v.name or mode,main=main,metrics=metrics,extra=extra,buttons=buttons,order=order,person=walking,message=msg),tuple(keys))
hits=[]
def draw():
 global mode,manual
 w,h=c.winfo_width(),c.winfo_height();s=min(w/1600,h/960);ox=(w-1600*s)/2;oy=(h-960*s)/2
 c.begin();hits.clear()
 compact=False
 dial=False
 def pts(*p):
  if compact:
   return [((629+(v-800)*dial_scale if dial else 40+(v-40)*.775)*s+ox if j%2==0 else (dial_y+(v-460)*dial_scale if dial else v)*s+oy) for j,v in enumerate(p)]
  return [v*s+(ox if j%2==0 else oy) for j,v in enumerate(p)]
 def stroke(*p,col=line,b=1):c.create_line(*pts(*p),fill=col,width=max(1,b*s))
 def txt(x,y,t,n=18,col=ice,anchor='center'):
  c.create_text(*pts(x,y),text=t,fill=col,font=('Microsoft JhengHei UI' if not str(t).isascii() else 'Consolas',-max(1,int(n*s*(.77 if dial else .9 if compact else 1))),'bold'),anchor=anchor)
 def panel(x,y,W,H,fill='#071d2c'):
  c.create_polygon(*pts(x,y+14,x+14,y,x+W,y,x+W,y+H-14,x+W-14,y+H,x,y+H),fill=fill,outline=line,width=2)
  stroke(x,y+25,x,y+14,x+14,y,x+42,y,col=cyan,b=2)
 def btn(x,y,W,t,fn):
  panel(x,y,W,64,'#0b3042');txt(x+W/2,y+32,t,20,cyan);hits.append((*pts(x,y,x+W,y+64),fn))
 for x in range(0,1601,40):stroke(x,0,x,960,col='#071a28')
 for y in range(0,961,40):stroke(0,y,1600,y,col='#071a28')
 current=frame;ok=live() and current is not None;f=sample() if demo else current if ok else api.TelemetryStreamResponse()
 if demo:personnel.diagnostics_sc.demo_data(f.game.debug,time.monotonic())
 personnel.diagnostics_sc.history.update(f,time.monotonic(),(demo,epoch,ok))
 v=f.vehicle.state;i=v.flight.instruments;a=f.actor.vitals;d=f.game.debug
 ship=v.flight.HasField('instruments');pilot=f.actor.HasField('vitals');dash='—'

 g_value=i.g_meter.current if i.HasField('g_meter') and math.isfinite(i.g_meter.current) else None
 txt(930,55,'●  模擬資料  /  DEMO' if demo else '●  實機連線  /  LIVE' if ok else status or '資料中斷',21,gold if not ok else cyan)
 txt(1220,55,time.strftime('%H:%M:%S'),24)
 btn(1350,23,210,'連線設定   ⟩',dialog)
 stroke(40,106,1560,106);stroke(670,106,930,106,col=cyan,b=3)
 motion=f.actor.state.locomotion
 mode='飛行' if ship else '艙外活動' if motion==2 else '乘員' if motion==3 else '人員模式' if motion==1 else '角色' if pilot else '待機'
 t=time.monotonic()
 reason=detect(f,t)
 aboard=f.HasField('vehicle') or f.HasField('turret') or (motion==3 and f.HasField('weapons'))
 if not aboard:manual=0
 combat=aboard and (manual==1 or (manual==0 and bool(reason)))
 if combat:mode='戰鬥'
 walking=pilot and not ship and not combat
 boarding.check(v,mode,walking,ok,t,epoch)
 if ok:tactical(f,t)
 update_pending(v,ok,f)
 warnings(v,a,ship,ok)
 if web:
  if ok and not walking:web.consume(command)
  else:web.consume(lambda *_:None)
  if t-getattr(web,'last_push',0)>=.08:
   sync_tablet(f,ok,walking);web.last_push=t
 t=time.monotonic()
 accent='#ff7055' if latched or combat else '#49f6b4' if walking else cyan
 txt(42,55,'A E T H E R',36,'#60f5b7' if walking else cyan,'w')
 if banner:txt(300,55,banner,18,gold,'w')
 else:txt(325,56,'/   PERSONNEL     05.04' if walking else '/   FLIGHT  SYSTEMS     05.04',17,dim,'w')
 for j,row in enumerate(stops.log.rows):
  yy=677+j*28
  hits.append((*pts(1497,yy-13,1550,yy+13),lambda name=station.visit(row[0]):stops.log.block(name)))
 if stops.log.rows or stops.log.error:hits.append((*pts(1250,840,1550,888),stops.log.clear))
 if walking:
  alerts='  /  '.join(name+'偏低' for k,name in vitals.names.items() if k in latched)
  personnel.render(f,demo,mode,t,txt,stroke,panel,btn,other,mute,voice,note if time.time()<until else alerts or ('模擬資料' if demo else ''))
  c.finish(draw)
  return
 stops.sidebar(f,mode,t,txt,stroke,panel,personnel.diagnostics_sc)
 compact=True
 txt(480,153,'▸ '+mode,19,accent)
 nav=v.master_mode.mode==1
 def gauge(x,y,title,val):
  off=nav and '護盾' in title
  if off:val=None
  color=gold if val!=None and val<.25 else cyan
  txt(x,y,title,18,ice,'w');txt(x+210,y,'關閉' if off else dash if val==None else f'{val:.0%}',23,dim if off else color,'e')
  for k in range(31):stroke(x+k*7,y+30,x+k*7+5,y+30,col=color if val!=None and k<round(val*31) else line,b=9)
 for x,title in [(40,'01   /   船艦系統'),(1190,'02   /   能源管理')]:
  panel(x,126,370,486);txt(x+30,161,title,20,cyan,'w');stroke(x+30,190,x+340,190)
 if walking:
  for j,(k,val) in enumerate([('心率',f'{a.heart_rate:.0f} BPM'),('核心體溫',f'{a.body_temperature.current:.1f} °C' if a.HasField('body_temperature') else dash),('重力',f'{a.gravity:.2f} G'),('犯罪等級',str(f.actor.state.crime_stat))]):
   y=273+j*93;txt(70,y,k,19,dim,'w');txt(380,y,val,25,accent,'e');stroke(70,y+35,380,y+35)
 else:
  for j,(name,val) in enumerate(zip(['船體完整度','護盾總量','氫燃料','量子燃料'],[v.health if v.HasField('health') else None,v.shields.level if v.HasField('shields') else None,i.hydrogen_fuel if ship else None,i.quantum_fuel if i.HasField('quantum_fuel') else None])):gauge(70,266+j*92,name,val)
 remaining=reserve(i)
 tint=dim if remaining is None else '#ff655b' if remaining<.2 else gold if i.boost.engaged else '#60f5b7' if remaining==1 else cyan
 stroke(303,214,303,584,col=line)
 txt(355,232,'後燃器',17,ice)
 txt(355,260,'BOOST',14,tint)
 for seg in range(25):
  yy=535-10*seg
  stroke(331,yy,379,yy,col=tint if remaining is not None and seg<round(25*remaining) else line,b=5)
 stroke(316,490,327,490,col=gold,b=2)
 stroke(383,490,394,490,col=gold,b=2)
 txt(355,571,boost_text(remaining),21,tint)
 if walking:
  for j,(name,g) in enumerate(zip(['生命值','血氧','飽食度','水分'],[a.health,a.oxygen,a.hunger,a.thirst])):gauge(1220,266+j*92,name,ratio(g))
 else:
  bits=powerbits(v)
  txt(1530,161,f'{sum(bits)} / 9 通電' if bits else '無資料',14,gold,'e')
  for j,k in enumerate(['反應爐','引擎','武器','護盾產生器','護盾發射器','冷卻','維生','重力','感測器']):
   x=1205+115*(j%3);y=213+131*(j//3)
   on=bits[j] if bits else None
   color=gold if on else dim
   c.create_polygon(*pts(x,y+9,x+9,y,x+107,y,x+107,y+101,x,y+101),fill='#30251d' if on else '#091827',outline='#946639' if on else line,width=2)
   txt(x+54,y+24,k,15,ice)
   stroke(x+13,y+48,x+94,y+48,col=color if on else line,b=6)
   txt(x+54,y+75,'ON' if on else 'OFF' if bits else dash,22,color)
 dial_scale=.775
 dial_y=397
 txt(800,169,'所在位置  /  '+location_label(location_path(f.actor.state.location)),16,cyan)
 txt(800,139,(('EVA  /  LIFE SUPPORT' if motion==2 else 'BIOMETRIC  /  LINK') if walking else v.name or 'STANDBY')[:32],22)
 dial=True
 def arc(rad,start,length,col,b):
  c.create_arc(*pts(800-rad,460-rad,800+rad,460+rad),start=start,extent=length,outline=col,width=max(1,b*s),style='arc')
 for rad in (170,181,215,252):arc(rad,0,359.99,line,2)
 for j in range(120):
  z=j*math.pi/60
  stroke(*[p for rad in (221,241 if j%5==0 else 230) for p in (800+rad*math.cos(z),460+rad*math.sin(z))],col=cyan if j%5==0 else dim,b=2)
 phase=(t*19)%360
 for j in range(3):
  arc(261,phase+120*j,33,accent,3);arc(267,phase+120*j+30,3,ice,5)
  arc(175,-phase*1.7+120*j,20,gold,3)
 for sign in (-1,1):
  for j in range(6):
   x=800+sign*(286+15*j)
   stroke(x,325,x+sign*10,340,x,355,col=animation_sc.blend(line,accent,animation_sc.trail(t,j)),b=3)
   stroke(x,565,x+sign*10,580,x,595,col=animation_sc.blend(line,accent,animation_sc.trail(t,j)),b=3)
 if latched:
  for phi in (15,105,195,285):arc(273,phi,60,accent,3+2*math.sin(t*5))
 if walking:
  arc(200,0,359.9,line,16)
  arc(200,90,-359.9*min(1,max(0,ratio(a.health) or 0)),accent,13)
  txt(800,367,'HEART RATE',20,accent);txt(800,447,f'{a.heart_rate:.0f}',96);txt(800,508,'BPM',19,dim)
  beat=(t*a.heart_rate/60)%1
  arc(139+beat*14,0,359,accent if beat<.21 else line,2)
  txt(800,555,'生命值  '+(f'{ratio(a.health):.0%}' if a.health.max else dash),19,accent)
 else:
  faces=[] if nav else v.shields.faces
  if len(faces)==1:
   arc(200,0,359.99,line,16)
   arc(200,90,-359.99*faces[0],cyan if faces[0]>=.25 else gold,12)
  for j,angle in enumerate([] if len(faces)==1 else [90,270,180,0]):
   value=faces[j] if j<len(faces) else None
   arc(200,angle-40,80,'#10384b',16)
   if value!=None:arc(200,angle-40,80*value,cyan if value>.25 else gold,12)
   x,y=[(800,227),(800,693),(515,460),(1085,460)][j]
   if j>=2:txt(x,y,f'{value:.0%}' if value!=None else dash,22,cyan)
  for j in range(12):arc(159,j*30+3,23,'#18748a',3)
  if combat:
   items=f.weapons.weapons
   ready=sum(item.ready_to_fire for item in items)
   txt(800,333,f'可發射 {ready}/{len(items)}' if items else '可發射 —',17,accent)
   for x,k,name in [(689,1,'熱誘彈'),(911,2,'干擾彈')]:
    count=ammo(f.weapons,k)
    txt(x,391,name,15,ice)
    txt(x,416,str(count) if count is not None else dash,21,gold if count is not None and count<=5 else cyan)
   # Project the vertices of the fuselage and swept wings with a slow roll.
   angle=.34*math.sin(t*.82)
   def vertex(x,y,z):
    X=x*math.cos(angle)-z*math.sin(angle);Z=x*math.sin(angle)+z*math.cos(angle)
    k=480/(480-Z)
    return 800+X*k*.78,409+(y*.63-Z*.24)*k
   for sign in (-1,1):
    nodes=[vertex(sign*x,y,z) for x,y,z in [(0,-90,0),(18,-24,3),(22,51,2),(0,72,0),(0,-23,25),(0,41,21),(102,48,0),(90,62,0),(47,44,7),(36,76,1),(32,-2,3)]]
    for a1,b1 in [(0,1),(1,2),(2,3),(0,4),(4,5),(5,3),(1,4),(2,5),(1,6),(6,7),(7,8),(8,2),(8,9),(9,2),(10,8),(10,1),(10,6),(8,6)]:
     stroke(*nodes[a1],*nodes[b1],col=ice if a1 in (0,1,8) else cyan,b=1.6)
   scan=409-50*math.cos(t*1.36)
   stroke(718,scan,882,scan,col='#24718c')
   def digits(center,value,color):
    masks=(63,6,91,79,102,109,125,7,127,111)
    step=min(30,108/len(value))
    for pos,ch in enumerate(value):
     mask=masks[int(ch)] if ch.isdigit() else 64
     x=center+(pos-len(value)/2)*step+3
     for n,(x1,y1,x2,y2) in enumerate(((2,0,18,0),(20,2,20,17),(20,21,20,36),(2,38,18,38),(0,21,0,36),(0,2,0,17),(2,19,18,19))):
      stroke(x+x1*(step-6)/20,494+y1*1.15,x+x2*(step-6)/20,494+y2*1.15,col=color if mask&(1<<n) else '#0c2533',b=3.4)
   txt(740,478,'速度  m/s',16,ice)
   txt(860,478,'船體  %',16,ice)
   stroke(800,470,800,542,col=line,b=2)
   digits(740,str(round(abs(i.speed))) if ship and math.isfinite(i.speed) else '-',cyan)
   hp=v.health if v.HasField('health') else None
   hp_color=dim if hp is None else '#ff7055' if hp<.2 else gold if hp<.5 else ice
   digits(860,str(round(hp*100)) if hp is not None else '-',hp_color)
  else:
   txt(800,365,['—','NAV','SCM','STEALTH'][v.master_mode.mode] if v.master_mode.mode<4 else dash,27,gold)
   txt(800,450,f'{i.speed:.0f}' if ship else dash,106)
   txt(800,524,'VELOCITY   /   m/s',19,cyan)
  txt(800,567,'護盾關閉' if nav else f'全向 {faces[0]:.0%}' if len(faces)==1 else '前 '+(f'{faces[0]:.0%}' if faces else dash)+'    後 '+(f'{faces[1]:.0%}' if len(faces)>1 else dash),17,dim)
 dial=False
 panel(40,638,370,111);panel(1190,638,370,111)
 txt(70,672,'目前模式  /  MODE' if walking else '起落架  /  GEAR',17,dim,'w');txt(70,714,mode if walking else {1:'收起',2:'放下中',3:'已放下',4:'收起中'}.get(v.flight.state.gear,dash),23,ice,'w')
 txt(1220,672,'帳戶餘額  /  aUEC',17,dim,'w');txt(1220,714,f'{f.actor.state.uec_balance:,}' if f.actor.HasField('state') else dash,28,ice,'w')
 panel(430,623,238,126)
 txt(549,652,'飛行過載  /  G-FORCE',16,dim)
 txt(549,703,f'{g_value:.1f} G' if g_value is not None else dash,46,'#ff4545' if g_value is not None and abs(g_value)>=7 else cyan)
 panel(686,623,484,126)
 task,gain,_=personnel.record.state if ok and f.actor.HasField('state') else (None,None,0)
 if demo:
  example=api.TelemetryStreamResponse()
  personnel.mock(example)
  task,gain=example.actor.state.tracked_contract.details,78400
 def short(text,limit):
  text=' '.join(text.split())
  count=0
  for pos,ch in enumerate(text):
   count+=1 if ch.isascii() else 2
   if count>limit:return text[:pos]+'…'
  return text
 if task is not None:
  txt(706,641,short(task.title,30) or '追蹤任務',18,cyan,'w')
  if task.objectives_total:txt(1148,641,f'{task.objectives_completed} / {task.objectives_total}',17,ice,'e')
  txt(706,669,short(task.current_objective.text,40) or '等待目標更新',16,ice,'w')
  txt(706,695,short(task.giver_name,24) or '委託人未知',15,dim,'w')
  remain=math.ceil(task.ends_at_unix_ms/1000-time.time()) if task.HasField('ends_at_unix_ms') else None
  txt(1148,695,personnel.clock(remain) if remain is not None else '無時限',17,gold if remain is not None and remain<300 else dim,'e')
 else:
  txt(706,642,'追蹤任務',18,cyan,'w')
  txt(706,677,'等待任務資料' if f.actor.state.HasField('tracked_contract') else '目前沒有追蹤任務',16,dim,'w')
 stroke(706,710,1148,710)
 txt(706,729,'今日淨收益  /  aUEC',16,ice,'w')
 txt(1148,729,f'{gain:+,}' if gain is not None else dash,20,'#ff7966' if gain is not None and gain<0 else '#60f5b7','e')
 keys=list(button_data(f,ok))
 for pos,j in enumerate(order):
  title,state,key,on=keys[j]
  first=pos<6
  width=186 if first else 225
  x=40+(pos*199 if first else (pos-6)*239);y=762 if first else 834
  color='#63ffac' if on else dim
  panel(x,y,width,62,'#103f35' if on else '#092534' if key else '#081b27')
  stroke(x+19,y+13,x+19,y+49,col=color if on else line,b=5)
  txt(x+39,y+19,title,20,color,'w')
  txt(x+33,y+44,state,14 if len(state)>8 else 16,gold if j in pending else color if key or demo or on else '#75909d','w')
  if key:hits.append((*pts(x,y,x+width,y+62),lambda idx=j,token=key:command(idx,token)))
 btn(1236,762,324,'畫面  /  '+['自動','固定戰鬥','固定飛行'][manual],cycle)
 btn(1236,834,324,'中文語音  '+('ON' if voice else 'OFF'),mute)
 labels={**{k:n+'偏低' for k,n in vitals.names.items()},'hull':'船體受損','shield':'護盾過低','fuel':'燃料不足'}
 labels.update(extra)
 alerts=[labels[k] for k in list(extra)+['oxygen','health','shield','hull','fuel'] if k in latched]
 compact=False
 if demo:
  panel(40,905,170,48,'#0b3042');txt(125,929,'切換預覽',17,cyan)
  hits.append((*pts(40,905,210,953),other))
 txt(228 if demo else 40,930,'BPM  '+(f'{a.heart_rate:.0f}' if pilot else dash),17,vitals.pulse_color(a.heart_rate) or dim,'w')
 txt(1560,930,'護盾關閉' if nav else 'SHIELD   /   '+(f'{v.shields.level:.0%}' if v.HasField('shields') else dash),17,dim,'e')
 if alerts or reason:
  txt(800,931,'  /  '.join(alerts[:3]) if alerts else reason,18,accent)
 else:txt(800,932,note[:44] if time.time()<until else '模擬預覽   ·   點右上角「連線設定」接收實機資料' if demo else 'LOCAL   /   127.0.0.1 : 2942     •     POWER  /  SYSTEM STATUS',17,gold if demo or time.time()<until else dim)
 c.finish(draw)
def click(e):
 for x,y,X,Y,fn in hits:
  if x<=e.x<=X and y<=e.y<=Y:fn();break
c.bind('<ButtonRelease-1>',click)
import tablet
if '--desktop' not in sys.argv and '--test' not in sys.argv:
 try:
  web=tablet.Panel(clear_stops=stops.log.clear,block_stop=stops.log.block)
  banner=web.url+'   /   配對碼  '+web.pin
 except OSError:banner='平板服務未啟動 · 請檢查區域網路及 8080 埠'
endpoint='127.0.0.1:2942'
if '--test' in sys.argv:
 import traceback
 def report(*args):
  with open(os.path.join(os.path.dirname(sys.executable),'selftest.log'),'w',encoding='utf-8') as out:traceback.print_exception(*args,file=out)
  os._exit(2)
 sys.excepthook=report
 r.report_callback_exception=report
 from concurrent.futures import ThreadPoolExecutor
 import wave
 from pathlib import Path
 import tempfile
 scratch=tempfile.TemporaryDirectory()
 stops.log=stops.Log(Path(scratch.name)/"stops.json")
 voice=False
 import http.client,json
 web=tablet.Panel('127.0.0.1',0)
 def request(route,data,token='',code=200):
  h=http.client.HTTPConnection(*web.server.server_address,timeout=3)
  h.request('POST',route,json.dumps(data),{'Origin':web.url,'Content-Type':'application/json','X-Session':token})
  res=h.getresponse();assert res.status==code,res.status
  return json.loads(res.read())
 h=http.client.HTTPConnection(*web.server.server_address,timeout=3)
 h.request('GET','/')
 assert b'requestAnimationFrame(animate)' in h.getresponse().read()
 request('/state',{},code=401)
 token=request('/pair',{'pin':web.pin})['token']
 for wav in Path(__file__).with_name('voice').glob('*.wav'):
  with wave.open(str(wav)) as w:assert w.getnframes()>100
 class DemoServer(rpc.GameTelemetryServiceServicer):
  def ListTriggerableActions(self,q,ctx):return api.ListTriggerableActionsResponse()
  def TelemetryStream(self,q,ctx):
   while ctx.is_active():
    test_frame=sample();test_frame.actor.state.player_name=''
    if preview==1:test_frame.vehicle.state.flight.instruments.g_meter.current=8.5
    yield test_frame
    time.sleep(.06)
 server=grpc.server(ThreadPoolExecutor(3))
 rpc.add_GameTelemetryServiceServicer_to_server(DemoServer(),server)
 port=server.add_insecure_port('127.0.0.1:0')
 endpoint=f'127.0.0.1:{port}'
 server.start()
 demo=False
 run(stream,'demo',epoch)
 for preview,expected in enumerate(['飛行','戰鬥','人員模式']):
  for _ in range(8):
   r.update();time.sleep(.05)
  assert live(),status
  web.last_push=0;draw();assert mode==expected,mode
  if preview==1:
   assert any(c.itemcget(obj,'text')=='8.5 G' and c.itemcget(obj,'fill')=='#ff4545' for obj in c.find_all() if c.type(obj)=='text')
  info=request('/state',{},token)
  assert 'server' in info['hud'] and 'mission' in info['hud']
  assert bool(info['hud']['station'])==(preview!=2)
  if preview==1:assert info['hud']['g']==8.5 and info['hud']['ready']=='3/5'
  if preview==2:assert len(info['hud']['env'])==6
  assert info['mode']==expected and len(info['buttons'])==11 and info['order']==list(order) and [b[0] for b in info['buttons']]==titles
  request('/control',{'index':0,'id':info['id']},token,409)
 dialog();r.update();r.popup.destroy()
 epoch+=1
 server.stop(0)
 r.destroy()
else:
 r.after(100,draw)
 r.mainloop()


if web:web.close()
