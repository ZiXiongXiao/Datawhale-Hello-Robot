set -e
cd /root/hello-robot
source env.sh
export ROS_DOMAIN_ID=37
out=/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/vlm
/root/isaacsim/python.sh code/code_chapter13/demo_vlm_navigation.py --instruction '请导航到蓝色物体' --headless --perception-only --vlm-python /root/hello-robot/.runtime/qwen3-vl/bin/python --output-dir "$out" > "$out/run.log" 2>&1
tail -10 "$out/run.log"
