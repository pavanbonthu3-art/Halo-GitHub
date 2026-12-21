"""Optional local playlist builder. Run separately from the overlay."""
from pathlib import Path
from urllib.error import HTTPError
import time,sys
import catalog
from lyrics import lookup
def collect(path):
    pending=[]
    lines=Path(path).read_text(encoding='utf-8-sig').splitlines()
    for i,line in enumerate(lines,1):
        if not line.strip() or line.startswith('#'):continue
        title,_,artist=line.partition('|')
        try:
            rows,status=lookup(title.strip(),artist.strip(),0)
        except HTTPError as ex:
            if ex.code==429:
                print('Rate limited. Retry later. Existing tracks are saved.')
                pending.extend(lines[i-1:])
                break
            rows,status=[],'HTTP '+str(ex.code)
        except Exception as ex:
            rows,status=[],str(ex)
        if not rows:pending.append(line)
        print(f'{i}/{len(lines)} {title} - {status}',flush=True)
        if status!='Offline':time.sleep(1.6)
    (catalog.DB.parent/'unmatched.txt').write_text('\n'.join(pending),encoding='utf-8')
    print(catalog.count(),'saved tracks in',catalog.DB)
    print(len(pending),'unmatched or pending. See unmatched.txt in the same folder.')
if __name__=='__main__':
    import catalog
    catalog.seed()
    catalog.count()
    path=Path(sys.argv[1]) if len(sys.argv)>1 else catalog.ROOT/'starter.txt'
    if path.suffix.lower() in ('.sqlite3','.sqlite','.db'):catalog.import_dump(path)
    else:collect(path)
