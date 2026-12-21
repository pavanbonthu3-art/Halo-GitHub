"""Full-screen, time-based lyric stage. Also usable without a GUI for tests."""
import bisect,math,random,time,os
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops,ImageOps
from art import font,rgb,mix,gradient
from telugu import TELUGU,roman
from math import sin,cos,pi

from worlds import world,names
from constellation import draw,schedule,perimeter
from wallpaper import Loop,choose
from art import palettes

from telugu import font_runs as runs

@lru_cache(1200)
def measure(text,n):
    return sum(f.getlength(t) for t,f in runs(text,n))

@lru_cache(96)
def glyphs(text,n):
    mask=Image.new('L',(math.ceil(measure(text,n))+16,n*3))
    d=ImageDraw.Draw(mask)
    x=8
    for seg,f in runs(text,n):
        d.text((x,n*1.5),seg,font=f,anchor='lm',fill=255)
        x+=f.getlength(seg)
    return mask.crop(mask.getbbox() or (0,0,1,1))

@lru_cache(32)
def soft_shadow(mask_text,n,pad):
    return ImageOps.expand(glyphs(mask_text,n),pad).filter(ImageFilter.GaussianBlur(pad*.46))

def line(im,text,y,size,opacity=1,highlight=0,colors=None):
    if not text.strip() or opacity<=0:return
    text=text[:500]
    size=max(8,int(size))
    size=max(8,int(size*min(1,im.width*.85/max(1,measure(text,size)))))
    mask=glyphs(text,size)
    x=(im.width-mask.width)//2
    y=int(y-mask.height/2)
    if opacity<1:mask=mask.point(lambda v:int(v*opacity))
    if opacity>=.4:
        pad=max(3,size//8)
        shadow=soft_shadow(text,size,pad)
        if opacity<1:shadow=shadow.point(lambda v:int(v*opacity))
        im.paste((0,0,5),(x-pad,y-pad+pad//3,x+mask.width+pad,y+mask.height+pad+pad//3),shadow)
    im.paste((255,255,255),(x,y,x+mask.width,y+mask.height),mask)
    if highlight>0:
        end=min(mask.width,round(mask.width*highlight))
        if end:
            color=gradient(mask.width,mask.height,*colors).crop((0,0,end,mask.height))
            im.paste(color,(x,y),mask.crop((0,0,end,mask.height)))

def frame(size,t,rows,position,track,colors,energy=.5,status='',paused=False,hint=False,scene=0,path="",style=1,events=None,background=None,edge=True,mode=2,shuffle=0):
    w,h=size
    a,b=colors
    unit=min(w/16,h/9)
    im=background if background is not None else world(size,t,scene,path,energy)
    if edge:perimeter(im,t,[rgb(c) for c in colors],energy,mode)
    if style!=1:
        if rows:
            if events is None:events=schedule(rows,track[2] if track else 0)
            draw(im,t,events,position,colors,energy,style,shuffle)
        else:line(im,status or "Waiting for music",h*.49,unit*.42,.8)
        if hint:line(im,'B   Scene     V   Video    P   Photo     C   Color     E   Effect     L   Lyrics     R   Pattern     Esc   Exit',h*.936,unit*.19,.85)
        return im
    d=ImageDraw.Draw(im,'RGBA')
    tint=[mix(rgb(c),(255,255,255),.58) for c in colors]
    for j in range(15):
        u=w/2+(j-7)*unit*.066
        r=unit*(.026+(.04+.16*energy)*(.5+.5*sin(j*.94+t*4))*(1-abs(j-7)/10))
        d.line((u,h*.218-r,u,h*.218+r),mix(*tint,j/14),max(1,int(unit*.033)))
    idx=bisect.bisect_right([r[0] for r in rows],position)-1
    if rows:
        elapsed=position-rows[idx][0] if idx>=0 else 1
        slide=(1-min(1,max(0,elapsed/.52)))**3
        for j in range(max(0,idx-2),min(len(rows),idx+2)):
            delta=j-idx+slide
            strength=max(0,1-abs(delta))
            opacity=(.56+.44*strength)*max(0,min(1,2-abs(delta)))
            stamp,text,words=rows[j]
            if delta>1:opacity*=1-slide
            if j==idx and elapsed>25:text=''
            if not text:continue
            fill=0
            if words and j==idx:
                text=''.join(v for _,v in words)
                n=bisect.bisect_right([v[0] for v in words],position)
                if n:fill=measure(''.join(v for _,v in words[:n]),48)/max(1,measure(text,48))
            y=h*(.49+.144*delta)
            n=unit*(.399+.445*strength)
            if strength>.35 and measure(text,48)/48*unit*.59>w*.85 and ' ' in text.strip():
                mid=min((k for k,c in enumerate(text.strip()) if c==' '),key=lambda k:abs(k-len(text.strip())/2))
                first,second=text.strip()[:mid],text.strip()[mid+1:]
                ratio=measure(first,48)/max(1,measure(text.strip(),48))
                gap=unit*.375*strength
                line(im,first,y-gap,min(n,unit*.64),opacity,min(1,fill/max(.01,ratio)),tint)
                line(im,second,y+gap,min(n,unit*.64),opacity,max(0,(fill-ratio)/max(.01,1-ratio)),tint)
            else:
                line(im,text,y,n,opacity,fill*strength,tint)
        if idx<0 or not rows[idx][1] or elapsed>25:line(im,'•   •   •',h*.49,unit*.48,.85)
    else:line(im,status or 'Waiting for music',h*.49,unit*.48,.8)
    if track:
        title,artist,duration=track
        line(im,roman(title),h*.789,unit*.265,.93)
        line(im,'Paused' if paused else roman(artist),h*.834,unit*.208,.67)
        if duration>0:
            start,end=w*.395,w*.605
            d.line((start,h*.874,end,h*.874),(255,255,255,50),max(2,h//340))
            d.line((start,h*.874,start+(end-start)*min(1,max(0,position/duration)),h*.874),tint[1],max(2,h//340))
    if hint:line(im,names[scene]+'    /    B   Change scene     V   Video    P   Photo    L   Lyrics     R   Pattern     Esc   Exit',h*.962,unit*.18,.96)
    return im

class Cinema:
    """Borderless window on the display chosen in Halo."""
    def __init__(self,app):
        import tkinter as tk
        from native import api,user,gdi,I,D,P
        self.app=app
        self.screen=app.screens[app.s['display']]
        x,y,w,h=self.screen
        self.size=w,h
        self.scene=app.s.get('scene',0)%5
        self.path=app.s.get('wallpaper','')
        self.hint=time.monotonic()+4
        self.loop=None
        self.previous=None
        self.restore_overlay=app.restore_overlay
        self.events=[]
        self.shuffle=0
        self.window=win=tk.Toplevel(app.root,bg='#090811',cursor='none')
        win.withdraw()
        win.overrideredirect(True)
        win.geometry(f'{w}x{h}+0+0')
        win.attributes('-topmost',True)
        win.bind('<Key-b>',self.cycle)
        win.bind('<Key-B>',self.cycle)
        win.bind('<Key-p>',self.photo)
        win.bind('<Key-P>',self.photo)
        win.bind('<Key-v>',self.photo)
        win.bind('<Key-V>',self.photo)
        for key in ('l','L','c','C','e','E','r','R'):
            win.bind('<Key-'+key+'>',self.switch)
        win.bind('<Right>',self.cycle)
        win.bind('<Left>',lambda e:self.cycle(e,-1))
        win.bind('<Escape>',self.close)
        win.bind('<F11>',self.close)
        win.bind('<Button-1>',self.close)
        win.protocol('WM_DELETE_WINDOW',self.close)
        win.deiconify()
        win.update_idletasks()
        self.hwnd=win.winfo_id()
        parent=api(user,'GetAncestor',P,P,D)(self.hwnd,2)
        api(user,'SetWindowPos',I,P,P,I,I,I,I,D)(parent or self.hwnd,P(-1),x,y,w,h,0x40)
        self.get=api(user,'GetDC',P,P)
        self.release=api(user,'ReleaseDC',I,P,P)
        self.mode=api(gdi,'SetStretchBltMode',I,P,I)
        self.blit=api(gdi,'StretchDIBits',I,P,I,I,I,I,I,I,I,I,P,P,D,D)
        win.focus_force()
        self.start=time.monotonic()
        self.fps=self.count=0
        self.last=self.next=self.start
        self.showfps=False
        win.bind('<Key-i>',self.counter)
        win.bind('<Key-f>',app.change_fps)
        self.timer=win.after(10,self.render)
    def counter(self,event):
        self.showfps=not self.showfps
    def cycle(self,event,step=1):
        self.scene=(self.scene+step)%(5 if self.path else 4)
        self.app.s['scene']=self.scene
        self.hint=time.monotonic()+2
    def switch(self,event):
        s=self.app.s
        if event.keysym.lower()=='l':s['style']=(s['style']+1)%3
        elif event.keysym.lower()=='r':self.shuffle+=1
        elif event.keysym.lower()=='e':
            from art import modes
            self.app.effect((s['mode']+1)%len(modes))
        else:
            idx=next((i for i,p in enumerate(palettes) if list(p[1:])==s['colors']),-1)
            s['colors']=list(palettes[(idx+1)%len(palettes)][1:])
            self.app.refresh()
        self.hint=time.monotonic()+1.4
    def photo(self,event):
        self.window.configure(cursor='arrow')
        if choose(self.window,self.app.s,event.keysym.lower()=='v'):
            self.path=self.app.s['wallpaper']
            self.scene=4
        self.window.configure(cursor='none')
        self.window.focus_force()
        self.hint=time.monotonic()+1.8
    def render(self):
        from native import I
        t=time.monotonic()
        app=self.app
        if self.screen not in app.screens:
            self.close()
            return
        l=app.lyrics
        elapsed=t-self.start
        if self.previous is not l.rows:
            self.previous=l.rows
            self.events=schedule(l.rows,l.track[2] if l.track else 0)
        bg=None
        if self.loop and (self.scene!=4 or self.loop.path!=os.path.abspath(self.path)):
            self.loop.close()
            self.loop=None
        if self.scene==4 and self.path:
            try:
                if not self.loop:self.loop=Loop(self.path,self.size)
                bg=self.loop.frame(elapsed)
            except Exception:
                if self.loop:self.loop.close()
                self.loop=None
                self.scene=app.s['scene']=3
                self.path=app.s['wallpaper']=''
                app.notice('Wallpaper unavailable. Choose another file.')
        img=frame(self.size,elapsed,l.rows,l.clock()+l.offset,l.track,app.s['colors'],
                  (app.alpha or 0)/255,l.message,not l.rate,t<self.hint,self.scene,self.path,app.s["style"],self.events,bg,app.s["on"],app.s["mode"],self.shuffle)
        self.count+=1
        if t-self.last>=1:
            self.fps=round(self.count/(t-self.last))
            self.last=t
            self.count=0
        if self.showfps:line(img,str(self.fps)+' fps',img.height*.06,img.height*.018)
        data=img.tobytes('raw','BGRX')
        info=(I*11)(40,img.width,-img.height,0x200001)
        dc=self.get(self.hwnd)
        if dc:
            try:
                self.mode(dc,4)
                self.blit(dc,0,0,*self.screen[2:],0,0,*self.size,data,info,0,0x00CC0020)
            finally:self.release(self.hwnd,dc)
        self.next=max(time.monotonic(),self.next+1/app.s['fps'])
        self.timer=self.window.after(max(1,round(1000*(self.next-time.monotonic()))),self.render)
    def close(self,event=None):
        self.window.after_cancel(self.timer)
        if self.loop:self.loop.close()
        self.window.destroy()
        self.app.cinema=None
        if not self.restore_overlay and self.app.lyrics.on:self.app.lyrics.toggle()
        self.app.paint()
        self.app.root.focus_force()
        return 'break'
