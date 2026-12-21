"""Offline index for synchronized songs. No network access in this module."""
import os,sqlite3,re,json,unicodedata
from contextlib import closing
from pathlib import Path
from telugu import roman
ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv('LOCALAPPDATA',Path.home()))/'Halo'/'TeluguLyrics.sqlite3'
def norm(s):
    s=unicodedata.normalize('NFC',s).casefold()
    return ' '.join(''.join(c if unicodedata.category(c)[0] in 'LMN' else ' ' for c in s).split())
def trim(s):
    return re.sub(r"""\s*[(\[]\s*(?:from\s+[^)\]]+|telugu|(?:official\s+)?(?:music video|video|audio|lyrics?|lyrical video|lyric video|visualizer))\s*[)\]]""",'',s,flags=re.I).strip()
def key(s):return norm(roman(trim(s)))
def seed():
    import shutil
    DB.parent.mkdir(exist_ok=True,parents=True)
    if not DB.exists():
        try:
            with (ROOT/'TeluguLyrics.sqlite3').open('rb') as src,DB.open('xb') as dst:
                shutil.copyfileobj(src,dst)
        except FileExistsError:pass

def connect():
    DB.parent.mkdir(exist_ok=True,parents=True)
    con=sqlite3.connect(DB,timeout=8)
    con.execute('''CREATE TABLE IF NOT EXISTS tracks(
        title TEXT,artist TEXT,seconds INTEGER,source TEXT,timed_json TEXT,
        title_key TEXT,artist_key TEXT,PRIMARY KEY(title_key,artist_key,seconds))''')
    return con
def save(title,artist,duration,rows,source):
    if not key(title) or not rows or not any(line.strip() for _,line,_ in rows):return False
    with closing(connect()) as con, con:
        con.execute('INSERT OR REPLACE INTO tracks VALUES(?,?,?,?,?,?,?)',
            (title,artist,round(duration or 0),source,json.dumps(rows,ensure_ascii=False),key(title),norm(artist)))
    return True
def find(title,artist,duration):
    with closing(connect()) as con:
        candidates=con.execute('SELECT artist_key,seconds,timed_json FROM tracks WHERE title_key=?',(key(title),)).fetchall()
    matches=[]
    who=norm(artist)
    for name,length,payload in candidates:
        diff=abs(length-duration) if duration and length else None
        if diff is not None and diff>max(7,duration*.04):continue
        if who and name and who!=name and not (' '+who+' ' in ' '+name+' ' or ' '+name+' ' in ' '+who+' '):continue
        matches.append(((int(not who or name!=who),diff if diff is not None else 1000),payload))
    matches.sort(key=lambda x:x[0])
    if not matches or len(matches)>1 and matches[0][0]==matches[1][0]:return []
    return [(t,line,tuple(map(tuple,words))) for t,line,words in json.loads(matches[0][1])]
def count():
    with closing(connect()) as con:return con.execute('SELECT COUNT(*) FROM tracks').fetchone()[0]
def import_lrc(path):
    from lyrics import parse
    path=Path(path)
    data=path.read_text(encoding='utf-8-sig')
    def field(tag,default):
        m=re.search(r'\['+tag+r':([^\]]*)\]',data,re.I)
        return m[1].strip() if m else default
    artist,_,name=path.stem.rpartition(' - ')
    return save(field('ti',name),field('ar',artist),0,parse({'syncedLyrics':data}),'LRC')

def import_dump(path):
    """Read classic LRCLIB-style SQLite exports in bounded memory."""
    from lyrics import parse
    from telugu import TELUGU
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as src:
        src.execute('PRAGMA trusted_schema=OFF')
        def columns(table):return {r[1] for r in src.execute('PRAGMA table_info('+table+')')}
        tracks=columns('tracks')
        lyrics=columns('lyrics')
        title=next((f for f in ('name','track_name','title') if f in tracks),None)
        artist=next((f for f in ('artist_name','artist') if f in tracks),None)
        sync=next((f for f in ('synced_lyrics','synced') if f in lyrics),None)
        if not title or not artist or not sync or 'track_id' not in lyrics:
            raise ValueError('Unsupported database. Use a classic tracks + lyrics SQLite export.')
        duration='t.duration' if 'duration' in tracks else '0'
        sql=f'SELECT t.{title},t.{artist},{duration},l.{sync} FROM lyrics l JOIN tracks t ON t.id=l.track_id WHERE l.{sync} IS NOT NULL'
        n=0
        for i,(name,who,length,text) in enumerate(src.execute(sql),1):
            if not i%50000:print(i,'rows scanned,',n,'Telugu entries imported',flush=True)
            if not name or not isinstance(text,str) or not TELUGU.search(text):continue
            rows=parse({'syncedLyrics':text})
            if save(name,who or '',float(length or 0),rows,'SQLite import'):n+=1
        print('Finished.',n,'entries imported.')
