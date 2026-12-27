import math,re
from functools import lru_cache
# Community references, approximate only:
# https://www.reddit.com/r/starcitizen/comments/1vukmwm/
# https://www.reddit.com/r/starcitizen/comments/1tlopmr/
pyro=('Ruin Station','Checkmate','Gaslight','Megumi','Orbituary','Nyx Gateway','Stanton Gateway')
other=('Everus Harbor','Port Tressler','Baijini Point','Seraphim Station','Grim HEX','Port Olisar','Dudley & Daughters','Endgame','Patch City',"Rat's Nest","Rod's Fuel 'N Supplies",'Starlight Service Station')
def key(s):return re.sub(r'[^a-z0-9一-鿿]','',s.casefold())
names={key(n):n for n in pyro+other}
names.update({s:'Ruin Station' for s in ('廢墟空間站','废墟空间站','廢墟太空站','廢墟站','ruinstation')})
star='Starlight Service Station'
names.update(dict.fromkeys(('星光服務站','星光服务站'),star))
# Local Traditional Chinese display labels. Keep telemetry identifiers unchanged.
labels=dict(zip(pyro+other,(
 '廢墟空間站','將死站','煤氣燈站','惠站','軌道墓站','尼克斯跳躍點','斯坦頓跳躍點',
 '艾弗勒斯港','特雷斯勒港','白金尼角','熾天使站','格林六角站','奧利薩港','達德利父女站','終局站','補丁城','鼠巢站','羅德燃料補給站','星光服務站'),strict=True))
labels.update({'Stanton':'斯坦頓','Pyro':'派羅','Nyx':'尼克斯','Bloom':'盛放星','Terminus':'終點星','Monox':'莫諾克斯','Pyro I':'派羅一號星','Pyro V':'派羅五號星','Pyro IV':'派羅四號星','Hurston':'赫斯頓','Lorville':'洛維爾','microTech':'微科星','New Babbage':'新巴貝奇','ArcCorp':'弧光星','Area18':'十八區','Crusader':'十字軍星','Orison':'奧里森','Daymar':'戴瑪','Yela':'耶拉','Cellin':'賽林','Lyria':'莉莉亞','Wala':'瓦拉','Aberdeen':'阿伯丁','Arial':'艾瑞爾','Magda':'瑪格達','Ita':'伊塔','Calliope':'卡利俄佩','Clio':'克莉奧','Euterpe':'歐忒耳佩'})
names.update({key(labels[n]):n for n in pyro+other})
names['补丁城']='Patch City'
labels.update(dict(zip(pyro,('廢墟空間站','死局','煤氣','恩惠','軌道訃聞','尼克斯星門','斯坦頓星門'))))
for n,alias in zip(pyro[:5],('废墟','死局','煤气','恩惠','轨道讣闻')):
 for base in (labels[n].removesuffix('空間站'),alias):
  for suffix in ('','站','空間站','空间站','太空站'):
   names[base+suffix]=n
 names[key(n+' Station')]=n
for n,alias in zip(pyro[5:],('尼克斯星门','斯坦顿星门')):
 names[labels[n]]=names[alias]=n
def gateway(s):
 return bool(re.search(r'(?:\bgateway|星門|星门)(?:空間站|空间站|太空站)?$',s.strip(),re.I))
zh={key(n):z for n,z in labels.items()}
def local(s):
 parts=[p.strip() for p in re.split(r'[()（）]',s) if p.strip()]
 for p in parts:
  if re.search('[一-鿿]',p):return labels[names[key(p)]] if key(p) in names else p
 for p in parts:
  if key(p) in zh:return zh[key(p)]
  if key(p) in names:return labels[names[key(p)]]
 return next((p for p in parts if re.search('[一-鿿]',p)),s)
def visit(s):
 return ' / '.join(local(p) for p in s.split(' / '))
def identify(loc):
 in_pyro=any(key(part) in ('pyro','pyrosystem','pyrostarsystem','派羅','派罗','派羅星系','派罗星系') for obj in loc.hierarchy for value in (obj.display_name,obj.id) for part in re.split(r'[()（）]',value))
 for item in reversed(loc.hierarchy):
  for s in (item.display_name,item.id):
   for part in re.split(r'[()（）]',s):
    k=key(part)
    if k in names:return names[k]
   if in_pyro:
    for part in re.split(r'[()（）]',s):
     if gateway(part):return part.strip()
   k=key(s)
   if 'ruinstation' in k or '廢墟空間站' in k or '废墟空间站' in k:return 'Ruin Station'
   if re.search(r'\bstation$|(?:空間站|空间站|太空站)$',s.strip(),re.I):return s.strip()[:22]
 return ''

@lru_cache(32)
def chart(name):
 out=[]
 cyan='#4ae7fc';green='#60f5b7';gold='#ffbd69';dim='#90b8c9';line='#195063'
 def label(y,s,size=17,color=dim):out.append(['t',160,y,s,size,color])
 def path(color,width,*pts):out.append(['l',color,width,*pts])
 def arc(r,a,b,color,w):
  pts=[]
  for i in range(25):
   t=math.radians(a+(b-a)*i/24)
   pts.extend((round(160+r*math.cos(t)),round(321+r*math.sin(t))))
  path(color,w,*pts)
 known=name in pyro or gateway(name)
 label(36,'03   /   空間站導航',22,green)
 path(line,1,22,66,298,66)
 # https://www.citadelsc.com/en/map/starlight-service-station
 if name==star:
  label(102,'星光服務站',24,cyan)
  label(138,name,16)
  label(177,'PYRO   /   BLOOM L1',16,gold)
  path(line,2,46,243,46,458)
  for y,title,detail in [(243,'飛船機庫','最大 L 級'),(349,'停機坪','XS  /  S  /  M  /  L  /  XL'),(455,'站內服務','加油  /  維修  /  診所')]:
   path(cyan,2,46,y-10,56,y,46,y+10,36,y,46,y-10)
   path(line,2,56,y,85,y)
   label(y-9,title,20,green)
   label(y+27,detail,16)
  path(line,1,22,522,298,522)
  label(563,'外部貨梯',19,gold)
  label(599,'尚未確認是否對外開放')
  label(647,'外部停機坪',19,cyan)
  label(682,'方位未確認，請依站外標誌')
  label(738,'設施索引  /  非實際方位',15)
  return out
 title=local(name)
 label(104,title,min(23,260//max(1,sum(1 if c.isascii() else 2 for c in title))),cyan)
 label(139,name if title!=name else '空間站  /  LOCAL',16)
 for i in range(4):
  a=i*90
  arc(121,a+3,a+87,line,2)
  arc(107,a+5,a+85,gold if known else line,6)
  arc(94,a+5,a+85,cyan,2)
  arc(44,a+7,a+83,line,7)
 for i in range(12):
  t=i*math.pi/6
  def pt(r):return round(160+r*math.cos(t)),round(321+r*math.sin(t))
  path(line,2,*pt(49 if i%3==0 else 111),*pt(119))
 label(321,'HUB',19,cyan)
 label(476,'環帶外緣  /  貨梯搜尋區' if known else '站區示意  /  尚無圖資',18,gold)
 path(line,1,22,508,298,508)
 label(544,'設有外部貨櫃' if known else '01    外部貨梯',19,green if known else dim)
 label(580,'沿環帶外緣尋找貨櫃平台' if known else '設施位置待確認',17,dim)
 label(636,'02    外部停機坪',20,cyan)
 label(672,'位置待確認，請依站外標誌')
 path(line,1,22,710,298,710)
 label(739,'社群示意圖  /  無即時定位',15)
 return out
def render(name,t,txt,stroke,panel):
 panel(1240,126,320,770,'#061f27')
 for op in chart(name):
  if op[0]=='t':txt(1240+op[1],126+op[2],*op[3:])
  else:stroke(*(v+(1240 if i%2==0 else 126) for i,v in enumerate(op[3:])),col=op[1],b=op[2])
 y=340+int(t*55%215)
 stroke(1290,y,1510,y,col='#267489')
