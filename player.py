"""Player panel and settings for Halo."""
from PIL import Image, ImageOps,ImageDraw,ImageFilter
import math,time,os
from art import font,rgb,mix,gradient,sliders,modes,palettes
from worlds import glow,names
from telugu import roman
from constellation import perimeter
from functools import lru_cache
W,H=1000,640
styles=['Constellation','Lines','Spotlight']
def vibe(s):
    return next((n for n,a,b in palettes if s['colors']==[a,b]),'Custom')

@lru_cache(12)
def cover_placeholder(a,b):
    im=Image.new('RGB',(420,420),(9,7,12))
    for i in range(7):
        glow(im,210+int(154*math.sin(i*3)),210+int(136*math.cos(i*3)),235,a if i%2 else b,116)
    d=ImageDraw.Draw(im,'RGBA')
    for i in range(260):
        q=i/260
        pts=[]
        for j in range(180):
            u=math.pi*j/89.5
            r=104+42*math.sin(u*3+q*4)+25*math.cos(u*2-q*5)+32*q
            pts.append((210+r*math.cos(u),210+r*math.sin(u)))
        d.line(pts,(*mix(rgb(a),rgb(b),q),int(55+130*q**4)))
    return im

def panel(s,track,playing,cover=None,settings=False,t=0,thumb=None,status='',message=''):
    a,b=s['colors']
    ink=mix(rgb(a),(255,255,255),.45)
    soft='#bdb9c2'
    im=Image.new('RGB',(W,H),(5,4,9))
    glow(im,229,200,400,a,41)
    glow(im,855,522,410,b,15)
    d=ImageDraw.Draw(im)
    def label(x,y,txt,n=14,c=ink,bold=False,anchor='mm',limit=450):
        txt=str(txt)[:110]
        while n>10 and font(n,bold).getlength(txt)>limit:n-=1
        while font(n,bold).getlength(txt)>limit:txt=txt[:-2]+'…'
        d.text((x,y),txt,fill=c,font=font(n,bold),anchor=anchor)
    def box(x,y,r,h,rad=12,col='#17161e',outline='#302e37'):
        d.rounded_rectangle((x,y,r,h),rad,col,outline)
    def thumbbox(pic,x,y,w,h,r):
        m=Image.new('L',(w,h))
        ImageDraw.Draw(m).rounded_rectangle((0,0,w-1,h-1),r,255)
        im.paste(ImageOps.fit(pic,(w,h),Image.Resampling.LANCZOS),(x,y),m)
    for i in range(18):
        angle=i*math.pi/9
        def pt(v):return (46+math.cos(angle)*v,40+math.sin(angle)*v)
        d.line((pt(7),pt(13)),mix(rgb(a),rgb(b),i/17),2)
    label(71,40,'H A L O',14,ink,True,'lm')
    label(960,40,time.strftime('%H:%M'),14,ink,False,'rm')
    cx=236
    box(112,100,360,348,27,'#17151b',mix(rgb(a),(16,15,19),.5))
    thumbbox(cover if cover is not None else cover_placeholder(a,b),119,107,235,235,22)
    title,artist,_=track or ('No song playing','Start music in your player',0)
    label(cx,383,roman(title),23,ink,True,limit=370)
    label(cx,412,roman(artist),15,soft,limit=375)
    for j in range(5):
        x=cx+55*(j-2)
        y=469
        r=25 if j==2 else 20
        box(x-r,y-r,x+r,y+r,r,mix(rgb(a),(7,6,10),.83 if j==2 else .92),None)
        if j==2 and playing:
            for dx in (-5,4):box(x+dx-2,y-8,x+dx+2,y+8,1,ink,None)
        elif j in (0,4):
            d.arc((x-10,y-10,x+10,y+10),-65 if j==4 else -210,210 if j==4 else 65,ink,1)
            sign=1 if j==4 else -1
            d.polygon([(x+sign*9,y-6),(x+sign*3,y-6),(x+sign*9,y-12)],ink)
            label(x,y,'10',9,ink,True)
        else:
            sign=-1 if j==1 else 1
            for v in ([-6] if j==2 else [-8,0]):
                size=14 if j==2 else 8
                d.polygon([(x+v*sign,y-size*.65),(x+v*sign,y+size*.65),(x+(v+size)*sign,y)],ink)
    box(181,515,291,551,18,mix(rgb(a),(9,8,12),.89),None)
    box(199,526,215,538,3,None,ink)
    d.line((202,530,212,530),ink,1)
    d.line((202,534,208,534),ink,1)
    label(249,533,'Lyrics',14,ink,True)
    if settings:
        box(454,68,961,568,24,'#100f16','#2c2932')
        label(478,96,'Color vibes',17,'#ffffff',True,'lm')
        label(936,96,vibe(s),14,ink,True,'rm')
        for i,(name,c,e) in enumerate(palettes):
            x=480+i%6*77
            y=123+i//6*36
            thumbbox(gradient(68,24,c,e),x,y,68,24,8)
            if [c,e]==[a,b]:
                box(x-3,y-3,x+70,y+26,10,None,'#ffffff')
        label(480,251,'Custom colors',14,soft,False,'lm')
        for x,c in [(880,a),(920,b)]:
            box(x-14,237,x+14,265,14,c,None)
            label(x,251,'+',16,'#09080d',True)
        def choices(y,items,pick):
            for j,name in enumerate(items):
                x=478+155*j
                box(x,y,x+149,y+35,10,mix(rgb(a),(12,11,16),.8) if j==pick else '#1a1821',None)
                label(x+74,y+17,name,13,ink if j==pick else soft,j==pick)
        box(478,280,937,315,10,'#211f28')
        label(493,297,'Light effect',13,soft,False,'lm')
        label(891,297,modes[s['mode']],15,ink,True,'rm')
        d.line((906,294,911,299,916,294),ink,2)
        for i,(title,k,lo,hi,unit) in enumerate(sliders):
            y=341+i*34
            label(480,y,title,13,soft,False,'lm')
            v=595+round((s[k]-lo)/(hi-lo)*264)
            d.line((595,y,859,y),'#39373e',4)
            d.line((595,y,v,y),a,4)
            d.ellipse((v-6,y-6,v+6,y+6),ink)
            label(934,y,str(s[k])+unit,13,ink,False,'rm')
        choices(438,styles,s['style'])
        for i,name in enumerate([names[s['scene']]+'  ›','+  Video / Photo','Light on' if s['on'] else 'Light off']):
            x=478+155*i
            box(x,489,x+149,523,10)
            label(x+74,506,name,13,ink,True)
        label(480,545,'Display '+str(s['display']+1)+'   ›',13,ink,False,'lm')
        label(690,545,str(s['fps'])+' fps  ›',13,ink,True)
        label(934,545,status,12,soft,False,'rm')
    elif thumb is not None:
        im.paste(thumb,(445,107))
    for x,name in [(46,'Done' if settings else 'Settings'),(155,'Search'),(245,'Overlay on' if s.get('lyrics') else 'Overlay off')]:
        label(x,601,name,13,ink,True,'lm')
    label(494,601,message,12,soft,limit=260)
    label(730,601,vibe(s)+'    /    '+styles[s['style']],13,soft,limit=202)
    label(960,601,'Cinema   F11',14,ink,True,'rm')
    if s['on']:perimeter(im,t,[rgb(a),rgb(b)],s['brightness']/100,s['mode'])
    return im
