set -e
cd /root/hello-robot
dir=outputs/task3
sed -e 's/Scale: 35/Scale: 85/' -e 's/Line Style: Lines/Line Style: Billboards/g' -e 's/Line Width: 0.03/Line Width: 0.05/' -e 's/Keep: 50/Keep: 1/' -e 's/0; 200; 255/0; 137; 212/' -e 's/255; 180; 0/244; 124; 0/' -e 's/255; 0; 255/187; 23; 163/' -e '/Name: TF$/{n;s/true/false/;}' code/code_chapter10_1/config/chapter10_1_navigation.rviz >$dir/navigation.rviz
sed -e 's@out=$PWD/outputs/task3/$n@out=$PWD/outputs/task3/zoom@' -e 's/70+n/80+n/' -e 's/ROS_DOMAIN_ID=0/ROS_DOMAIN_ID=36/' -e '/^LIBGL_ALWAYS_SOFTWARE=/c( source deployment/ros_system_env.sh; source /opt/ros/humble/setup.bash; export LIBGL_ALWAYS_SOFTWARE=1; exec rviz2 -d "$PWD/outputs/task3/navigation.rviz" ) >"$out/rviz.log" 2>\&1 \&' -e '/^xdotool search/d' -e 's/range(480)/range(900)/' $dir/run.sh >$dir/run_zoom.sh
bash $dir/run_zoom.sh 10
