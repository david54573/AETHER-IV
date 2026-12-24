import tkinter as tk
import math,time,ctypes,atexit
# Keep short Tk frame timers accurate on Windows.
if ctypes.windll.winmm.timeBeginPeriod(1)==0:
    atexit.register(ctypes.windll.winmm.timeEndPeriod,1)

class Display(tk.Canvas):
    """Reuse the previous frame's drawing items in their original stacking order."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.items=[]
        self.cursor=0
        self.timer=None
        self.start=0
        self.phase=0
        self.previous=None
    def begin(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer=None
        self.start=time.perf_counter()
        self.cursor=0
    def finish(self,callback):
        self.trim()
        delay=max(3,round(1000*(1/60-(time.perf_counter()-self.start)))) if self.winfo_viewable() else 300
        def next_frame():
            self.timer=None
            callback()
        self.timer=self.after(delay,next_frame)
    def trim(self):
        if self.cursor<len(self.items):
            self.delete(*(item[0] for item in self.items[self.cursor:]))
            del self.items[self.cursor:]
    def item(self,kind,coords,opts):
        i=self.cursor
        if i<len(self.items) and self.items[i][1]!=kind:self.trim()
        if i==len(self.items):
            ident=self._create(kind,coords,opts)
            self.items.append((ident,kind,coords,opts))
        else:
            ident,_,old,styles=self.items[i]
            if coords!=old:self.coords(ident,*coords)
            if styles!=opts:self.itemconfigure(ident,**{k:v for k,v in opts.items() if styles.get(k)!=v})
            self.items[i]=(ident,kind,coords,opts)
        self.cursor+=1
        return ident
    def create_text(self,*args,**kw):return self.item('text',args,kw)
    def create_line(self,*args,**kw):return self.item('line',args,kw)
    def create_polygon(self,*args,**kw):return self.item('polygon',args,kw)
    def create_arc(self,*args,**kw):return self.item('arc',args,kw)

def trail(t,j):
    pos=(t*5-j)%6
    k=math.exp(-min(pos,6-pos)**2*1.65)
    return k

def blend(start,end,k):
    return '#'+''.join(f'{round(a+(b-a)*k):02x}' for a,b in zip(bytes.fromhex(start[1:]),bytes.fromhex(end[1:])))

