"""Procedural cinema scenes. Geometry is cached; weather and light run live."""
from PIL import Image,ImageDraw,ImageOps,ImageFilter,ImageChops
from functools import lru_cache
from math import sin,cos,pi
from random import Random
from art import mix

names=['Moonrise','Neon rain','Eclipse','Midnight','Wallpaper']

def sky(w,h,stops):
    col=Image.new('RGB',(1,h))
    for (u,a),(v,b) in zip(stops,stops[1:]):
        for y in range(round(h*u),round(h*v)):
            col.putpixel((0,y),mix(a,b,min(1,max(0,(y/h-u)/(v-u)))))
    return col.resize((w,h))

def glow(im,x,y,r,c,amount):
    r=max(2,int(r))
    mask=Image.radial_gradient('L').point(lambda p:int(amount*max(0,1-p/180)**2)).resize((2*r,2*r))
    im.paste(c,(int(x)-r,int(y)-r,int(x)+r,int(y)+r),mask)

def lights(im,rng,n):
    w,h=im.size
    d=ImageDraw.Draw(im,'RGBA')
    for _ in range(n):
        x,y=rng.randrange(w),rng.randrange(h)
        f=rng.random()**6
        d.ellipse((x,y,x+f*w/1050,y+f*w/1050),(207,235,255,int(30+185*f)))
        if f>.97:
            r=w/460
            d.line((x-r,y,x+r,y),(199,226,255,75))
            d.line((x,y-r,x,y+r),(199,226,255,75))

def mountain(w,h,rng):
    im=sky(w,h,[(0,(3,9,26)),(.32,(12,30,57)),(.63,(25,62,91)),(.79,(85,158,181)),(1,(4,8,20))])
    x,y,r=round(w*.78),round(h*.19),round(min(w,h)*.091)
    for scale,amt in [(8,88),(3,110),(1.6,150)]:glow(im,x,y,r*scale,(152,230,253),amt)
    lights(im,rng,round(w*1.6))
    moon=Image.new('RGB',(r*2,r*2),(211,236,247))
    for step,alpha in [(6,70),(16,45),(64,32),(150,30)]:
        noise=Image.frombytes('L',(step,step),rng.randbytes(step*step)).resize(moon.size,Image.Resampling.BICUBIC)
        moon.paste((72,128,170),(0,0,2*r,2*r),noise.point(lambda p:int(p*alpha/255)))
    mask=Image.new('L',(r*4,r*4))
    ImageDraw.Draw(mask).ellipse((0,0,r*4-1,r*4-1),255)
    im.paste(moon,(x-r,y-r),mask.resize(moon.size,Image.Resampling.LANCZOS))
    d=ImageDraw.Draw(im)
    for j,c in enumerate([(43,96,133),(26,69,106),(14,44,76),(8,25,49),(4,13,28),(2,7,15)]):
        heights=[]
        phase=rng.random()*10
        for i in range(w):
            u=i/w
            v=.72+j*.046-(.35-j*.018)*abs(2*u-1)**1.52
            v+=sum(.041*(.58**k)*sin(u*17*2**k+phase*k+phase) for k in range(9))
            heights.append(int(v*h))
        d.polygon([(0,h)]+list(enumerate(heights))+[(w,h)],fill=c)
        if j<3:
            for i in range(1,w):
                slope=heights[i]-heights[i-1]
                if slope>0:
                    d.line((i,heights[i],i-h*.019,heights[i]+h*.022*rng.random()),mix(c,(159,214,231),.16))
        if j>=3:
            for i in range(0,w,max(1,w//710)):
                z=heights[i]+int(h*.01)
                ht=int(h*(.012+.085*rng.random()**3)*(j-2)/3)
                for q in range(4):
                    base=z-ht+ht*(.44+.22*q)
                    span=ht*(.065+.027*q)
                    d.polygon([(i,z-ht+q*.16*ht),(i-span,base),(i+span,base)],fill=c)
    return im

def city(w,h,rng):
    im=sky(w,h,[(0,(13,6,28)),(.42,(39,13,57)),(.73,(203,66,98)),(.79,(251,141,85)),(1,(11,5,28))])
    d=ImageDraw.Draw(im)
    base=int(.79*h)
    for layer in range(4):
        x=0
        while x<w:
            wide=rng.randint(max(3,w//90),max(6,w//29))
            ht=int(h*(.04+rng.random()**1.4*(.19+.39*abs(2*x/w-1)**2))*(.58+.16*layer))
            y=base-ht
            c=[(101,36,78),(60,24,70),(34,16,51),(12,10,31)][layer]
            d.rectangle((x,y,x+wide,base),c)
            if rng.random()<.42:
                d.line((x+wide//2,y,x+wide//2,y-ht*.22),c,max(1,w//900))
                d.point((x+wide//2,y-ht*.22),'#ff6441')
            accent=rng.choice([(246,111,85),(122,139,253),(255,63,130),(255,195,98)])
            if layer==3 and rng.random()<.38:
                d.line((x+2,y,x+2,base),accent,max(1,w//1100))
            step=max(4,w//240)
            for k in range(x+3,x+wide-2,step):
                for v in range(y+5,base,step):
                    if rng.random()<.27:d.rectangle((k,v,k+step//2,v+step//4),mix(c,accent,rng.random()*.94))
            x+=wide
    for y in range(base,h):
        shift=int((y-base)*rng.uniform(-.12,.12))
        im.paste(im.crop((0,2*base-y-1,w,2*base-y)),(shift,y))
    im.paste((5,4,20),(0,base,w,h),Image.linear_gradient('L').point(lambda p:100+int(p*.48)).resize((w,h-base)))
    return im

def eclipse(w,h,rng):
    im=Image.new('RGB',(w,h),(5,4,9))
    x,y,r=w//2,int(h*.52),int(min(w*.46,h*.396))
    for mult,amt,col in [(2,85,(161,44,22)),(1.42,188,(252,85,25)),(1.13,255,(255,159,67))]:
        glow(im,x,y,r*mult,col,amt)
    lights(im,rng,w*2)
    d=ImageDraw.Draw(im)
    for i in range(1700):
        a=2*pi*i/1700
        f=.5+.25*sin(7*a)+.18*cos(13*a)+.07*sin(37*a)
        size=r*(1+.09*f+.05*rng.random())
        d.line((x+r*.97*cos(a),y+r*.97*sin(a),x+size*cos(a),y+size*sin(a)),(244,102,31),max(1,w//600))
    im=im.filter(ImageFilter.GaussianBlur(max(2,r*.035)))
    d=ImageDraw.Draw(im)
    for i,c in [(4,'#ff9a47'),(1,'#fff3c9'),(-1,'#502016'),(-3,'#08060b')]:
        rad=r+i*r/400
        d.ellipse((x-rad,y-rad,x+rad,y+rad),c)
    return im

@lru_cache(2)
def back(w,h,scene,path):
    rng=Random(308)
    if scene==4 and path:
        try:
            with Image.open(path) as src:
                im=ImageOps.fit(ImageOps.exif_transpose(src).convert('RGB'),(w,h),Image.Resampling.LANCZOS)
            im=im.point(lambda p:int(p*.57))
        except (OSError,ValueError,Image.DecompressionBombError):scene=0
    elif scene==4:scene=0
    if scene==0:im=mountain(w,h,rng)
    if scene==1:im=city(w,h,rng)
    if scene==2:im=eclipse(w,h,rng)
    if scene==3:im=Image.new('RGB',(w,h),(2,2,6))
    if scene!=2:
        mask=Image.radial_gradient('L').point(lambda p:int(195*max(0,1-(p/170)**2)**2)).resize((w,h))
        im.paste((2,4,13),(0,0,w,h),mask)
    return im

@lru_cache(1)
def particles(w,h):
    r=Random(12)
    return [(r.random()*w,r.random()*h,r.random()*6.28,r.random()) for i in range(365)]
def world(size,t,scene,path,energy):
    w,h=size
    im=back(w,h,scene,path).copy()
    d=ImageDraw.Draw(im,'RGBA')
    if scene==3 or scene==4:return im
    if scene==2:
        r=min(w*.46,h*.396)
        a=-.88+.27*sin(t*.4)
        x=w//2+r*cos(a)
        y=int(h*.52)+r*sin(a)
        for k,amt in [(1,55),(.5,95),(.22,180),(.07,255)]:glow(im,x,y,r*k*(.78+.32*energy),(255,175,69),amt)
        d.ellipse((x-r*.024,y-r*.024,x+r*.024,y+r*.024),'#fffbdc')
    if scene==0:
        u=(t%8)/1.45
        if u<1:
            x=w*(.47-.32*u)
            y=h*(.03+.21*u)
            for j in range(50):
                d.line((x+j*w*.0018,y-j*h*.00118,x+(j+1)*w*.0018,y-(j+1)*h*.00118),(184,224,255,int((1-j/50)*200*sin(u*pi))),max(1,w//1024))
    for x,y,p,z in particles(w,h):
        if scene==1:
            v=(y+h*t*(.5+z*.49))%h
            u=(x-v*.16)%w
            d.line((u,v,u+h*.003*z,v-h*.019*z),(222,194,255,int(20+z*55)),max(1,w//1700))
        else:
            u=(x+sin(p+t*.26)*h*.04)%w
            v=(y-t*h*(.004+.024*z*z))%h
            if scene==2 and (u-w/2)**2+(v-h*.52)**2<(h*.4)**2:continue
            rad=h*(.0005+.0018*z**5)
            c=(255,170,91) if scene==2 else (169,225,255)
            d.ellipse((u-rad,v-rad,u+rad,v+rad),(*c,int((.55+.44*sin(p+t*1.6))*(70+z*110))))
    return im
