from collections import deque
import math

class History:
    def __init__(self):
        self.samples=deque(maxlen=61)
        self.key=None

    def update(self,f,t,session):
        d=f.game.debug
        key=(session,d.shard_id or d.shard_name)
        if key!=self.key or (self.samples and t-self.samples[-1][0]>3):
            self.samples.clear()
            self.key=key
        if not self.samples or int(t)>int(self.samples[-1][0]):
            self.samples.append((t,d.server.fps if d.HasField('server') else None,
                                 d.network.ping_ms if d.HasField('network') else None))
        while self.samples and self.samples[0][0]<t-60:
            self.samples.popleft()

history=History()

def demo_data(d,t):
    t=int(t)
    d.shard_name='ASIA  /  DEMO'
    d.shard_id='DEMO-LOCAL'
    d.server.fps=26+3*math.sin(t*.52)
    d.server.min_frame_time_ms=30.1
    d.server.max_frame_time_ms=54.6
    d.server.hitch_count=2
    d.network.ping_ms=43+6*math.sin(t*.74)
    d.network.bits_per_second_in=1820000
    d.network.bits_per_second_out=360000

def render(f,t,txt,stroke,panel):
    mint='#60f5b7';ice='#ddfff5';soft='#88b6be';amber='#ffc572';grid='#154453'
    x=1258;end=1542
    d=f.game.debug
    server=d.HasField('server');net=d.HasField('network')
    a=d.server;n=d.network
    panel(1240,126,320,770,'#061f27')
    txt(x,161,'03   /   伺服器與網路',22,mint,'w')
    stroke(x,190,end,190,col=grid)
    if not f.game.HasField('debug'):
        txt(1400,255,'請在遊戲設定開啟',18,soft)
        txt(1400,295,'Game Telemetry Debug Info',17,amber)
        return
    def trim(v,limit):
        return v if len(v)<=limit else v[:limit//2]+'…'+v[-limit//2:]
    txt(x,218,'分流',17,soft,'w')
    txt(end,218,trim(d.shard_name,18) or '—',19,ice,'e')
    txt(x,249,'ID',15,soft,'w')
    txt(end,249,trim(d.shard_id,26) or '—',15,soft,'e')
    for xx,label,val,col in [(x,'伺服器 FPS',f'{a.fps:.1f}' if server else '—',mint),(1414,'電腦 FPS',f'{d.fps:.0f}',ice)]:
        txt(xx,294,label,17,soft,'w');txt(xx,337,val,38,col,'w')
    def graph(y,index,color):
        values=[row[index] for row in history.samples if row[index] is not None]
        top=max([1]+values)*1.1
        for j in range(3):stroke(x,y+j*32,end,y+j*32,col=grid)
        prev=None
        for row in history.samples:
            value=row[index]
            if value is None:
                prev=None
                continue
            pos=(end-(end-x)*min(60,max(0,int(t)-int(row[0])))/60,y+64-64*value/top)
            if prev and pos[0]-prev[0]<14:stroke(*prev,*pos,col=color,b=2)
            prev=pos
        if prev:stroke(prev[0]-2,prev[1],prev[0]+2,prev[1],col=color,b=5)
        txt(x,y+83,'−60 s',14,soft,'w');txt(end,y+83,'現在',14,soft,'e')
    graph(374,1,mint)
    txt(x,507,'連線延遲   /   PING',18,ice,'w')
    txt(end,507,f'{n.ping_ms:.0f} ms' if net else '—',24,amber,'e')
    graph(534,2,amber)
    metrics=[('封包遺失率',f'{n.packet_loss_percent:.2f} %' if net else '—'),
             ('下載',f'{n.bits_per_second_in/1e6:.2f} Mbps' if net else '—'),
             ('上傳',f'{n.bits_per_second_out/1e6:.2f} Mbps' if net else '—'),
             ('最短 / 最長幀時間',f'{a.min_frame_time_ms:.1f} / {a.max_frame_time_ms:.1f} ms' if server else '—'),
             ('伺服器卡頓次數',str(a.hitch_count) if server else '—')]
    for j,(label,value) in enumerate(metrics):
        yy=661+j*48
        stroke(x,yy-23,end,yy-23,col=grid)
        txt(x,yy,label,16,soft,'w');txt(end,yy,value,15 if len(value)>15 else 17,ice,'e')

