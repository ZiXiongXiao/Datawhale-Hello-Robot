# Task 3 实验报告 · 底盘绕行和右臂抓取

2026 年 12 月 20 日 · GPUFree RTX 4090 · Isaac Sim 5.0.0 · ROS 2 Humble / RViz2

[返回学习笔记和两章 RViz 截图](README.md) · [课程代码](https://github.com/datawhalechina/hello-robot)

## 一、我跑了哪些程序

这次用的是课程第 10、11 章的基础示例。两章各自加载场景，分别完成自主导航、右臂抓取和抬升。没有接入 Nav2、MoveIt 2，也没有串成第 12 章的移动操作任务。

| 实验 | 入口 | 保存的结果 |
| --- | --- | --- |
| 底盘 | `code/code_chapter10_1/demo_navigation.py` | [运行日志节选](data/navigation.log)、两张 RViz 截图、两次单独复跑的位姿和指令 |
| 右臂 | `code/code_chapter11_1/demo_pick_red.py` | [运行日志节选](data/arm.log)、规划与接近红块时的 RViz 截图 |

我在云主机上让 Isaac Sim 无窗口运行，保留 ROS 2 发布，RViz 在独立的 Xvfb 桌面显示。笔记里的图是 1600 × 1000 的 RViz 窗口截图。第一遍底盘地图只占窗口中间一小块，换成放大视图后，就能看清橙线在哪里离开蓝线了。

## 二、底盘从左下角走到右上角

这一章用程序预设的房间地图，三个矩形障碍和墙面由场景参数生成。上一章建的仓库地图没有用在这里。图上的激光点也是示例在栅格上做射线检测得到的。规划器直接从仿真中读取底盘位置和移动障碍位置。

### 从地图到车轮

1. 地图是 190 × 190 格，每格 5 cm。先把底盘按半径 34 cm 的圆来估算，再留 10 cm 余量。把障碍周围这一圈也标成不能走，规划时就可以用车身中心找路。
2. A* 可以沿水平、竖直和斜向搜索。程序尝试用直线跳过中间的点，转角平滑后再做一次碰撞检查，按约 12 cm 的间隔重新取点。
3. 局部规划每隔约 0.40 秒更新，往前看约 2.4 m。把移动障碍当前位置加到临时地图，如果原路线被挡住，就在附近重新运行 A*。刚绕过去时，即使原路已经畅通，也会短暂保留仍可用的绕行路线。
4. 控制器以 20 Hz 更新，用约 0.70 m 的前视距离计算前进、横移和转向速度。第 4 章的底盘控制器再把速度分配给四组车轮。物理仿真频率为 120 Hz。

笔记里蓝、橙、紫三条线分别来自 `/plan/global`、`/plan/local`、`/plan/executed`。红箭头显示里程计朝向，绿点是终点，黄点是跟踪目标。截图用的[导航显示配置](config/navigation.rviz)放大了地图，调了线宽、颜色和箭头数量，隐藏了 TF 图层。

### 两次复跑

我另加了一个[记录脚本](trace_navigation.py)，在原来的导航更新函数返回后写一行 CSV，原样返回控制指令。复跑关闭了 RViz 发布，避免把截图时刻和另一次采样的时间混在一起。两次只切换移动障碍开关。下表用第一次和最后一次控制更新之间的仿真时间计时，不包括加载模型和预热。

| 项目 | [只有固定障碍](data/static.csv) | [加上移动障碍](data/dynamic.csv) |
| --- | ---: | ---: |
| 记录数 | 584 | 668 |
| 到达时间 | 29.15 s | 33.35 s |
| 相邻位姿的平面距离之和 | 10.15502 m | 10.26263 m |
| 终点位置误差 | 0.119494 m | 0.119154 m |
| 终点朝向误差 | 0.001292 rad | 0.000313 rad |
| 显示绕行的采样时段 | 6.40–17.40 s | 6.40–18.30 s、20.15–25.50 s |

这里的绕行次数按连续提示分段。同一个移动障碍来回运动，不能把提示次数当成障碍数量。两次开始绕行时底盘都在约 `(-0.94, -2.29)`。这时即使关掉蓝色圆，局部参考路线仍要检查固定障碍和车身余量。

加上移动障碍后，路程增加了 0.10762 m，仿真时间增加 4.20 s。绕行时有较低的限速，转弯、加减速和末段调整也要花时间。只有这一组对照，还不能把多出的时间全算到某一个因素上。

### 终点差了 12 厘米，为什么还算到达？

目标是 `(3.60, 3.20, 1.57)`，前两项单位为米，第三项为弧度。默认日志打印的终点是 `(3.50, 3.13, 1.57)`，用这两个保留两位小数的坐标复算，平面距离约 0.122 m，刚好超过 0.12 m 的门槛。

带移动障碍的复跑中，最后一行的实际位置约为 `(3.500161, 3.134963)`。按原始精度计算，距离约 0.119154 m，朝向误差约 0.000313 rad。两项都满足 `path_tracker.py` 中的到达条件，分别不超过 0.12 m 和 0.12 rad。

### 中途离蓝色圆有多近？

我逐行计算了底盘中心和移动障碍中心之间的平面距离。第 21.45 秒的采样值最小，约 **0.432 m**。按教学模型两个圆的半径相加是 **0.68 m**，这一帧的圆形轮廓重叠约 0.248 m。

回看 `simulation.py`，移动障碍是随时间移动的 `VisualCuboid`。局部规划会用到它的当前位置，最后的速度碰撞检查使用的是按底盘半径膨胀的静态地图。这次能确认 G2 改变路线并到达终点，也能确认按圆形模型计算的间距不足。仅靠这份记录无法判断真实车体是否发生物理接触。

## 三、右臂从初始姿态到抬起红块

右臂使用 7 个关节，目标位置在 `arm_base_link` 坐标系中给出。这里 x 向前、y 向下、z 向左。比如红块中心在 `(0.56, 0.535, -0.43)` m，预抓取点比它高 19 cm，所以第二个数要减去 0.19。三个目标都用位置逆运动学求关节角，未额外指定夹爪朝向。

头部相机采集 960 × 600 的深度图，工作区点云生成了 384 个边长 4 cm 的体素。碰撞检查会用到这些小方盒和躯干模型，同时检查关节限位和非相邻连杆的自碰撞。

### 哪一段需要绕路？

RRT-Connect 会先试试起点和终点能不能直接连接。第一段需要从两端扩展搜索树，找到路径后再做局部检查、修复和捷径优化。只有检查通过的短接才能保留。后两段直接连接就通过了，所以迭代次数为 0。

| 阶段 | 逆解位置残差 | 原始点数 / 迭代 | 关节路径长度（rad） | 计划时长 | 最大关节跟踪误差 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 移到红块上方 | 0.98 mm | 14 / 14 | 2.704 → 2.081 | 15.48 s | 0.012 rad |
| 下移到抓取点 | 0.20 mm | 2 / 0 | 0.498 → 0.498 | 3.44 s | 0.010 rad |
| 抓取后抬升 | 0.57 mm | 2 / 0 | 0.805 → 0.805 | 5.35 s | 0.010 rad |

第一段缩短约 **23.04%**。这里每一步都把 7 个关节角的变化量组成向量，求它的长度，再把每一步相加。RViz 里的线是把每组角度换算成夹爪位置后连起来的，所以不能说夹爪在桌面上少走了 23.04% 的距离。

优化后程序按关节速度和加速度限制给路径分配时间，用五次多项式插值，逐点发送目标角度并读取实际位置。三段计划时长合计 24.27 秒，未计入夹爪开合、等待和规划计算。表中最大跟踪误差取整段所有采样点、所有关节中最大的角度差绝对值。

![RViz 中右臂接近抓取点，末端位于红块附近](images/grasp.png)

这里可以对照笔记里的第一张右臂图。靠近红块后，画面中只剩一段很短的末端路径。示例会用新阶段的路径覆盖上一段。场景中的红块标记只在开始时发布一次，抬升结果以程序执行记录为准。

红块坐标由示例给定，夹爪闭合后调用 `attach_red_object()`，让物体跟随夹爪。程序最后打印了夹起成功和黄色挡块未碰撞的提示。这次没有独立测量接触力，也没有验证靠夹爪摩擦力能否稳定拿住物体。

## 四、复现步骤

以下命令按这台 GPUFree 主机的目录写。课程代码、资源和 `env.sh` 在 `/root/hello-robot`，笔记仓库放在其下的 `Datawhale-Hello-Robot`。只下载学习笔记即可复算表格，重跑仿真还需要课程环境。

### 先开 RViz，再启动对应仿真

每章使用两个新终端。第一个终端启动课程自带 RViz，第二个终端加载 Isaac Sim 环境。两边保持相同的 ROS 域。先跑完第 10 章，再关闭对应窗口切到第 11 章。

**第 10 章，终端一**

```bash
cd /root/hello-robot
export ROS_DOMAIN_ID=0
bash code/code_chapter10_1/run_rviz.sh
```

**第 10 章，终端二**

```bash
cd /root/hello-robot
source env.sh
export ROS_DOMAIN_ID=0
/root/isaacsim/python.sh code/code_chapter10_1/demo_navigation.py --headless
```

**第 11 章，终端一**

```bash
cd /root/hello-robot
bash code/code_chapter11_1/run_rviz.sh
```

**第 11 章，终端二**

```bash
cd /root/hello-robot
source env.sh
export ROS_DOMAIN_ID=0
/root/isaacsim/python.sh code/code_chapter11_1/demo_pick_red.py --headless --seed 11
```

`--headless` 只关闭 Isaac Sim 窗口。需要看 RViz 时，保留 ROS 发布。底盘的固定坐标系用 `map`，机械臂用 `world`，后者订阅 `/chapter11/planning_markers` 和 `/chapter11/octomap_voxels`。

### 复现截图视角

我在独立桌面上分别用了 ROS 域 36 和 39，避免同时运行的程序相互影响。下面用域 0 演示单独运行。要使用笔记里的视角，可将对应的终端一换成下面的命令。底盘用 `navigation`，机械臂用 `arm`。右臂[显示配置](config/arm.rviz)换了观察角度，方便同时看清红块和挡块。

```bash
cd /root/hello-robot
source deployment/ros_system_env.sh
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=0
view=arm
rviz2 -d "$PWD/Datawhale-Hello-Robot/Task3/config/$view.rviz"
```

右臂示例把标记直接换算到 `world` 发布，单独运行时 RViz 可能提示缺少 TF。截图时我还在同一 ROS 域的另一终端发布了与课程一致的静态变换，坐标对应关系为 `(x, y, z) → (x, z, -y)`。如果已有相同的坐标关系就跳过这步。

```bash
cd /root/hello-robot
source deployment/ros_system_env.sh
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=0
ros2 run tf2_ros static_transform_publisher --roll -1.57079632679 --frame-id world --child-frame-id arm_base_link
```

本机运行时有一条房间背景桌子资源加载警告，导航的 RViz 日志也出现过着色器链接报错。我核对了实际窗口，地图、三块固定障碍和三条路径都能显示。机械臂示例单独创建了抓取用的桌子，图中也能看到。保存的日志节选只包含实验步骤和结果。

### 复算和重新采样

在笔记仓库根目录用 Python 3.9 或更高版本运行[复算脚本](check.py)，只用标准库。

```bash
python3 Task3/check.py
```

要自己采集两组导航数据，在课程根目录打开新终端运行下面的命令。输出在 `outputs/task3`，重复执行会更新同名 CSV。脚本按本章默认目标和半径计算，改动场景后需同步修改这些数值。

```bash
cd /root/hello-robot
source env.sh
task=Datawhale-Hello-Robot/Task3
/root/isaacsim/python.sh "$task/trace_navigation.py" --headless --no-rviz
/root/isaacsim/python.sh "$task/trace_navigation.py" --headless --no-rviz --no-dynamic-obstacle
python3 "$task/check.py" outputs/task3
```

CSV 中 `sim_s` 是仿真时间，`x_m, y_m, yaw_rad` 是底盘实测位姿，`vx, vy, wz` 是控制指令，`obstacle_x, obstacle_y` 是移动障碍中心。没有移动障碍时这两列留空。最后两列是导航状态和当前提示。
