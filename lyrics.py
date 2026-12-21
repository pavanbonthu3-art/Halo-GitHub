"""LRCLIB lookup, synchronized rows and Windows playback monitoring."""
import asyncio, bisect, json, math, re, time, threading, urllib.parse, urllib.request
from datetime import datetime,timezone
import catalog
from queue import SimpleQueue,Empty
from difflib import SequenceMatcher
from PIL import Image,ImageDraw,ImageFont
import os
from telugu import roman as latin,display_row,font_runs as runs
from art import font
import tkinter as tk

def unique_rows(rows):
    """Collapse duplicate timing records, keeping genuine repeats later."""
    selected={}
    for t,text,words in rows:
        key=(t,text.strip())
        if key not in selected or len(words)>len(selected[key][2]):
            selected[key]=(t,text,tuple(dict.fromkeys(words)))
    return sorted(selected.values(),key=lambda r:r[0])

def parse(record):
    if record.get('hasWordSync') and record.get('lyricsfile'):
        try:import yaml
        except ImportError:return parse({"syncedLyrics":record.get("syncedLyrics")})
        try:
            rows=[]
            for line in yaml.safe_load(record['lyricsfile'])['lines']:
                words=tuple((w['start_ms']/1000,w['text']) for w in (line.get('words') or []))
                rows.append((line['start_ms']/1000,line.get('text',''),words))
            if rows and any(r[2] for r in rows):return unique_rows(rows)
        except (KeyError,ValueError,TypeError,AttributeError,yaml.YAMLError,RecursionError):
            pass
    src=record.get('syncedLyrics') or ''
    offset=re.search(r'\[offset:([+-]?\d+)\]',src,re.I)
    correction=int(offset[1])/1000 if offset else 0
    tag=re.compile(r'\[(\d+):(\d{1,2}(?:[.:]\d+)?)\]')
    rows=[]
    for line in src.splitlines():
        for minute,sec in tag.findall(line):
            rows.append((60*int(minute)+float(sec.replace(':','.'))-correction,tag.sub('',line).strip(),()))
    return unique_rows(rows)

def clean(s):
    return catalog.norm(latin(s))

def select(records,title,artist,duration,details=False):
    ranked=[]
    for r in records:
        match=lambda x,y:SequenceMatcher(None,clean(x),clean(y)).ratio()
        score=match(catalog.trim(title),catalog.trim(r['trackName']))
        if score<.76:continue
        if artist:
            other=match(artist,r['artistName'])
            if other<.55 and clean(artist) not in clean(r['artistName']):continue
            score+=other
        if duration and r.get('duration'):
            delta=abs(r['duration']-duration)
            if delta>max(7,duration*.04):continue
            score-=delta*.045
        score+=.025*bool(r.get('hasWordSync'))
        ranked.append((score,r))
    for _,r in sorted(ranked,key=lambda v:-v[0]):
        rows=parse(r)
        if rows:return (rows,r) if details else rows
    return []

def lookup(title,artist,duration,offline=True):
    title=catalog.trim(title)
    artist=re.sub(r' - Topic$','',artist,flags=re.I)
    if artist and title.casefold().startswith(artist.casefold()+' - '):title=title[len(artist)+3:]
    rows=catalog.find(title,artist,duration) if offline else []
    if rows:return unique_rows(rows),'Offline'
    found=[]
    queries=[(title,artist),(latin(title),latin(artist))]
    if artist:queries.append((latin(title),''))
    for name,who in dict.fromkeys(queries):
        if not name.strip():continue
        params={'track_name':name}
        if who:params['artist_name']=who
        url='https://lrclib.net/api/search?'+urllib.parse.urlencode(params)
        req=urllib.request.Request(url,headers={'User-Agent':'Halo Desktop v2.1 (Windows lyrics overlay)'})
        with urllib.request.urlopen(req,timeout=10) as response:
            records=json.load(response)
        found=select(records,title,artist,duration,True)
        if found:break
    if not found:return [],'Missing'
    rows,record=found
    if offline:catalog.save(title,artist or record['artistName'],duration or record.get('duration'),rows,'LRCLIB '+str(record.get('id','')))
    return rows,'LRCLIB'

def position(pos,age,rate,duration):
    return max(0,min(duration or math.inf,pos+max(0,age)*rate))

async def monitor(out,stop):
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status
    manager=await Manager.request_async()
    previous=None
    while not stop.is_set():
        session=manager.get_current_session()
        event=None
        if session:
            meta=await session.try_get_media_properties_async()
            info=session.get_playback_info()
            t=session.get_timeline_properties()
            if meta and meta.title and info and t:
                duration=round(t.end_time.total_seconds())
                stamp=t.last_updated_time
                age=(datetime.now(timezone.utc)-stamp.replace(tzinfo=stamp.tzinfo or timezone.utc)).total_seconds()
                rate=(info.playback_rate or 1) if info.playback_status==Status.PLAYING else 0
                pos=position(t.position.total_seconds(),age if age<86400 else 0,rate,duration)
                event=((meta.title.strip(),(meta.artist or '').strip(),duration),pos,rate,time.monotonic())
        out.put(('media',event))
        key=event[0] if event else None
        if previous!=key:
            previous=key
            cover=None
            if event:
                try:
                    from winrt.windows.storage.streams import DataReader
                    import io
                    stream=await meta.thumbnail.open_read_async()
                    if 0<stream.size<12000000:
                        reader=DataReader(stream.get_input_stream_at(0))
                        n=await reader.load_async(stream.size)
                        raw=bytearray(n)
                        reader.read_bytes(raw)
                        cover=Image.open(io.BytesIO(raw)).convert('RGB')
                        cover.thumbnail((600,600))
                except Exception:pass
            out.put(('cover',cover))
        await asyncio.sleep(.65)

def watch(out,stop):
    while not stop.is_set():
        try:asyncio.run(monitor(out,stop))
        except Exception:
            out.put(('error',None))
            stop.wait(5)

def caption(rows,index,count,width,height,color):
    image=Image.new('RGBA',(width,height))
    d=ImageDraw.Draw(image)
    _,text,words=rows[index]
    if not text:return image
    if words:text=''.join(w[1] for w in words)
    size=round(height*.34)
    def measure(value,n):
        return sum(d.textlength(chunk,font=f) for chunk,f in runs(value,n))
    size=max(10,int(size*min(1,(width-64)/max(1,measure(text,size)))))
    w=measure(text,size)
    x=(width-w)/2
    y=height//2
    d.rounded_rectangle((max(0,x-26),4,min(width-1,width-x+26),height-5),height//3,(12,11,21,206))
    def draw_line(canvas,fill):
        left=x
        for chunk,f in runs(text,size):
            canvas.text((left,y),chunk,font=f,anchor='lm',fill=fill)
            left+=canvas.textlength(chunk,font=f)
    draw_line(d,'#fdfaff')
    if words and count:
        layer=Image.new('RGBA',image.size)
        draw_line(ImageDraw.Draw(layer),color)
        end=round(x+measure(''.join(v for _,v in words[:count]),size))
        image.alpha_composite(layer.crop((0,0,max(1,min(width,end)),height)))
    return image

class Lyrics:
    def __init__(self,app):
        self.app=app
        self.out=SimpleQueue()
        self.stop=threading.Event()
        self.cover=None
        self.on=False
        self.overlay=self.track=self.media=self.last=None
        self.raw=[]
        self.rows=[]
        self.times=[]
        self.offset=0
        self.version=0
        self.message='Enable lyrics to follow your player'
        self.manual=False
        self.pos=self.rate=self.stamp=0
        self.app.root.after(60,self.update)
    def reset(self):
        self.version+=1
        self.raw=[]
        self.rows=[]
        self.times=[]
        self.track=None
        self.hide()
    def monitor_player(self):
        threading.Thread(target=watch,args=(self.out,self.stop),daemon=True).start()
    def toggle(self):
        self.on=not self.on
        self.reset()
        self.manual=False
        self.message='Waiting for a player…' if self.on else 'Enable lyrics to follow your player'
        if self.on and self.media:
            key,self.pos,self.rate,self.stamp=self.media
            self.fetch(key)
        self.app.paint()
    def hide(self):
        if self.overlay:self.overlay.close()
        self.overlay=self.last=None
    def fetch(self,key):
        self.reset()
        self.track=key
        offline=self.app.s.get('offline',False)
        self.message='Checking saved lyrics…' if offline else 'Searching LRCLIB…'
        self.offset=0
        version=self.version
        out=self.out
        def run():
            try:
                rows,source=lookup(*key,offline=offline)
                msg=source+' • '+('Word sync' if any(r[2] for r in rows) else 'Line sync') if rows else 'No timed lyrics found'
            except Exception:
                rows,msg=[],'Lookup failed • retry in Search'
            out.put(('lyrics',(version,rows,msg)))
        threading.Thread(target=run,daemon=True).start()
    def clock(self):
        return position(self.pos,time.monotonic()-self.stamp,self.rate,0)
    def update(self):
        import native
        while True:
            try:kind,data=self.out.get_nowait()
            except Empty:break
            if kind=='cover':
                self.cover=data
                continue
            if kind=='lyrics':
                version,rows,msg=data
                if version!=self.version:continue
                self.raw=rows
                self.rows=[display_row(row,self.app.s.get("roman",True)) for row in rows]
                self.times=[r[0] for r in rows]
                self.message=msg
            else:
                self.media=data
                if not self.on:continue
                if self.manual:
                    if self.follow is None:continue
                    if data is None:
                        self.rate=0
                        continue
                    if data[0]==self.follow:
                        _,self.pos,self.rate,self.stamp=data
                        continue
                    self.manual=False
                if not data:
                    if self.track:self.reset()
                    self.message='Use Search • player unavailable' if kind=='error' else 'Waiting for a player…'
                    continue
                key,self.pos,self.rate,self.stamp=data
                if key!=self.track:self.fetch(key)

        now=self.clock()+self.offset
        i=bisect.bisect_right(self.times,now)-1
        if getattr(self.app,"cinema",None) is not None or not self.on or i<0 or not self.rate or not self.rows[i][1] or now-self.times[i]>25:
            self.hide()
        else:
            count=sum(t<=now for t,_ in self.rows[i][2])
            s=self.app.s
            screen=self.app.screens[s['display']]
            token=i,count,screen,s['colors'][1]
            if token!=self.last:
                x,y,w,h=screen
                width,height=int(w*.86),max(62,min(168,int(h*.096)))
                image=caption(self.rows,i,count,width,height,token[-1])
                overlay=native.Strip(x+(w-width)//2,y+int(.79*h),image)
                overlay.light(0)
                if i!=(self.last or (-1,))[0]:self.fade=time.monotonic()
                self.hide()
                self.overlay=overlay
                self.last=token
                self.opacity=0
            alpha=min(255,int((time.monotonic()-self.fade)*1800))
            if alpha!=self.opacity:
                self.overlay.light(alpha)
                self.opacity=alpha
        self.app.root.after(45 if self.on else 250,self.update)
    def dialog(self):
        from tkinter import ttk
        if not self.on:self.toggle()
        win=tk.Toplevel(self.app.root)
        win.title('Halo • LRCLIB')
        win.resizable(False,False)
        box=ttk.Frame(win,padding=18)
        box.pack()
        roman=tk.BooleanVar(value=self.app.s.get("roman",True))
        def change_script():
            self.app.s["roman"]=roman.get()
            self.rows=[display_row(row,roman.get()) for row in self.raw]
            self.hide()
        ttk.Checkbutton(box,text="Show lyrics in English letters (automatic)",variable=roman,
                        command=change_script).grid(row=7,column=0,columnspan=3,pady=6,sticky="w")
        ttk.Label(box,text='Telugu  •  Hindi  •  Tamil  •  Malayalam  •  Kannada',foreground='#56545f').grid(row=10,column=0,columnspan=3,pady=4)
        track=self.track or ('','',0)
        title,artist=tk.StringVar(value=track[0]),tk.StringVar(value=track[1])
        for i,(label,var) in enumerate([('Song title',title),('Artist',artist)]):
            ttk.Label(box,text=label).grid(row=i,column=0,sticky='w')
            ttk.Entry(box,textvariable=var,width=36).grid(row=i,column=1,columnspan=2,pady=5)
        status=ttk.Label(box,wraplength=345)
        status.grid(row=3,column=0,columnspan=3,pady=12)
        def search():
            if not title.get().strip():return
            self.manual=True
            self.follow=self.media[0] if self.media else None
            self.pos=self.rate=0
            if self.media:_,self.pos,self.rate,self.stamp=self.media
            self.fetch((title.get().strip(),artist.get().strip(),0))
        def auto():
            self.manual=False
            self.reset()
            self.message='Waiting for a player…'
        def start():
            self.manual=True
            self.follow=None
            self.pos=0
            self.rate=1
            self.stamp=time.monotonic()
        def pause():
            self.manual=True
            self.follow=None
            self.pos=self.clock()
            self.rate=0 if self.rate else 1
            self.stamp=time.monotonic()
        def adjust(v):self.offset=round(self.offset+v,2)
        for i,(label,cmd) in enumerate([('Search',search),('Auto detect',auto),('Close',win.destroy),
                ('Start at 0:00',start),('Pause / resume',pause),('Reset offset',lambda:adjust(-self.offset)),
                ('Earlier 0.5s',lambda:adjust(.5)),('Later 0.5s',lambda:adjust(-.5))]):
            ttk.Button(box,text=label,command=cmd).grid(row=2+i//3+(i>=3),column=i%3,padx=3,pady=4,sticky='ew')
        ttk.Label(box,text='Search follows the current player when available.\nFor manual timing, press Start at 0:00 as your song begins.').grid(row=6,column=0,columnspan=3,pady=8)
        from tkinter import filedialog,messagebox
        def bulk():
            paths=filedialog.askopenfilenames(parent=win,title="Import timed lyrics",filetypes=[("LRC files","*.lrc")])
            if not paths:return
            self.app.s['offline']=True
            offline.set(True)
            n=0
            for path in paths:
                try:n+=int(catalog.import_lrc(path))
                except (OSError,ValueError):pass
            messagebox.showinfo("Halo",f"Imported {n} of {len(paths)} files. {catalog.count()} saved tracks.",parent=win)
            if self.track:self.fetch(self.track)
        ttk.Button(box,text='Import LRC',command=bulk).grid(row=8,column=0,pady=8)
        ttk.Button(box,text='Open folder',command=lambda:(catalog.DB.parent.mkdir(exist_ok=True,parents=True),os.startfile(str(catalog.DB.parent)))).grid(row=8,column=1)
        saved=ttk.Label(box)
        saved.grid(row=8,column=2)
        offline=tk.BooleanVar(value=self.app.s.get('offline',False))
        def set_library():
            self.app.s['offline']=offline.get()
            if self.track:self.fetch(self.track)
        ttk.Checkbutton(box,text='Use offline library and save new matches',variable=offline,command=set_library).grid(row=9,column=0,columnspan=3,pady=6)
        def totals():
            saved.configure(text=str(catalog.count())+' saved' if offline.get() else 'Online only')
            win.after(3000,totals)
        totals()
        def refresh():
            status.configure(text='%s   •   %d:%02d   •   offset %+.1fs' % (self.message,self.clock()//60,self.clock()%60,self.offset))
            win.after(250,refresh)
        refresh()
        win.transient(self.app.root)
        win.grab_set()
