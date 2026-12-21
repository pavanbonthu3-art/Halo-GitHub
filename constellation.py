"""Time-based star trails for synchronized words."""
import math,bisect
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter,ImageOps
from art import rgb,mix,gradient
from worlds import glow
from math import sin,cos,pi
import random
GROUP=10
@lru_cache(256)
def pattern(seed,group,shuffle=0):
    """Stable across frames and seeks. Each pack uses each family once."""
    order=list(range(8))
    random.Random(repr((seed,shuffle))).shuffle(order)
    kind=order[group%len(order)]
    rng=random.Random(repr((seed,group,shuffle)))
    phase=rng.random()*2*pi
    reverse=rng.choice((-1,1))
    mirror=rng.choice((-1,1))
    def candidate():
        pts=[]
        for j in range(GROUP):
            v=j/(GROUP-1)
            angle=phase+2*pi*j/GROUP
            if kind==0: # free-form
                for _ in range(100):
                    x,y=rng.uniform(-1,1),rng.uniform(-1,1)
                    if all(abs(x-px)>.44 or abs(y-py)>.41 for px,py in pts):break
            elif kind==1:x,y=2*v-1,.84*sin(phase+v*3*pi)
            elif kind==2:x,y=cos(angle),sin(angle)
            elif kind==3:x,y=cos(angle),sin(2*angle)
            elif kind==4:x,y=2*v-1,(-1)**j*(.62+.32*rng.random())
            elif kind==5:
                r=.34+.66*v
                x,y=r*cos(1.5*angle),r*sin(1.5*angle)
            elif kind==6:x,y=cos(angle*3),sin(angle*3)
            else:
                x,y=-.95+.475*(j%5),(-.63 if j<5 else .63)+.23*sin(phase+j*1.8)
            pts.append((x,y))
        if kind==7:rng.shuffle(pts)
        return pts
    pts=candidate()
    result=[]
    for x,y in pts:
        target=(.5+reverse*x*.332,.495+mirror*y*.255)
        best=None
        for attempt in range(160):
            spread=.008+attempt*.002
            u=max(.154,min(.846,target[0]+rng.uniform(-spread,spread)))
            v=max(.21,min(.79,target[1]+rng.uniform(-spread,spread)))
            ratio=min((max(abs(u-px)/.144,abs(v-py)/.12) for px,py in result),default=2)
            if best is None or ratio>best[0]:best=(ratio,u,v)
            if ratio>=1:break
        result.append(best[1:])
    return tuple(result)
def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def schedule(rows,duration=0):
    events=[]
    for i,(start,text,words) in enumerate(rows):
        end=rows[i+1][0] if i+1<len(rows) else duration or start+4
        if not text.strip():
            events.append((start,''))
            continue
        if words:
            tokens=[(t,word.strip()) for t,word in words if word.strip()]
            if tokens:
                events.extend(tokens)
                continue
        tokens=text.split()
        span=max(.01,min(end-start,max(2,len(tokens)*.85)))
        weights=[1+min(len(word),10)*.096 for word in tokens]
        tick=start
        for word,weight in zip(tokens,weights):
            events.append((tick,word))
            tick+=span*weight/sum(weights)
    return sorted(events,key=lambda item:item[0])

@lru_cache(100)
def sprite(n):
    n=max(2,n)
    m=Image.new('L',(n*6,n*6))
    vertices=[]
    for j in range(32):
        a=2*pi*j/32
        vertices.append((3*n*(1+cos(a)**3),3*n*(1+sin(a)**3)))
    ImageDraw.Draw(m).polygon(vertices,255)
    return m.resize((n*2,n*2),Image.Resampling.LANCZOS)

@lru_cache(96)
def halo_mask(r):
    return Image.radial_gradient('L').point(lambda p:int(110*max(0,1-p/180)**2)).resize((6*r,6*r))

def sparkle(im,x,y,r,color,power):
    if hasattr(im,"star"):return im.star(x,y,r,color,power)
    r=max(2,round(r))
    x,y=round(x),round(y)
    im.paste(color,(x-3*r,y-3*r),halo_mask(r))
    im.paste(color,(x-r,y-r,x+r,y+r),sprite(r))
    if r>=5:
        r2=max(2,round(r*.44))
        im.paste('#fffdf7',(x-r2,y-r2,x+r2,y+r2),sprite(r2))

@lru_cache(160)
def label_mask(text,nominal,maxwidth):
    from cinema import glyphs,measure
    n=max(7,int(nominal*min(1,maxwidth/max(1,measure(text,nominal)))))
    return glyphs(text,n)

def label(im,text,cx,cy,px,limit,col,opacity=1,scale=1,shine=False):
    if opacity<.015 or not text:return
    if hasattr(im,"word"):return im.word(text,cx,cy,px,limit,col,opacity,scale,shine)
    mask=label_mask(text[:100],max(8,round(px)),int(limit))
    if abs(scale-1)>.002:
        mask=mask.resize((max(1,round(mask.width*scale)),max(1,round(mask.height*scale))),Image.Resampling.BICUBIC)
    x=min(im.width-mask.width-8,max(8,round(cx-mask.width/2)))
    y=round(cy-mask.height/2)
    if opacity<1:mask=mask.point(lambda a:round(a*opacity))
    pad=max(2,int(px*.16))
    shadow=ImageOps.expand(mask,pad).filter(ImageFilter.GaussianBlur(pad*.45))
    im.paste('#000005',(x-pad,y-pad+2),shadow)
    if shine:im.paste(col,(x-pad,y-pad),shadow.point(lambda v:int(v*.28)))
    im.paste(col,(x,y),mask)

@lru_cache(6)
def border(w,h):
    # Inset falloff for the traveling light along each edge.
    return Image.linear_gradient('L').point(lambda v:round(200*(1-v/255)**4)).resize((w,h))

def perimeter(im,t,colors,energy,mode=2):
    from effects import band
    w,h=im.size
    thick=max(5,round(min(w,h)*(.016+.024*energy)))
    for j in range(4):
        length=w if j%2==0 else h
        c=tuple(colors[j%2])
        x=int(((t*.117+j*.27)%1.8-.4)*length)
        a=Image.new('L',(160,1))
        a.putdata([int(18+220*max(0,1-abs(i/160-x/length)*1.8)**2) for i in range(160)])
        from PIL import ImageChops
        mask=ImageChops.multiply(a.resize((length,thick)),border(length,thick))
        ImageDraw.Draw(mask).line((0,0,length,0),185,max(1,h//670))
        if j:mask=mask.transpose([None,Image.Transpose.ROTATE_270,Image.Transpose.ROTATE_180,Image.Transpose.ROTATE_90][j])
        if mode>=3:
            c=band(*colors,mode,j,mask.size,t,energy)
        im.paste(c,[(0,0),(w-thick,0),(0,h-thick),(0,0)][j],mask)

def draw(im,t,events,pos,colors,energy,style,shuffle=0):
    w,h=im.size
    u=min(h,w*.63)
    t=pos
    i=bisect.bisect_right(events,(pos,chr(0x10ffff)))-1
    if i<0 or not events[i][1] or pos-events[i][0]>4.8:return
    start,active=events[i]
    delay=max(.06,min(.32,(events[i+1][0]-start)*.64)) if i+1<len(events) else .28
    k=ease((pos-start)/delay)
    a,b=[mix(rgb(c),(255,255,255),.26) for c in colors]
    if style==2:
        label(im,active,w/2,h*.5+u*.045*(1-k),u*.16,w*.85,mix(a,b,.5),.2+.8*k,.83+.17*k,True)
        return
    seed=tuple(word for _,word in events[:6])
    base=(i//GROUP)*GROUP
    for prev in range(i-1,base-1,-1):
        if not events[prev][1] or events[prev+1][0]-events[prev][0]>4.8:
            base=prev+1
            break
    offset=i-base
    points=pattern(seed,i//GROUP,shuffle)
    coords=[(w*x+u*.004*sin(t*.94+j),h*y+u*.005*cos(t*.8+j)) for j,(x,y) in enumerate(points)]
    d=None if hasattr(im,'connector') else ImageDraw.Draw(im,'RGBA')
    for j in range(1,offset+1):
        x,y=coords[j-1]
        ex,ey=coords[j]
        f=k if j==offset else 1
        end=(x+(ex-x)*f,y+(ey-y)*f)
        if d is None:im.connector((x,y),end,(*mix(a,b,j/10),124 if j<offset else 189),max(1,round(u/540)))
        else:d.line(((x,y),end),(*mix(a,b,j/10),124 if j<offset else 189),max(1,round(u/540)))
        if j==offset and f<1:sparkle(im,*end,u*.012,(255,255,249),1)
    for j in range(offset+1):
        x,y=coords[j]
        col=mix(a,b,j/10)
        strength=k if j==offset else 1-k if j==offset-1 else 0
        sparkle(im,x,y,u*(.012+.022*strength+.003*sin(t*3+j)),col,.6+strength*.4)
        if j<offset:
            ax,ay=coords[offset]
            ty=y+(-1 if y>h*.45 else 1)*u*.041
            crowded=abs(x-ax)<w*.195 and abs(ty-(ay+(1 if ay<h*.5 else -1)*u*.143))<u*.082
            word=events[base+j][1]
            if j==offset-1 and k<1:
                # Move one glyph texture from the highlighted position into the trail.
                start_y=y+(1 if y<h*.5 else -1)*u*.143
                mask=label_mask(word[:100],max(8,round(u*.112)),int(w*.32))
                small=label_mask(word[:100],max(8,round(u*.029)),int(w*.127))
                ratio=small.height/max(1,mask.height)
                alpha=1-(1 if crowded else .22)*k
                label(im,word,x,start_y+(ty-start_y)*k,u*.112,w*.32,
                      mix(col,(246,244,244),k),alpha,1+(ratio-1)*k,k<.5)
            elif not crowded:
                label(im,word,x,ty,u*.029,w*.127,(246,244,244),.78)
    x,y=coords[offset]
    v=.08+.92*k
    y+=(1 if y<h*.5 else -1)*u*(.143+.036*(1-v))
    label(im,active,x,y,u*.112,w*.32,mix(a,b,offset/10),v,.74+.26*v,True)
