"""Halo, a Windows audio-reactive display rim."""
import json,os,sys,time,math,re
from pathlib import Path
import tkinter as tk
from tkinter import colorchooser,messagebox
from PIL import ImageTk
from art import BG,palettes,sliders,modes,rgb
from player import W,H,panel
import transport
if sys.platform=='win32':
    import native

settings=Path(os.getenv('LOCALAPPDATA',Path.home()))/'Halo'/'settings.json'
def defaults():
    return dict(scene=3,style=0,offline=False,fps=120,wallpaper="",roman=True,on=True,colors=list(palettes[0][1:]),mode=8,width=4,glow=85,brightness=90,display=0)

def load():
    s=defaults()
    try:
        data=json.loads(settings.read_text())
        if 'style' not in data:
            data.update(scene=3,colors=list(palettes[0][1:]),style=0)
        data.setdefault('offline',False)
        data.setdefault('fps',120)
        data.setdefault("roman",True)
        data.setdefault("scene",0)
        data.setdefault("wallpaper","")
        for k,v in s.items():
            if type(data[k])!=type(v):return defaults()
        if len(data['colors'])!=2 or not all(re.fullmatch('#[a-fA-F0-9]{6}',x) for x in data['colors']):return defaults()
        for _,k,lo,hi,_ in sliders:
            if not lo<=data[k]<=hi:return defaults()
        if data['mode'] in range(len(modes)) and data['scene'] in range(5) and data['style'] in range(3) and data['fps'] in (30,60,120):return data
    except (OSError,KeyError,ValueError,TypeError):pass
    return s

class Pulse:
    def __init__(self):
        self.level=0
        self.floor=.05
    def sample(self,peak):
        # Slow reference tracks quiet vs loud songs. Quick attack, soft release.
        self.floor+=.025*(peak-self.floor)
        target=min(1,max(0,(peak-.48*self.floor)/max(.04,1.1*self.floor)))
        self.level+=(target-self.level)*(.78 if target>self.level else .19)
        return .18+.82*self.level

class App:
    def __init__(self,root):
        self.root=root
        self.s=load()
        self.screens=native.displays()
        self.bands=[]
        self.meter=None
        self.retry=0
        self.pulse=Pulse()
        self.last=None
        self.drag=None
        self.pending=None
        self.minute=None
        root.title('Halo   •   Ambient lighting')
        root.resizable(False,False)
        self.scale=min(1.4,root.winfo_fpixels('1i')/96,(root.winfo_screenheight()-100)/H, (root.winfo_screenwidth()-30)/W)
        self.size=round(W*self.scale),round(H*self.scale)
        self.cv=tk.Canvas(root,width=self.size[0],height=self.size[1],bg=BG,highlightthickness=0)
        self.cv.pack()
        self.img=self.cv.create_image(0,0,anchor='nw')
        self.status=''
        self.message=''
        self.until=0
        self.config=False
        self.lastpaint=0
        self.lastmotion=0
        self.masks=[]
        from lyrics import Lyrics
        self.lyrics=Lyrics(self)
        self.cinema=None
        self.lyrics.monitor_player()
        for key in 'pPvV':root.bind('<Key-'+key+'>',self.wallpaper)
        root.bind('<Key-e>',lambda e:self.effect((self.s['mode']+1)%len(modes)))
        root.bind('<Key-f>',self.change_fps)
        root.bind('<F11>',self.fullscreen)
        self.cv.bind('<Button-1>',self.click)
        self.cv.bind('<B1-Motion>',self.slide)
        self.cv.bind('<ButtonRelease-1>',self.release)
        self.cv.bind('<Motion>',self.hover)
        root.bind('<space>',lambda e:self.toggle())
        root.bind('<Escape>',lambda e:root.iconify())
        root.protocol('WM_DELETE_WINDOW',self.quit)
        self.refresh()
        self.tick()
        root.after(2000,self.poll)
    def paint(self):
        self.s["lyrics"]=self.lyrics.on
        l=self.lyrics
        media=l.media
        track=l.track or (media[0] if media else None)
        now=time.monotonic()
        message=self.message if now<self.until else (l.message if l.on else '')
        pic=panel(self.s,track,bool(media and media[2]),l.cover,self.config,now,None,self.status,message)
        self.lastpaint=now
        if pic.size!=self.size:pic=pic.resize(self.size)
        self.photo=ImageTk.PhotoImage(pic)
        self.cv.itemconfigure(self.img,image=self.photo)
    def refresh(self):
        self.pending=None
        s=self.s
        if not 0<=s['display']<len(self.screens):s['display']=0
        self.paint()
        key=(self.screens[s['display']],*s['colors'],s['width'],s['glow'],s['on'])
        if self.last!=key:
            from art import strips
            (x,y,w,h),a,b,t,g,on=key
            new=[]
            try:
                if on:
                    for dx,dy,image in strips(w,h,a,b,t,g):
                        new.append(native.Strip(x+dx,y+dy,image))
            except Exception:
                for band in new:band.close()
                raise
            for band in self.bands:band.close()
            self.bands=new
            self.masks=[img.getchannel(3) for _,_,img in strips(w,h,a,b,t,g)] if on else []
            self.last=key
            self.alpha=None
        if not s['on'] or s['mode'] not in (2,8):self.disconnect()
    def disconnect(self):
        if self.meter:self.meter.close()
        self.meter=None
        self.retry=0
    def poll(self):
        screens=native.displays()
        if screens and screens!=self.screens:
            self.screens=screens
            self.refresh()
        if self.minute!=time.strftime('%H:%M'):
            self.minute=time.strftime('%H:%M')
            self.paint()
        self.root.after(2000,self.poll)
    def tick(self):
        now=time.monotonic()
        s=self.s
        level=1
        tag='Steady light'
        if not s['on']:
            level,tag=0,'Paused'
        elif s['mode']==1:
            level=.66+.34*math.sin(now*1.2)
            tag='Breathing'
        elif s['mode'] in (2,8):
            peak=0
            try:
                if now>=self.retry:
                    if self.meter:self.meter.close()
                    self.meter=native.Meter()
                    self.retry=now+6
                if self.meter:peak=self.meter.read()
            except OSError:
                self.disconnect()
                self.retry=now+2
            level=self.pulse.sample(peak)
            tag=('System audio' if peak>.0001 else 'Waiting for audio') if self.meter else 'No audio device'
        alpha=round(255*level*s['brightness']/100)
        changed=False
        if s['on'] and s['mode']>=3 and not self.cinema and now-self.lastmotion>=.04:
            from effects import band
            for strip,mask,side in zip(self.bands,self.masks,(0,2,3,1)):
                img=band(*map(rgb,s['colors']),s['mode'],side,mask.size,now,level)
                img.putalpha(mask)
                strip.upload(img)
            self.lastmotion=now
            changed=True
        if alpha!=self.alpha or changed:
            for strip in self.bands:strip.light(alpha)
            self.alpha=alpha
        self.status=tag if s['mode'] in (2,8) or not s['on'] else modes[s['mode']]
        if not transport.notices.empty():self.notice(transport.notices.get())
        if not self.cinema and self.root.state()=='normal' and now-self.lastpaint>.24:self.paint()
        self.root.after(32,self.tick)
    def notice(self,msg):
        self.message=msg
        self.until=time.monotonic()+3
    def effect(self,n):
        self.s['mode']=n
        self.last=None
        self.notice(modes[n])
        self.refresh()
    def change_fps(self,event=None):
        self.s['fps']={120:60,60:30,30:120}[self.s['fps']]
        self.notice(str(self.s['fps'])+' fps target')
    def wallpaper(self,event=None):
        from wallpaper import choose
        if choose(self.root,self.s,event is not None and event.keysym.lower()=='v'):
            self.notice('Wallpaper ready • press F11')
            self.paint()
    def xy(self,e):return e.x/self.scale,e.y/self.scale
    def hover(self,e):
        x,y=self.xy(e)
        hot=y>=578 or x<400 and 439<=y<=555 or self.config and x>460 and 112<y<560
        self.cv.configure(cursor='hand2' if hot else '')
    def fullscreen(self,event=None):
        from cinema import Cinema
        if self.cinema:return self.cinema.close()
        self.restore_overlay=self.lyrics.on
        if not self.lyrics.on:self.lyrics.toggle()
        self.lyrics.hide()
        try:
            from gpu import Stage
            self.cinema=Stage(self)
        except Exception as err:
            print("Using software renderer",err)
            self.cinema=Cinema(self)
        return 'break'
    def toggle(self):
        self.s['on']=not self.s['on']
        self.refresh()
    def click(self,e):
        x,y=self.xy(e)
        if y>=578:
            if x<136:self.config=not self.config
            elif x<226:return self.lyrics.dialog()
            elif x<345:return self.lyrics.toggle()
            elif x>874:return self.fullscreen()
            elif x>640:self.config=True
            self.paint()
            return
        if 440<y<499 and 99<x<373:
            transport.control(int((x-99)//55))
            return
        if 180<x<293 and 513<y<554:return self.fullscreen()
        if not self.config or x<470 or x>945:return
        if 119<y<230:
            idx=int((y-119)//36)*6+int((x-476)//77)
            if 0<=idx<len(palettes):self.s['colors']=list(palettes[idx][1:])
        elif 234<=y<=270 and x>860:
            i=int(x>900)
            col=colorchooser.askcolor(self.s['colors'][i],parent=self.root)[1]
            if col:self.s['colors'][i]=col
        elif 279<=y<=317:
            menu=tk.Menu(self.root,tearoff=0,bg='#16151e',fg='#fff1d8',activebackground='#443855')
            for i,name in enumerate(modes):menu.add_command(label=name,command=lambda n=i:self.effect(n))
            menu.tk_popup(e.x_root,e.y_root)
            return
        elif 580<=x<=875 and 325<=y<=425:
            self.drag=sliders[min(2,max(0,round((y-341)/34)))]
            return self.slide(e)
        elif 437<=y<=475:self.s['style']=min(2,max(0,int((x-478)//155)))
        elif 487<=y<=526:
            if x<633:self.s['scene']=(self.s['scene']+1)%(5 if self.s['wallpaper'] else 4)
            elif x<788:return self.wallpaper()
            else:return self.toggle()
        elif 527<=y<=563:
            if x>605:return self.change_fps()
            menu=tk.Menu(self.root,tearoff=0)
            for i,(_,_,w,h) in enumerate(self.screens):
                menu.add_command(label='Display %d   (%d × %d)'%(i+1,w,h),command=lambda n=i:self.choose(n))
            menu.tk_popup(e.x_root,e.y_root)
            return
        self.refresh()
    def choose(self,n):
        self.s['display']=n
        self.refresh()
    def slide(self,e):
        if self.drag:
            _,k,lo,hi,_=self.drag
            self.s[k]=round(lo+(hi-lo)*min(1,max(0,(self.xy(e)[0]-595)/264)))
            if self.pending is None:self.pending=self.root.after(35,self.refresh)
    def release(self,e):
        self.drag=None
    def quit(self):
        if self.cinema:self.cinema.close()
        self.lyrics.stop.set()
        self.lyrics.hide()
        self.disconnect()
        for band in self.bands:band.close()
        try:
            settings.parent.mkdir(parents=True,exist_ok=True)
            settings.write_text(json.dumps(self.s))
        except OSError:pass
        self.root.destroy()
if __name__=='__main__':
    import catalog
    if load()["offline"]:catalog.seed()
    if sys.platform!='win32':sys.exit('Halo requires Windows 10 or 11.')
    root=tk.Tk()
    def failed(kind,exc,tb):
        messagebox.showerror('Halo',str(exc))
        root.destroy()
    root.report_callback_exception=failed
    app=App(root)
    root.mainloop()
