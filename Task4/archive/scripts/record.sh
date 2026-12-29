set -e
cd /root/hello-robot
source env.sh
export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
export OUT=/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/"$1"
mkdir -p "$OUT"
/root/isaacsim/python.sh Datawhale-Hello-Robot/Task4/record.py --port 8014 --headless --target-color red --debug-actions --execute-chunk "$2" --max-replans "$3" >"$OUT/run.log" 2>&1
tail -6 "$OUT/run.log"
