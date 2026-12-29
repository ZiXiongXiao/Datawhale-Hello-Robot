#!/bin/bash
set -e
cd /root/hello-robot
n=$1
out=$PWD/outputs/task3/rear
mkdir -p "$out"
export DISPLAY=:$((90+n)) ROS_DOMAIN_ID=39
Xvfb "$DISPLAY" -screen 0 1600x1000x24 -nolisten tcp +extension GLX >"$out/x.log" 2>&1 &
xpid=$!
trap 'kill $xpid 2>/dev/null || true' EXIT
sleep 1
openbox >"$out/openbox.log" 2>&1 &
( source deployment/ros_system_env.sh; source /opt/ros/humble/setup.bash; export LIBGL_ALWAYS_SOFTWARE=1; exec rviz2 -d "$PWD/Datawhale-Hello-Robot/Task3/config/arm.rviz" ) >"$out/rviz.log" 2>&1 &
rvpid=$!
( source deployment/ros_system_env.sh; source /opt/ros/humble/setup.bash; exec /opt/ros/humble/lib/tf2_ros/static_transform_publisher --roll -1.57079632679 --frame-id world --child-frame-id arm_base_link ) >"$out/frames.log" 2>&1 &
tfpid=$!
sleep 4
xdotool key alt+F10 || true
/usr/bin/python3 - "$out" <<'PY' &
from PIL import ImageGrab
import time,os,sys
for i in range(900):
    im=ImageGrab.grab(xdisplay=os.environ['DISPLAY'])
    im.save(f'{sys.argv[1]}/{i:03}.png',compress_level=1)
    time.sleep(.55)
PY
grab=$!
if [[ $n == 10 ]]; then demo=demo_navigation; else demo=demo_pick_red; fi
(
source env.sh
/root/isaacsim/python.sh "code/code_chapter${n}_1/$demo.py" --headless
) >"$out/sim.log" 2>&1 || echo 'check sim.log'
sleep 1
kill -INT "$tfpid" || true
kill "$grab" "$rvpid" 2>/dev/null || true
tail -35 "$out/sim.log"
tail -10 "$out/rviz.log"
