import os, json, time, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
base = Path('/root/gpufree-data/hello-robot')
src = base / 'chapter13/Qwen3-VL-4B-Instruct'
files = json.loads((base/'test_logs/download_manifest.json').read_text())[0]['files']
out = Path('/dev/shm/task4-qwen13')
out.mkdir(exist_ok=True,mode=0o700)
def transfer(name,start,size):
    source = src/name
    partial = Path('cache13')/name
    if partial.is_file() and partial.stat().st_size>=start+size: source=partial
    for attempt in range(5):
        try:
            with source.open('rb') as f, (out/name).open('r+b') as g:
                f.seek(start)
                g.seek(start)
                pos=0
                while pos<size:
                    buf=f.read(min(4194304,size-pos))
                    if not buf: raise IOError('short read')
                    g.write(buf)
                    pos+=len(buf)
            return size
        except OSError as err:
            print(name,start,err,flush=True)
            time.sleep(2)
    raise IOError(name)
chunk=64*1024**2
with ThreadPoolExecutor(8) as pool:
    chunks=[]
    for f in sorted(files,key=lambda e:e['size']):
        name=f['path']
        (out/name).touch()
        for start in range(0,f['size'],chunk):
            chunks.append(pool.submit(transfer,name,start,min(chunk,f['size']-start)))
    done=0
    for res in as_completed(chunks):
        done+=res.result()
        print(time.strftime('%T'),done,flush=True)
for f in files:
    p=out/f['path']
    assert p.stat().st_size==f['size'],p
    if f.get('sha256'):
        h=hashlib.sha256()
        with p.open('rb') as a:
            for d in iter(lambda:a.read(1048576),b''): h.update(d)
        assert h.hexdigest()==f['sha256'],p
        print('SHA256 OK',p.name)
print('Verified')
