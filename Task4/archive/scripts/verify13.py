from pathlib import Path
import json,hashlib
for f in json.load(open('/root/gpufree-data/hello-robot/test_logs/download_manifest.json'))[0]['files']:
 p=Path('cache13')/f['path']
 if not p.exists() and not f['path'].endswith('safetensors'):continue
 assert p.stat().st_size==f['size'],p
 if f.get('sha256'):
  h=hashlib.sha256()
  with p.open('rb') as a:
   for d in iter(lambda:a.read(1048576),b''):h.update(d)
  assert h.hexdigest()==f['sha256'],p
 print('OK',p.name,flush=True)
print('Verified')
