set -eu
cd /root/hello-robot
run=/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1
unset PYTHONHOME LD_LIBRARY_PATH LD_PRELOAD PYTHONPATH
while ! grep -q '^Verified$' "$run/cache_qwen.log"; do
  if grep -q 'Traceback' "$run/cache_qwen.log"; then exit 1; fi
  sleep 3
done
.runtime/qwen3-vl/bin/python -u - <<'PY'
from pathlib import Path
import runpy,sys,types
# 加载与课程相同的模型和推理代码，唯一改动是本次校验过的本地缓存所在目录。
p=Path('code/code_chapter13/local_vlm.py').resolve()
s=p.read_text()
assert s.count('/root/gpufree-data/hello-robot/chapter13')==1
module=types.ModuleType('local_vlm')
module.__file__=str(p)
exec(compile(s.replace('/root/gpufree-data/hello-robot/chapter13','/dev/shm/task4-qwen13'),str(p),'exec'),module.__dict__)
sys.modules['local_vlm']=module
script='Datawhale-Hello-Robot/Task4/prompts.py'
sys.argv=[script,'--model','/dev/shm/task4-qwen13','--output','/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/vlm/prompts.json']
runpy.run_path(script,run_name='__main__')
PY
