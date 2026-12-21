"""Windows Core Audio peak meter and click-through layered windows."""
import ctypes as c
from ctypes import wintypes as w
from uuid import UUID
from PIL import Image

user, gdi, ole = c.windll.user32, c.windll.gdi32, c.windll.ole32
P, I, D = c.c_void_p, c.c_int, c.c_uint32
def api(lib, name, result, *args):
    f = getattr(lib, name)
    f.argtypes, f.restype = args, result
    return f

def guid(s):
    return c.create_string_buffer(UUID(s).bytes_le,16)

def invoke(obj, slot, *args):
    vtable = c.cast(obj,c.POINTER(c.POINTER(P))).contents
    f = c.WINFUNCTYPE(I,P,*[t for t,v in args])(vtable[slot])
    hr = f(obj,*[v for t,v in args])
    if hr < 0:
        raise OSError(hex(hr & 0xffffffff))

ole.CoInitialize(None)
create = api(ole,'CoCreateInstance',I,P,P,D,P,P)
class Meter:
    def __init__(self):
        self.meter = P()
        enum, device = P(), P()
        try:
            hr=create(guid('BCDE0395-E52F-467C-8E3D-C4579291692E'),None,1,
                      guid('A95664D2-9614-4F35-A746-DE8DB63617E6'),c.byref(enum))
            if hr<0: raise OSError('Audio service unavailable')
            invoke(enum,4,(I,0),(I,1),(P,c.byref(device)))
            invoke(device,3,(P,guid('C02216F6-8C67-4B5B-9D00-D008E73E0064')),
                   (D,23),(P,None),(P,c.byref(self.meter)))
        finally:
            if device: invoke(device,2)
            if enum: invoke(enum,2)
    def read(self):
        level=c.c_float()
        invoke(self.meter,3,(P,c.byref(level)))
        return level.value
    def close(self):
        if self.meter:
            invoke(self.meter,2)
            self.meter=P()

window=api(user,'CreateWindowExW',P,D,w.LPCWSTR,w.LPCWSTR,D,I,I,I,I,P,P,P,P)
destroy=api(user,'DestroyWindow',I,P)
show=api(user,'ShowWindow',I,P,I)
update=api(user,'UpdateLayeredWindow',I,P,P,P,P,P,P,D,P,D)
newdc=api(gdi,'CreateCompatibleDC',P,P)
dib=api(gdi,'CreateDIBSection',P,P,P,D,P,P,D)
select=api(gdi,'SelectObject',P,P,P)
delete=api(gdi,'DeleteObject',I,P)
deletedc=api(gdi,'DeleteDC',I,P)
class Strip:
    def __init__(self, x,y,image):
        self.pos=w.POINT(x,y)
        self.size=w.SIZE(*image.size)
        self.origin=w.POINT()
        self.h=window(0x080800A8,'STATIC','',0x80000000,x,y,*image.size,None,None,None,None)
        if not self.h: raise c.WinError()
        self.dc=newdc(None)
        info=(I*11)(40,image.width,-image.height,0x200001)
        data=P()
        self.bmp=dib(self.dc,info,0,c.byref(data),None,0)
        if not data:
            deletedc(self.dc)
            destroy(self.h)
            raise c.WinError()
        self.old=select(self.dc,self.bmp)
        self.data=data
        self.upload(image)
        self.visible=False
    def upload(self,image):
        if image.size!=(self.size.cx,self.size.cy):raise ValueError('Invalid strip dimensions')
        r,g,b,a=image.convert('RGBa').split()
        pixels=Image.merge('RGBA',(b,g,r,a)).tobytes()
        c.memmove(self.data,pixels,len(pixels))
    def light(self,alpha):
        blend=(c.c_ubyte*4)(0,0,alpha,1)
        if not update(self.h,None,c.byref(self.pos),c.byref(self.size),self.dc,
                      c.byref(self.origin),0,blend,2): raise c.WinError()
        if not self.visible:
            show(self.h,4)
            self.visible=True
    def close(self):
        destroy(self.h)
        select(self.dc,self.old)
        delete(self.bmp)
        deletedc(self.dc)

def displays():
    items=[]
    callback=c.WINFUNCTYPE(I,P,P,c.POINTER(w.RECT),P)
    @callback
    def add(mon,dc,rect,param):
        r=rect.contents
        items.append((r.left,r.top,r.right-r.left,r.bottom-r.top))
        return 1
    user.EnumDisplayMonitors(None,None,add,0)
    return sorted(items,key=lambda r:r[:2]!=(0,0))

try: user.SetProcessDpiAwarenessContext(P(-4))
except AttributeError: user.SetProcessDPIAware()
