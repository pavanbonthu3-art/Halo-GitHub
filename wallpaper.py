"""File-only wallpaper decoder. Audio streams are never played."""
from pathlib import Path
from PIL import Image,ImageOps
from functools import lru_cache
from math import sin,cos,pi
import time

MOVIES={'.mp4','.webm','.mov','.mkv','.gif','.m4v'}
class Loop:
    def __init__(self,path,size):
        self.path=str(Path(path).resolve(strict=True))
        self.size=size
        self.movie=Path(path).suffix.lower() in MOVIES
        self.handle=None
        self.start=None
        if self.movie:
            self.open()
        else:
            with Image.open(path) as src:
                self.base=ImageOps.fit(ImageOps.exif_transpose(src).convert('RGB'),
                             tuple(int(x*1.09) for x in size),Image.Resampling.LANCZOS).point(lambda v:round(v*.63))
    def open(self):
        import av
        self.close()
        self.handle=av.open(self.path,options={'protocol_whitelist':'file','ignore_loop':'1'})
        try:
            stream=self.handle.streams.video[0]
            self.frames=self.handle.decode(stream)
            self.step=1/float(stream.average_rate or 25)
            self.first=next(self.frames)
            self.offset=self.first.time or 0
            self.pic=self.convert(self.first)
            self.current=0.
            self.advance()
        except Exception:
            self.close()
            raise
    def advance(self):
        self.next=next(self.frames,None)
        if self.next is None:
            self.due=self.current+(float(self.first.duration*self.first.time_base) if self.first.duration and self.first.time_base else self.step)
        else:
            pts=self.next.time
            self.due=pts-self.offset if pts is not None and pts-self.offset>self.current else self.current+self.step
    def convert(self,f):
        w,h=self.size
        scale=max(w/f.width,h/f.height)
        img=f.to_image(width=max(w,round(f.width*scale)),height=max(h,round(f.height*scale)))
        x=(img.width-w)//2
        y=(img.height-h)//2
        return img.crop((x,y,x+w,y+h)).point(lambda v:round(v*.64))
    def frame(self,t):
        if not self.movie:
            phase=2*pi*t/18
            w,h=self.size
            x=round((self.base.width-w)*(.5+.5*sin(phase)))
            y=round((self.base.height-h)*(.5+.5*cos(phase)))
            return self.base.crop((x,y,x+w,y+h))
        if self.start is None:self.start=t
        elapsed=t-self.start
        if elapsed<self.current:
            self.open()
            self.start=t
            elapsed=0
        changed=False
        for _ in range(60):
            if elapsed+1e-6<self.due:break
            if self.next is None:
                elapsed%=max(self.due,.001)
                self.start=t-elapsed
                self.open()
                changed=False
                continue
            self.current=self.due
            self.first=self.next
            self.advance()
            changed=True
        if changed:self.pic=self.convert(self.first)
        return self.pic.copy()
    def close(self):
        if self.handle is not None:self.handle.close()
        self.handle=None

@lru_cache(3)
def thumbnail(path,size):
    src=Loop(path,size)
    try:return src.frame(0)
    finally:src.close()

def choose(parent,settings,video_only=False):
    from tkinter import filedialog,messagebox
    videos=('Videos','*.mp4 *.mov *.mkv *.webm *.m4v *.gif')
    photos=('Photos','*.png *.jpg *.jpeg *.webp *.bmp')
    filters=[videos] if video_only else [('Videos and photos',videos[1]+' '+photos[1]),videos,photos]
    path=filedialog.askopenfilename(parent=parent,title='Choose a looping video' if video_only else 'Choose a wallpaper',filetypes=filters)
    if not path:return False
    try:
        thumbnail.cache_clear()
        thumbnail(path,(512,288))
    except Exception as err:
        messagebox.showwarning('Halo','Could not read this background. Try an H.264 MP4, GIF or JPG.\n'+str(err),parent=parent)
        return False
    settings.update(scene=4,wallpaper=path)
    return True
