"""SDL accelerated compositor. Text masks are cached on the graphics device."""
import os,time,math
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame as pg
from pygame._sdl2 import Window,Renderer,Texture
from PIL import Image,ImageOps,ImageFilter
from constellation import label_mask,halo_mask,sprite,draw,schedule,ease
from art import rgb,mix,palettes,modes
from effects import color
from wallpaper import Loop,choose
from worlds import world,names
from player import styles,vibe

class Surface:
    def __init__(self,renderer,size):
        self.r=renderer
        self.size=size
        self.width,self.height=size
        self.cache={}
        self.r.draw_blend_mode=pg.BLENDMODE_BLEND
    def tex(self,key,init):
        if key not in self.cache:
            if len(self.cache)>=160:self.cache.pop(next(iter(self.cache)))
            mask=init()
            img=Image.new('RGBA',mask.size,'white')
            img.putalpha(mask)
            self.cache[key]=Texture.from_surface(self.r,pg.image.frombytes(img.tobytes(),mask.size,'RGBA'))
        return self.cache[key]
    def paste(self,tex,x,y,w,h,c,opacity=1):
        tex.color=tuple(c)
        tex.alpha=max(0,min(255,round(opacity*255)))
        tex.draw(dstrect=(round(x-w/2),round(y-h/2),max(1,round(w)),max(1,round(h))))
    def star(self,x,y,r,c,power):
        self.paste(self.tex('halo',lambda:halo_mask(40)),x,y,r*6,r*6,c,power)
        self.paste(self.tex('star',lambda:sprite(64)),x,y,r*2,r*2,c)
        self.paste(self.cache['star'],x,y,r*.78,r*.78,(255,253,245))
    def connector(self,p,q,col,width):
        self.r.draw_color=col
        for i in range(width):self.r.draw_line((int(p[0]),int(p[1]+i)),(int(q[0]),int(q[1]+i)))
    def word(self,text,x,y,px,limit,col,opacity=1,scale=1,shine=False):
        key=(text,int(px),int(limit))
        tex=self.tex(key,lambda:label_mask(*key))
        w,h=tex.width*scale,tex.height*scale
        x=max(w/2+6,min(x,self.width-w/2-6))
        if shine:
            pad=max(4,int(px*.18))
            halo=self.tex(('glow',key),lambda:ImageOps.expand(label_mask(*key),pad).filter(ImageFilter.GaussianBlur(pad*.48)))
            self.paste(halo,x,y,halo.width*scale,halo.height*scale,col,opacity*.32)
        self.paste(tex,x,y+max(1,px*.035),w,h,(0,0,0),opacity*.78)
        self.paste(tex,x,y,w,h,col,opacity)
    def rim(self,t,s,energy):
        if not s['on']:return
        w,h=self.size
        a,b=map(rgb,s['colors'])
        mode=s['mode']
        strength=energy
        depth=s['width']+s['glow']
        key=(mode,a,b,depth,s['width'],int(t*30) if mode>=3 else 0)
        if getattr(self,'rimkey',None)!=key:
            self.rimkey=key
            if not hasattr(self,'edges'):self.edges=[]
            mask=Image.new('L',(1,64))
            span=min(63,round(64*s['width']/depth))
            mask.putdata([255 if j<=span else int(196*((64-j)/(64-span))**3) for j in range(64)])
            mask=mask.resize((64,64))
            from effects import band
            for side in range(4):
                im=band(a,b,mode,side,(64,64),t,energy)
                im.putalpha(mask.rotate(-90*side))
                surf=pg.image.frombytes(im.tobytes(),im.size,'RGBA')
                if side>=len(self.edges):self.edges.append(Texture.from_surface(self.r,surf))
                else:self.edges[side].update(surf)
        for tex,box in zip(self.edges,[(0,0,w,depth),(w-depth,0,depth,h),(0,h-depth,w,depth),(0,0,depth,h)]):
            tex.alpha=round(255*strength)
            tex.draw(dstrect=box)

class Stage:
    def __init__(self,app,accelerated=True):
        pg.display.init()
        self.app=app
        self.screen=app.screens[app.s['display']]
        x,y,w,h=self.screen
        self.size=(w,h)
        self.win=Window('Halo Cinema',self.size,(x,y),borderless=True,always_on_top=True)
        try:
            self.r=Renderer(self.win,accelerated=accelerated,vsync=False)
            self.surface=Surface(self.r,self.size)
        except Exception:
            self.win.destroy()
            raise
        self.win.focus()
        pg.mouse.set_visible(False)
        self.start=self.last=self.next=time.monotonic()
        self.hint=self.start+4
        self.count=0
        self.fps=0
        self.showfps=False
        self.shuffle=0
        self.rows=None
        self.loop=None
        self.background=None
        self.key=None
        self.due=0
        self.closed=False
        self.timer_resolution=False
        if os.name=='nt':
            import ctypes
            self.timer_resolution=ctypes.windll.winmm.timeBeginPeriod(1)==0
        self.timer=app.root.after(5,self.render)
    def action(self,k):
        s=self.app.s
        if k in (pg.K_ESCAPE,pg.K_F11):self.close();return
        if k in (pg.K_b,pg.K_RIGHT,pg.K_LEFT):
            s['scene']=(s['scene']+(-1 if k==pg.K_LEFT else 1))%(5 if s['wallpaper'] else 4)
        elif k in (pg.K_p,pg.K_v):
            self.win.hide()
            pg.mouse.set_visible(True)
            choose(self.app.root,s,k==pg.K_v)
            self.win.show()
            self.win.focus()
            pg.mouse.set_visible(False)
        elif k==pg.K_l:s['style']=(s['style']+1)%3
        elif k==pg.K_e:self.app.effect((s['mode']+1)%len(modes))
        elif k==pg.K_c:
            i=next((i for i,v in enumerate(palettes) if list(v[1:])==s['colors']),-1)
            s['colors']=list(palettes[(i+1)%len(palettes)][1:])
            self.app.refresh()
        elif k==pg.K_r:self.shuffle+=1
        elif k==pg.K_f:self.app.change_fps()
        elif k==pg.K_i:self.showfps=not self.showfps
        elif k==pg.K_SPACE:
            from transport import control
            control(2)
        self.hint=time.monotonic()+2.2
    def backdrop(self,t,energy):
        s=self.app.s
        key=(s['scene'],s['wallpaper'])
        if self.key!=key:
            if self.loop:self.loop.close()
            self.loop=self.background=None
            self.key=key
            self.due=0
        if key[0]==3:return
        if t>=self.due:
            w,h=self.size
            factor=min(1,1600/max(self.size))
            sz=round(w*factor),round(h*factor)
            if key[0]==4:
                try:
                    if self.loop is None:self.loop=Loop(key[1],sz)
                    im=self.loop.frame(t)
                except Exception:
                    self.app.notice('Could not open wallpaper')
                    s.update(scene=3,wallpaper='')
                    return
            else:im=world(sz,t,key[0],'',energy)
            self.upload(im)
            self.due=t+1/30
        if self.background:self.background.draw()
    def upload(self,im):
        surf=pg.image.frombytes(im.tobytes(),im.size,'RGB')
        if not self.background or im.size!=(self.background.width,self.background.height):
            self.background=Texture.from_surface(self.r,surf)
        else:self.background.update(surf)
    def render(self):
        now=time.monotonic()
        for e in pg.event.get():
            if e.type in (pg.QUIT,pg.WINDOWCLOSE,pg.MOUSEBUTTONDOWN):return self.close()
            if e.type==pg.KEYDOWN:self.action(e.key)
            if self.closed:return
        if self.screen not in self.app.screens:return self.close()
        s=self.app.s
        l=self.app.lyrics
        t=now-self.start
        pos=l.clock()+l.offset
        if self.rows is not l.rows:
            self.rows=l.rows
            self.events=schedule(l.rows,l.track[2] if l.track else 0)
        self.r.draw_color=(3,2,6,255)
        self.r.clear()
        energy=(self.app.alpha or 0)/255
        w,h=self.size
        g=self.surface
        if s['style']==1:
            from cinema import frame
            if self.key!='lines':
                self.key='lines'
                self.background=None
            self.r.draw_color=(3,2,6,255)
            bg=None
            if s['scene']==4:
                if self.loop and (self.loop.path!=os.path.abspath(s['wallpaper']) or self.loop.size!=self.size):
                    self.loop.close()
                    self.loop=None
                try:
                    if not self.loop:self.loop=Loop(s['wallpaper'],self.size)
                    bg=self.loop.frame(t)
                except Exception:s['scene']=3
            self.upload(frame(self.size,t,l.rows,pos,l.track,s['colors'],energy,l.message,not l.rate,False,s['scene'],s['wallpaper'],1,None,bg,False))
            self.background.draw()
        else:
            self.backdrop(t,energy)
            if self.events:draw(g,t,self.events,pos,s['colors'],energy,s['style'],self.shuffle)
            else:g.word(l.message,w/2,h/2,h*.038,w*.85,(232,228,219))
        g.rim(t,s,energy)
        if now<self.hint:
            g.word('   /   '.join([names[s['scene']],styles[s['style']],vibe(s),modes[s['mode']],str(s['fps'])+' fps']),w/2,h*.90,h*.019,w*.87,(255,246,227))
            g.word('V  Video     P  Photo     B  Scene     L  Lyrics     R  Pattern     C  Color     E  Effect     F  Rate     I  FPS     Esc  Exit',w/2,h*.94,h*.016,w*.92,(204,201,195))
        if self.showfps:g.word(str(self.fps)+' fps',w*.93,h*.065,h*.017,w*.11,(225,225,225))
        self.r.present()
        self.count+=1
        if now-self.last>=1:
            self.fps=round(self.count/(now-self.last))
            self.count=0
            self.last=now
        self.next=max(self.next+1/s['fps'],time.monotonic())
        self.timer=self.app.root.after(max(1,round((self.next-time.monotonic())*1000)),self.render)
    def close(self,event=None):
        if self.closed:return
        self.closed=True
        if self.timer_resolution:
            import ctypes
            ctypes.windll.winmm.timeEndPeriod(1)
        self.app.root.after_cancel(self.timer)
        if self.loop:self.loop.close()
        self.surface.cache.clear()
        if hasattr(self.surface,'edges'):self.surface.edges.clear()
        self.background=None
        self.surface=self.r=None
        pg.mouse.set_visible(True)
        self.win.destroy()
        self.app.cinema=None
        if not self.app.restore_overlay and self.app.lyrics.on:self.app.lyrics.toggle()
        self.app.paint()
        self.app.root.focus_force()
        return 'break'
