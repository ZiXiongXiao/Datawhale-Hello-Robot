from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time,hashlib
src=Path('/root/gpufree-data/hello-robot/chapter14/checkpoints')
out=Path('/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/cache14')
def copy(f):
 p=out/f.relative_to(src)
 p.parent.mkdir(exist_ok=True,parents=True)
 size=f.stat().st_size
 if p.is_file() and p.stat().st_size==size: return
 for i in range(5):
  try:
   with f.open('rb') as a, p.open('ab') as b:
    a.seek(b.tell())
    while True:
     d=a.read(4*1024*1024)
     if not d:break
     b.write(d)
   assert p.stat().st_size==size
   print('ok',p.name,size,flush=True)
   return
  except OSError as e: print(str(e),flush=True);time.sleep(2)
 raise RuntimeError(f)
with ThreadPoolExecutor(4) as pool:
 list(pool.map(copy,[p for p in src.rglob('*') if p.is_file() and '.relay.' not in p.name]))
