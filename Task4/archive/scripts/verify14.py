from pathlib import Path
import json,hashlib
for f in json.load(open('/root/gpufree-data/hello-robot/test_logs/model_manifest.json')):
 if f.get('repo','').endswith('chapter14'):
  p=Path('cache14')/Path(f['path']).relative_to('checkpoints')
  print(p.name, f['size'],flush=True)
  assert p.stat().st_size==f['size']
  if f.get('sha256'):
   h=hashlib.sha256()
   with p.open('rb') as a:
    for d in iter(lambda:a.read(1048576),b''):h.update(d)
   assert h.hexdigest()==f['sha256']
print('Verified')
