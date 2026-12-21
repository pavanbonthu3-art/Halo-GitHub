from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageOps,ImageFilter
import random,math,os
from functools import lru_cache
from datetime import datetime

palettes=[
 ('Champagne','#ffd998','#fff4d6'),('Arcade','#ff3798','#00eeff'),('Aurora','#00f9bc','#7575ff'),
 ('Solar flare','#ff492f','#ffc547'),('Glacier','#63c9ff','#e1faff'),('Orchid','#ab6bff','#ff91db'),
 ('Radioactive','#a8ff2b','#00daa7'),('Afterglow','#ff8664','#ae45ff'),('Lagoon','#228fff','#52ffe1'),
 ('Cherry','#ff2159','#ff8b9a'),('Lavender','#a799ff','#ebccff'),('Supernova','#ffb83e','#f124b6'),
 ('Jade','#00df82','#9affcf'),('Cobalt','#4462ff','#00d9ff'),('Pearl','#b1bac9','#ffffff'),
 ('Peach','#ff9792','#ffe8ac'),('Cosmos','#824aff','#43edff'),('Velvet','#e9507e','#722dff')]
modes=['Steady','Breathe','Music sync','Wave','Rainbow','Comet','Color shift','Aurora','Beat sweep','Triple orbit']
def rgb(s):return bytes.fromhex(s[1:])
def mix(a,b,v):return tuple(round(x+(y-x)*v) for x,y in zip(a,b))
def gradient(w,h,a,b):
    ramp=Image.linear_gradient('L').rotate(90).resize((w,h))
    return ImageOps.colorize(ramp,a,b)

def strips(w,h,a,b,thick,glow):
    depth=min(thick+glow+1,min(w,h)//3)
    profile=Image.new('L',(1,depth))
    profile.putdata([255 if i<thick else round(221*(1-(i-thick)/max(glow,1))**3)
                     for i in range(depth)])
    for bottom in (False,True):
        alpha=profile.resize((w,depth))
        side=profile.transpose(Image.Transpose.TRANSPOSE)
        for right in (False,True):
            x=w-depth if right else 0
            corner=ImageChops.lighter(alpha.crop((x,0,x+depth,depth)),
                                      (ImageOps.mirror(side) if right else side).resize((depth,depth)))
            alpha.paste(corner,(x,0))
        band=gradient(w,depth,a,b)
        band.putalpha(ImageOps.flip(alpha) if bottom else alpha)
        yield 0,h-depth if bottom else 0,band
    for right in (False,True):
        edge=gradient(w,1,a,b).crop((w-depth,0,w,1) if right else (0,0,depth,1))
        band=edge.resize((depth,h-2*depth))
        band.putalpha((ImageOps.mirror(side) if right else side).resize(band.size))
        yield w-depth if right else 0,depth,band

@lru_cache(8)
def scene(a,b):
    W,H=880,320
    rng=random.Random(68)
    bg=Image.new('RGB',(W,H))
    dr=ImageDraw.Draw(bg)
    for y in range(H):
        t=y/H
        dr.line((0,y,W,y),fill=mix((8,9,29),mix(rgb(a),rgb(b),.52),t**1.55))
    haze=Image.radial_gradient('L').resize((1140,420))
    bg.paste(b,(-10,48,1130,468),haze.point(lambda p:int(210*(1-p/255)**2)))
    for _ in range(330):
        x,y=rng.randrange(W),rng.randrange(200)
        dr.point((x,y),fill=mix(bg.getpixel((x,y)),(255,255,255),rng.random()*.8))
    for j in range(6):
        height=164+j*23
        noise=[0.]*W
        for step in (150,64,30,14,6,2):
            v=rng.uniform(-1,1)
            for x in range(0,W,step):
                end=rng.uniform(-1,1)
                for i in range(min(step,W-x)):
                    noise[x+i]+=(v+(end-v)*i/step)*step**.79*.63
                v=end
        points=[(x,height+noise[x]+48*math.sin(math.pi*x/W)-32*abs(x/W-.5)) for x in range(W)]
        dr.polygon([(0,H)]+points+[(W,H)],fill=mix(mix(rgb(a),rgb(b),.35),(6,7,17),.43+.11*j))
    return bg

@lru_cache(60)
def font(size,bold=False):
    name='segoeuib.ttf' if bold else 'segoeui.ttf'
    path=os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts',name)
    return ImageFont.truetype(path if os.path.isfile(path) else ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'),size)
BG='#060509'
sliders=[('Thickness','width',1,18,' px'),('Glow','glow',0,160,' px'),('Brightness','brightness',1,100,'%')]
