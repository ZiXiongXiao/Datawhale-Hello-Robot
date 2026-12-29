set -e
cd /root/hello-robot/code/code_chapter14
source ../../deployment/openpi_env.sh
export OPENPI_DATA_HOME=/root/gpufree-data/hello-robot/shared/openpi
echo $$ > /root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/server2.pid
exec openpi/.venv/bin/python -u - <<'PY'
import sys,logging,config,serve_model
from pathlib import Path
config.CHECKPOINT_ROOT = Path('/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/cache14')
p = config.CHECKPOINT_ROOT/'pi05_g2_color_blocks/color_blocks_lora_v1/9999'
sys.argv = ['serve_model.py','--model','finetuned','--checkpoint',str(p),'--port','8014']
logging.basicConfig(level=logging.INFO, force=True)
serve_model.main()
PY
