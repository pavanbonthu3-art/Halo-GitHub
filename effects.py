from PIL import Image
from math import tau,sin,cos
from colorsys import hsv_to_rgb
from art import mix

def color(a,b,mode,p,t,power):
    f=p*tau
    if mode<=2:return mix(a,b,.5-.5*cos(f))
    if mode==3:return mix(a,b,.5+.5*sin(f*2-t*2))
    if mode==4:return tuple(round(v*255) for v in hsv_to_rgb((p-t*.109)%1,.78,1))
    if mode==5:
        gap=(t*.24-p)%1
        return mix((0,0,0),mix(a,b,gap),.05+.95*max(0,1-gap*2)**3)
    if mode==6:return mix(a,b,.5+.5*sin(t*1.35))
    if mode==7:
        v=.5+.5*sin(f*4-t*2.8+1.8*sin(t+f))
        return mix((0,0,0),mix(a,b,v),.27+.73*v)
    if mode==8:
        v=.5+.5*cos(f*2-t*2.1-power*1.8)
        return mix(a,b,v)
    return mix((0,0,0),mix(a,b,.5+.5*cos(f+t)),.18+.82*max(0,cos(f*3+t))**5)

def band(a,b,mode,side,size,t,power):
    strip=Image.new('RGB',(64,1))
    strip.putdata([color(a,b,mode,(side+i/63)/4,t,power) for i in range(64)])
    if side:strip=strip.transpose([None,Image.Transpose.ROTATE_270,Image.Transpose.ROTATE_180,Image.Transpose.ROTATE_90][side])
    return strip.resize(size,Image.Resampling.BILINEAR)
