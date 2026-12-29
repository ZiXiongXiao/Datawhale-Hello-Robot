from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time
src=Path('/root/gpufree-data/hello-robot')
def warm(pair):
 p,pos=pair
 for attempt in range(4):
  try:
   with p.open('rb') as a:
    a.seek(pos)
    for i in range(32):
     if not a.read(4<<20):break
   print(time.strftime('%H:%M:%S'),p.name,pos,flush=True)
   return
  except OSError as e: print(e,flush=True);time.sleep(2)
with ThreadPoolExecutor(6) as pool:
 pairs=[]
 for p in sorted((src/'chapter14/checkpoints').rglob('*'))+list((src/'chapter13').rglob('*.pt'))+list((src/'chapter13').rglob('*.safetensors')):
  if not p.is_file() or '.relay' in p.name or p.stat().st_size<10000000:continue
  cached=Path('cache14')/p.relative_to(src/'chapter14/checkpoints') if 'chapter14' in str(p) else Path('no')
  pos=cached.stat().st_size if cached.exists() else 0
  for offset in range(pos+(128<<20 if pos else 0),p.stat().st_size,128<<20):pairs.append((p,offset))
 list(pool.map(warm,pairs))
