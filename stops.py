import sys
import json,re,time,threading
from pathlib import Path
import station

SYSTEMS={'pyro','stanton','nyx','派羅','派罗','斯坦頓','斯坦顿','尼克斯','派洛','派若'}
REGIONS=SYSTEMS | {'端點星','端点星','終點星','终点星','terminus','pyrovi','pyro6'}
def region_only(name):
 parts=[station.key(v) for v in re.split(r'[()（）]',name) if station.key(v)]
 return bool(parts) and all(v in REGIONS or v.endswith(('星系','starsystem')) or (v.endswith('system') and v[:-6] in SYSTEMS) for v in parts)

def clean(name):
 return ' / '.join(v.strip() for v in name.split(' / ') if v.strip() and not region_only(v))

def destination(loc):
 site=station.identify(loc)
 if site:
  return {'Starlight Service Station':'星光服務站','Ruin Station':'廢墟空間站'}.get(site,site)
 parts=[]
 for n in loc.hierarchy:
  name=(n.display_name or n.id).strip()
  if re.search('[一-鿿]',name):name=re.split(r'[（(]',name)[0].strip() or name
  if name and not region_only(name) and name not in parts:parts.append(name)
 return ' / '.join(parts[:2])[:100]

class Log:
 def __init__(self,path):
  self.lock=threading.Lock();self.blocked=[]
  self.path=Path(path); self.rows=[];self.active='';self.away=None;self.error=False
  try:
   data=json.loads(self.path.read_text(encoding='utf8'))
   self.blocked=[v for v in data.get('blocked',[]) if isinstance(v,str)]
   for row in data['rows']:
    if isinstance(row,list) and len(row) in (2,3) and all(isinstance(x,str) for x in row[:2]):
     name=clean(row[0])
     if name and station.visit(name) not in self.blocked:self.rows.append([name,row[1],len(row)==2 or row[2] is True])
     if len(self.rows)==6:break
   self.active=clean(data.get('active',''))
  except (OSError,ValueError,TypeError,KeyError):pass
 def save(self):
  try:
   tmp=self.path.with_suffix('.tmp')
   tmp.write_text(json.dumps(dict(rows=self.rows,active=self.active,blocked=self.blocked),ensure_ascii=False),encoding='utf8')
   tmp.replace(self.path);self.error=False
  except OSError:self.error=True
 def block(self,place,hide=True):
  with self.lock:
   if hide:
    if not any(station.visit(row[0])==place for row in self.rows):return False
    self.blocked=sorted(self.blocked+[place])
    self.rows=[row for row in self.rows if station.visit(row[0])!=place]
   else:
    if place not in self.blocked:return False
    self.blocked=[n for n in self.blocked if n!=place]
    if station.visit(self.active)==place:self.active=''
   self.save()
   return not self.error
 def clear(self):
  with self.lock:
   self.rows=[]
   self.save()
   return not self.error
 def update(self,f,now):
  with self.lock:self._update(f,now)
 def _update(self,f,now):
  v=f.vehicle.state
  if v.type not in (0,1) or not (v.flight.HasField('state') or v.flight.HasField('instruments')):
   self.away=None;return
  loc=f.actor.state.location
  name=destination(loc)
  if not name:
   if not loc.hierarchy:self.away=None;return
   if self.away is None:self.away=now
   if self.active and now-self.away>=3:
    self.active='';self.save()
   return
  self.away=None
  if station.visit(name) in self.blocked:
   if self.active!=name:self.active=name;self.save()
   return
  landed=v.flight.HasField('state') and v.flight.state.is_landed
  if self.active==name and not self.rows:return
  if self.active==name and self.rows and self.rows[0][0]==name:
   if landed and not self.rows[0][2]:
    self.rows=[[name,self.rows[0][1],True]]+self.rows[1:]
    self.save()
   return
  self.active=name
  self.rows=[[name,time.strftime('%m/%d %H:%M'),landed]]+self.rows[:5]
  self.save()

log=Log(Path(sys.executable if getattr(sys,"frozen",False) else __file__).with_name('stops.json'))

def navigation_site(loc,mode):
 return station.identify(loc) if mode in ('飛行','戰鬥') else ''

def sidebar(f,mode,t,txt,stroke,panel,diagnostics):
 site=navigation_site(f.actor.state.location,mode)
 def y(v):return 126+(v-126)*.63
 def label(x,v,s,n=18,*a,**kw):txt(x,y(v),s,max(14,int(n*.89)),*a,**kw)
 def line(*p,**kw):stroke(*(y(v) if i%2 else v for i,v in enumerate(p)),**kw)
 def box(x,v,w,h,*a):panel(x,y(v),w,h*.63,*a)
 if site:station.render(site,t,label,line,box)
 else:diagnostics.render(f,t,label,line,box)
 panel(1240,620,320,276,'#061f27')
 txt(1256,641,'04   /   最近到訪',19,'#60f5b7','w')
 txt(1544,641,'未存檔' if log.error else '綠框＝已降落',14,'#ffbd69' if log.error else '#90b8c9','e')
 stroke(1256,660,1544,660,col='#195063')
 if not log.rows:txt(1400,750,'等待到訪地點',17,'#90b8c9')
 panel(1250,840,300,48,'#0b3042')
 txt(1400,864,'清空',19,'#49e6fc' if log.rows or log.error else '#668896')
 for j,(place,stamp,landed) in enumerate(log.rows):
  yy=677+j*28
  if landed:
   stroke(1250,yy-12,1550,yy-12,1550,yy+12,1250,yy+12,1250,yy-12,col='#60f5b7',b=2)
  place=station.visit(place)
  size=0
  for i,ch in enumerate(place):
   size+=1 if ch.isascii() else 2
   if size>14:place=place[:i-1]+'…';break
  txt(1256,yy,place,16,'#60f5b7' if landed else '#ddfff5','w')
  txt(1490,yy,stamp,14,'#90b8c9','e')
  stroke(1497,yy-10,1497,yy+10,col='#28546a')
  txt(1524,yy,'屏蔽',15,'#ffbd69')
