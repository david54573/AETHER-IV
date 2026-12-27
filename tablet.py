import socket,ipaddress,json,time,secrets,threading,queue
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

def lan_ip():
 import ctypes,struct
 size=ctypes.c_ulong()
 table=ctypes.windll.iphlpapi.GetIpAddrTable
 table(None,ctypes.byref(size),False)
 buf=ctypes.create_string_buffer(size.value)
 if table(buf,ctypes.byref(size),False):raise OSError('IPv4 unavailable')
 interfaces=dict(socket.if_nameindex())
 candidates=[]
 for n in range(struct.unpack_from('<I',buf)[0]):
  raw,index=struct.unpack_from('<4sI',buf,4+24*n)
  addr=ipaddress.IPv4Address(raw)
  if not any(addr in ipaddress.ip_network(c) for c in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')):continue
  adapter=interfaces.get(index,'')
  candidates.append((not adapter.startswith('wireless_'),not str(addr).startswith('192.168.'),str(addr)))
 if not candidates:raise OSError('No LAN address')
 return min(candidates)[2]

class Panel:
 def __init__(self,host=None,port=8080,clear_stops=None,block_stop=None):
  self.block_stop=block_stop
  self.clear_stops=clear_stops
  if host is None:host=lan_ip()
  self.pin=f'{secrets.randbelow(100000000):08}'
  self.sessions={}
  self.fail=[]
  self.lock=threading.Lock()
  self.mail=queue.Queue(1)
  self.snapshot=None
  self.revision=None
  self.html=Path(__file__).with_name('tablet.html')
  self.server=ThreadingHTTPServer((host,port),Handler)
  self.server.panel=self
  self.url='http://%s:%s'%self.server.server_address
  threading.Thread(target=self.server.serve_forever,daemon=True).start()
 def close(self):
  self.server.shutdown();self.server.server_close()
 def publish(self,data,keys):
  now=time.monotonic()
  with self.lock:
   if self.revision!=keys or not self.snapshot or now-self.snapshot[0]>2:
    self.nonce=secrets.token_hex(12)
    self.revision=keys
   self.snapshot=(now,dict(data,id=self.nonce))
 def consume(self,callback):
  try:when,idx,key=self.mail.get_nowait()
  except queue.Empty:return
  if time.monotonic()-when<1:callback(idx,key)
 def handle(self,route,obj,token,addr):
  now=time.monotonic()
  with self.lock:
   if route=='/pair':
    self.fail=[t for t in self.fail if now-t<60]
    if len(self.fail)>=8:return 429,{}
    code=obj.get('pin')
    if not isinstance(code,str) or not code.isascii() or not secrets.compare_digest(code,self.pin):
     self.fail.append(now);return 403,{}
    key=secrets.token_urlsafe(32)
    # Limit stale pairings when a tablet changes address repeatedly.
    if addr not in self.sessions and len(self.sessions)>=64:
     self.sessions.pop(next(iter(self.sessions)))
    self.sessions[addr]=key
    return 200,dict(token=key)
   if not token or token!=self.sessions.get(addr):return 401,{}
   if not self.snapshot or now-self.snapshot[0]>2:return 503,{}
   info=self.snapshot[1]
   if route=='/state':return 200,info
   if route=='/block-stop' and self.block_stop:
    place=obj.get('place');hide=obj.get('hide')
    if obj.get('id')!=self.nonce:return 409,{}
    if not isinstance(place,str) or type(hide)!=bool:return 400,{}
    return (200,{}) if self.block_stop(place,hide) else (409,{})
   if route=='/clear-stops' and self.clear_stops:
    if obj.get('id')!=self.nonce:return 409,{}
    if not self.clear_stops():return 500,{}
    info['hud']['stops']=[]
    return 200,{}
   if route!='/control':return 404,{}
   idx=obj.get('index')
   if type(idx)!=int or not 0<=idx<11:return 400,{}
   if not self.revision or obj.get('id')!=self.nonce or not self.revision[idx] or self.mail.full():return 409,{}
   self.mail.put_nowait((now,idx,self.revision[idx]))
   self.revision=None
   return 202,{}

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def setup(self):
  super().setup();self.connection.settimeout(4)
 def reply(self,status,obj):
  html=isinstance(obj,bytes)
  body=obj if html else json.dumps(obj).encode()
  self.send_response(status)
  self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json')
  self.send_header('Content-Length',str(len(body)))
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Frame-Options','DENY')
  self.send_header('Referrer-Policy','no-referrer')
  self.send_header('Content-Security-Policy',"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
  self.end_headers()
  try:self.wfile.write(body)
  except OSError:pass
 def do_GET(self):
  panel=self.server.panel
  if self.path=='/' and 'http://'+self.headers.get('Host','')==panel.url:return self.reply(200,panel.html.read_bytes())
  self.reply(404,{})
 def do_POST(self):
  panel=self.server.panel
  addr=self.client_address[0]
  if (not ipaddress.ip_address(addr).is_private or self.headers.get('Origin')!=panel.url or 'http://'+self.headers.get('Host','')!=panel.url or self.headers.get('Content-Type')!='application/json'):return self.reply(403,{})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=512:raise ValueError
   obj=json.loads(self.rfile.read(n))
   if type(obj)!=dict:raise ValueError
  except (ValueError,OSError,RecursionError):return self.reply(400,{})
  self.reply(*panel.handle(self.path,obj,self.headers.get('X-Session'),addr))
