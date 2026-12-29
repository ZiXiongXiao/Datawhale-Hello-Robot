# G2 视觉感知与双雷达建图实验报告

2026 年 12 月 18 日 · Datawhale Hello-Robot 第 7、8 章 · [返回学习笔记](README.md)

我想弄清楚两件事。货架上的纸箱被标成了行李箱，检测器究竟是框偏了，还是认错了？G2 沿矩形走一圈，再经过起点时，回环优化能把多少定位误差修回来？

第一组实验把相机画面存成一张 PNG，固定输入，再换模型。第二组实验把巡航脚本给出的坐标也存下来，让每个关键帧都有一个能对照的位置。下文所有截图、日志和数值都来自 GPUFree 上的 Isaac Sim 仿真。

## 1. 准备环境和工作目录

我用的是已装好课程资源的 GPUFree 镜像。下表记录这次实际用的版本，方便在别的实例上排查差异。

| 用途 | 本次环境 |
| --- | --- |
| 仿真 | Ubuntu 22.04.5，RTX 4090 24 GB，驱动 580.126.09，Isaac Sim 5.0.0 |
| 采图、推理、建图 | `/root/isaacsim/python.sh`，Python 3.11.13，OpenCV 4.11.0，NumPy 1.26.0，Ultralytics 8.4.0，PyTorch 2.7.0+cu128 |
| 离线绘图 | 系统 `python3`，Python 3.10.12，NumPy 1.21.5，Matplotlib 3.5.1 |

### 1.1 检查资源

把学习仓库放在课程根目录下。以下命令在同一个 Bash 终端里按顺序执行。先加载镜像自带的环境变量，再确认显卡、模型和场景文件能找到。

```bash
cd /root/hello-robot
source env.sh
sim=/root/isaacsim/python.sh
notes="$PWD/Datawhale-Hello-Robot/Task2"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
ls -lh "$sim" "$notes"/*.py yolo26s.pt yolo26s-seg.pt \
  code/code_chapter9/weights/{yolov8s-worldv2.pt,clip/ViT-B-32.pt} \
  assets/robot/G2_omnipicker/{robot,robot_fix}.usda \
  assets/background/room/room_1/background.usda \
  assets/isaac/5.0/Isaac/Environments/Simple_Warehouse/full_warehouse.usd
"$sim" -c 'import sys,cv2,numpy,torch,ultralytics; print(sys.version,cv2.__version__,numpy.__version__,torch.__version__,ultralytics.__version__)'
python3 -c 'import sys,numpy,matplotlib; print(sys.version,numpy.__version__,matplotlib.__version__)'
```

第 7 章加载 `robot.usda`。第 8 章换成 `robot_fix.usda`，由程序直接设置底盘位姿。两章都用 `--headless` 运行，关闭窗口后仍然要渲染相机画面和 RTX 雷达扫描。第 9 章的两个权重只用于开放词汇检测。

### 1.2 每次复跑新建一个目录

[采图](capture.py)、[检测对照](compare.py)和[绘图](plot.py)会写入脚本旁边的目录。直接在笔记里运行会覆盖原图。下面把脚本和原始输入复制到单独的目录，保留这次提交的结果。课程脚本的输出也用 `--output` 单独指定。

```bash
mkdir -p outputs/task2
work=$(mktemp -d "$PWD/outputs/task2/run.XXXXXX")
mkdir -p "$work"/{images,data}
cp "$notes"/*.py "$work/"
cp "$notes/images/warehouse.png" "$work/images/"
export TASK2_MAP_DIR="$work/map"
printf '本次实验目录 %s\n' "$work"
set -o pipefail
```

后面一直留在 `/root/hello-robot`。脚本通过当前目录查找 `code/` 和模型文件。下文链接指向已经存档的实验结果，终端中新生成的文件都在 `$work` 下。

## 2. 从空房间换到仓库

### 2.1 先确认相机看到了什么

我把 G2 保持在初始姿态，底盘扫描角速度设为 0。第 7 章的 `config.py` 里，房间的初始位置是 `(0, 0, -0.01)`，仓库里是 `(-8, 13, -0.01)`，单位为米。两次都选头部前置相机 `/genie/head_link3/head_front_Camera`，分辨率 640 × 400。物理频率 120 Hz，渲染频率 30 Hz。

```bash
vision=(--headless --camera head_front --physics-hz 120 --rendering-hz 30 --spin-speed 0)
detect=(--model "$PWD/yolo26s.pt" --conf 0.25 --iou 0.45 --imgsz 640 --process-every 6)
"$sim" code/code_chapter7/demo_yolo_detection.py "${vision[@]}" "${detect[@]}" \
  --scene room --max-frames 120 --output "$work/images/room.jpg" \
  2>&1 | tee "$work/room.log"
"$sim" code/code_chapter7/demo_yolo_detection.py "${vision[@]}" "${detect[@]}" \
  --scene warehouse --max-frames 180 --output "$work/images/yolo_detection.jpg" \
  2>&1 | tee "$work/yolo.log"
grep -h '^\[YOLO\]' "$work"/{room,yolo}.log | cut -d, -f2- | sort | uniq -c
```

| 房间，第 120 帧 | 仓库，第 180 帧 |
| --- | --- |
| ![房间里只有白墙和地砖](images/room.jpg) | ![货架正中的纸箱被标成 suitcase](images/yolo_detection.jpg) |
| [20 次推理](data/room.log)都没有框 | [30 次推理](data/yolo.log)中，第 6 帧有 3 个框，之后 29 次各有 1 个框 |

房间里拍到的是白墙和地砖。看到 `count=0` 时，先打开保存的图片，比直接改置信度更容易判断相机是否正常。换到仓库后，画面中央能看清封箱胶带，最后一帧却显示 `suitcase 0.59`。我把这个框留作后续对照。

### 2.2 用 OpenCV 看纸箱的轮廓

```bash
"$sim" code/code_chapter7/demo_cv_basics.py "${vision[@]}" \
  --scene warehouse --max-frames 180 --process-every 4 \
  --canny-low 80 --canny-high 160 --output "$work/images/opencv_basics.jpg" \
  2>&1 | tee "$work/cv.log"
```

![仓库原图、灰度、平滑、边缘、二值化和颜色掩码](images/opencv_basics.jpg)

我对着 `code/code_chapter7/cv_utils.py` 核对了这张[结果图的生成过程](data/cv.log)。

1. 先把 BGR 图转成灰度图，用 5 × 5 的高斯核平滑。对比箱面上的小字和箱体边缘，细字变模糊了，箱体外沿还在。
2. 对平滑图分别做 Canny 和 Otsu。前者用 80、160 两个阈值提取边缘，后者根据灰度分布自动选阈值，把图像分成黑白两部分。
3. 颜色掩码从原图另走一路。转 HSV 后保留饱和度至少 80、明度至少 40 的像素，用 3 × 3 的核先开运算、再闭运算。这里没有限定色相，货架和地面标记也可能入选。
4. 在 Canny 图上查找外轮廓，过滤面积小于 300 平方像素的轮廓，再给剩下的轮廓画外接矩形。

Canny 把纸箱边沿和地面白线都勾了出来。只用线条有没有围成矩形来找纸箱，货架的横梁和立柱也会造成干扰。

### 2.3 检查分割结果

```bash
"$sim" code/code_chapter7/demo_semantic_segmentation.py "${vision[@]}" \
  --scene warehouse --max-frames 180 --process-every 6 \
  --model "$PWD/yolo26s-seg.pt" --conf 0.25 --iou 0.45 --imgsz 640 \
  --mask-threshold 0.50 --output "$work/images/semantic_segmentation.jpg" \
  2>&1 | tee "$work/seg.log"
grep '^\[Segmentation\]' "$work/seg.log" | cut -d, -f2- | sort | uniq -c
```

![左右能看到货架，中间的语义图全黑](images/semantic_segmentation.jpg)

分割示例把各实例的掩码合并成一张语义图，背景编号是 0。[日志](data/seg.log)里 30 次都是 `classes=[]`。中间一片黑，左右画面里的货架却很清楚。这种情况下，靠分割图判断前方能不能走就会漏掉障碍物。

## 3. 固定一张原图，比较两个检测器

### 3.1 保存无标注的画面

课程示例保存的 JPG 已经画了框，再拿它做推理，框和文字也会变成输入的一部分。我用 `capture.py` 再启动一次仓库场景，等待相机出图，走完 180 个物理步后读取 BGR 图像。数组形状是 `(400, 640, 3)`，先高后宽。

要核对下表，直接使用第 1 节复制好的[原图](images/warehouse.png)。要自己采一张，在运行对照之前去掉第二行的注释。新采的图可能与存档有细微差异。

```bash
sha256sum "$work/images/warehouse.png"
# "$sim" "$work/capture.py" --headless --scene warehouse --camera head_front --max-frames 180
"$sim" "$work/compare.py" 2>&1 | tee "$work/compare.log"
diff -u "$notes/data/detections.json" "$work/data/detections.json"
```

存档 PNG 的 SHA-256 是 `823706de657dc155bb4856bfbad76524b1918a908b8fba8b432817adb6a5454c`。我用它复跑时，`diff` 没有输出，生成的两张标注图也与存档逐字节一致。换图或换推理环境时可以直接对照坐标和类别。

### 3.2 对照类别、坐标和分数

`compare.py` 只读一次图像。两个模型都用 `imgsz=640`、`conf=0.25`、`iou=0.45`。默认模型使用自带的 80 个类别。YOLO-World 加载 `yolov8s-worldv2.pt`，从第 9 章的本地 CLIP 目录读取 `ViT-B-32.pt`，通过 `set_classes(["cardboard box", "suitcase"])` 同时给出两种候选名称。

| YOLO26s | YOLO-World |
| --- | --- |
| ![一个 suitcase 框](images/yolo26s.jpg) | ![五个 cardboard box 框](images/world.jpg) |

[检测记录](data/detections.json)中的坐标以左上角为原点，顺序为左、上、右、下，单位为像素。

| 模型和位置 | 类别 | 置信度 | 坐标 |
| --- | --- | ---: | --- |
| YOLO26s 下层中间 | suitcase | 0.56221 | 229, 165, 348, 295 |
| YOLO-World 下层中间 | cardboard box | 0.60159 | 228, 167, 350, 295 |
| YOLO-World 下层左侧 | cardboard box | 0.56533 | 0, 166, 120, 284 |
| YOLO-World 下层偏左 | cardboard box | 0.55418 | 85, 167, 237, 289 |
| YOLO-World 上层 | cardboard box | 0.35475 | 254, 49, 348, 142 |
| YOLO-World 画面顶端 | cardboard box | 0.27615 | 262, 0, 354, 51 |

下层中间两个框重叠的宽度是 119 像素，高度是 128 像素。用交集面积除以并集面积，得到 `119×128 / (119×130 + 122×128 − 119×128) ≈ 0.961`。这个数比较两个模型框的位置，和推理时用于去重的 0.45 是两回事。

默认词表里有行李箱，找不到纸箱。即使把阈值提到 0.60 去掉那个行李箱框，也得不到纸箱这个类别。再看右图，若只保留分数达到 0.50 的框，下层三个都在，上层两个都消失了。右边印着 FRAGILE 的大箱子在 0.25 时也没有框。两个模型的权重和词表都变了，单凭这张图无法判断哪一个在整个仓库里更准。

## 4. 用双雷达采集一圈点云

### 4.1 核对安装位置和扫描参数

第 8 章的配置在 `code/code_chapter8/config.py`。两台雷达都挂在 `/genie/base_link` 下，配置为 `OS1_REV6_128ch10hz1024res`。右雷达的四元数按 `w, x, y, z` 排列，表示绕竖直轴转半圈。

| 雷达 | 相对底盘平移量（m） | 四元数 | 首次有效扫描点数（主实验） |
| --- | --- | --- | ---: |
| 左 | (0.17, 0.21, 0.34) | (1, 0, 0, 0) | 104,784 |
| 右 | (−0.23, −0.20, 0.34) | (0, 0, 0, 1) | 104,175 |

先在[建图日志](data/mapping.log)里找两条 `LiDAR mount OK`，确认仿真中传感器相对底盘的位姿与配置一致。再找左右各一条 `first valid scan`，检查两台雷达是否都收到了点。

每台雷达单独过滤无效值，保留 0.25 到 50 m 内的点，每隔一个点取一个，再按 10 cm 体素降采样。把保留下来的点按安装姿态旋转，再加上平移量，最后拼接到同一个底盘坐标系。第一个关键帧留下了 47,837 个点。表里是过滤前的数量，不能直接相加去对照这个数。

### 4.2 运行课程示例

以下两条命令对应两次独立巡航。为了检查本地文件，我关掉了 ROS 2 发布。只想复现本文地图可以直接执行 4.3 节。

```bash
"$sim" code/code_chapter8/demo_2d_mapping.py --headless --no-ros \
  --max-frames 1560 --output "$work/demo2d" 2>&1 | tee "$work/map.log"
"$sim" code/code_chapter8/demo_3d_mapping.py --headless --no-ros \
  --max-frames 1560 --output "$work/demo3d" 2>&1 | tee "$work/map3d.log"
```

原二维示例在回环后反复重建地图。我在离线版本出图后中止了这次运行，原日志停在关键帧 57 的回环处，没有完整的导出记录。[原三维示例](data/map3d.log)跑完了，记录了 66 个关键帧、10 次回环和 800,000 个点。下面的二维图和三维图都取自同一趟离线建图实验。

### 4.3 让两张地图使用同一批关键帧

我在 [map_offline.py](map_offline.py) 里保留了课程的点云处理、里程计、回环匹配和位姿图优化。改动有两处。每收下一个关键帧，就把同一时刻的巡航坐标写入参考轨迹。等整趟巡航结束，再调用一次 `backend.rebuild_maps()`，按最终位姿同时生成两张地图。

```bash
"$sim" "$work/map_offline.py" 2>&1 | tee "$work/offline.log"
grep -E '^\[(LiDAR mount OK|LiDAR|完成)\]' "$work/offline.log"
head -n 8 "$TASK2_MAP_DIR/warehouse.ply"
cat "$TASK2_MAP_DIR/warehouse.yaml"
python3 "$work/plot.py"
```

这里的“离线”指推迟了地图重建。采集点云仍会启动 Isaac Sim。建图和绘图都读取第 1 节导出的 `TASK2_MAP_DIR`，未设置时默认使用 `outputs/task2/offline`。绘图脚本把 `cloud.png` 和 `trajectory.png` 存入 `$work/images/`。

1. **设置路线。** 物理和渲染频率均为 60 Hz。G2 从 (−1.5, −1.2) m 出发，沿 3.0 m × 2.4 m 的矩形移动。每边直行 300 帧，原地转弯 75 帧，一圈共 1,500 帧。雷达挂好后在起点额外走 12 个预热步，正式采集帧编号为 0 到 1,559。
2. **加入里程计漂移。** 沿用 `DriftedOdometry`，前进、横移和转角的比例分别为 1.012、0.994 和 1.008，每米航向偏差 0.002 rad，噪声标准差 0.0005，随机种子为 8。巡航脚本给出的位姿单独保存，供最后核对。
3. **筛选关键帧。** 空扫描跳过，两次参与判定的扫描至少间隔 4 帧。首帧之后，相对上个关键帧平移达到 0.22 m，或航向变化达到 0.18 rad，就收下一帧。这样原地转弯也能留下记录。
4. **检查回环。** 在至少相隔 24 个关键帧、距离 2 m 以内的历史帧里，选描述子距离不超过 0.34 的候选，最多尝试前三个。用迭代最近点算法（ICP）对齐平面扫描，点对最大距离 0.45 m。匹配均方根误差不超过 0.22 m、内点比例至少 30% 时，才把这条约束加入位姿图。

例如主实验最后一次回环连接编号 2 和 66，匹配误差约 0.155 m，内点比例约 89.5%。这个误差衡量两次扫描对得多齐。第 6 节计算的定位误差则要和巡航坐标比较。

## 5. 检查输出的地图

### 5.1 二维占据栅格

![仓库二维占据栅格](data/warehouse.png)

建图时先取高度 0.10 到 3.00 m 的点。每台雷达按 1° 分方向，每个方向只保留最近的障碍。程序沿雷达原点到命中点画线，沿途格子用 0.35 更新占用概率的对数几率，末端格子用 0.70 更新。多帧累积后，黑色表示占用，白色表示空闲，浅灰色背景是未观测区域。看图上方的白色长条，雷达能沿通道看到远处，通道两侧仍有大片区域没有观测。

我用 [PGM](data/warehouse.pgm) 的宽高和 [YAML](data/warehouse.yaml) 的分辨率核了一遍尺寸。730 × 1,168 格，每格 0.05 m，覆盖 36.5 m × 58.4 m，包含未知区域。原点为 (−27.70, −26.95) m，偏航角 0，空闲和占用阈值分别为 0.25、0.65。加载时把两个文件放在同一目录，YAML 的 `image` 字段引用的是 `warehouse.pgm`。

### 5.2 三维点云

![按高度着色的仓库三维点云](images/cloud.png)

三维建图保留高度 0.08 到 6.00 m 的点，用边长 8 cm 的体素累积观测。前面单帧降采样用的 10 cm 和这里的 8 cm 分属两个处理步骤。`warehouse.ply` 的文件头写着 `element vertex 800000`，每行四列，依次是 x、y、z 和反射强度。点数正好到了程序设置的体素上限。

[绘图脚本](plot.py)按 z 值着色，蓝色低、红色高，色条范围为 0 到 6 m。外墙上从蓝到红的变化可以看出高度，颜色与回波强度无关。可直接下载约 27 MB 的[主实验 PLY](archive/offline/warehouse.ply)，也可以用第 4.3 节的命令重新生成。

## 6. 回环前后，沿途每个点都变准了吗？

![主实验的参考轨迹、估计轨迹和关键帧位置误差](images/trajectory.png)

我先看了最后一个关键帧。编号 66 对应仿真第 1,546 帧，离走完第一圈又过了 46 帧。此时 G2 已经从起点向前走了 0.46 m。如果拿起点作参考，连走对的这段距离也会被算进误差。

用这一帧实际的参考位置 (−1.04, −1.20) m 对照，里程计给出 (−0.929308, −1.195421) m，优化后为 (−1.023117, −1.206403) m。分别求平面距离，误差从 11.08 cm 降到了 1.81 cm。再看编号 50，误差却从 0.65 cm 升到 7.19 cm。

我按关键帧编号对齐每次运行自己的两份 CSV，算出各点的平面距离误差，再把误差平方取平均、开平方，得到全程均方根误差（RMSE）。表中每一对数值按“原始里程计 → 回环优化后”排列，单位都是厘米。

| 运行 | 关键帧 / 回环 | 末点误差 | 最大误差 | 全程 RMSE |
| --- | ---: | ---: | ---: | ---: |
| [主实验](data/mapping.log) | 67 / 10 | 11.08 → 1.81 | 11.54 → 8.53 | 5.65 → 5.68 |
| [独立复跑](data/recheck/mapping.log) | 69 / 9 | 10.99 → 1.64 | 11.67 → 7.73 | 5.66 → 5.24 |

两次都用了相同的巡航和里程计参数。对照日志，主实验在第 2 次读取时拿到有效扫描，复跑在第 3 次。第一个关键帧分别落在仿真帧 1 和 2，后面选中的帧也有差别。因此我没有把两趟的同号关键帧逐点相减。

**只用仓库里的 CSV 就能复算上表。** 在学习仓库的 `Task2` 目录运行下面的命令，只依赖 Python 标准库。数据分别来自主实验的[参考位置](data/reference.csv)和[估计轨迹](data/warehouse_trajectory.csv)，以及复跑的[参考位置](data/recheck/reference.csv)和[估计轨迹](data/recheck/warehouse_trajectory.csv)。

```bash
python3 - <<'PY'
import csv
import math
from pathlib import Path

def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

for folder in (Path("data"), Path("data/recheck")):
    ref = read(folder / "reference.csv")
    track = read(folder / "warehouse_trajectory.csv")
    assert [r["index"] for r in ref] == [t["index"] for t in track]
    print(folder, len(ref), "个关键帧，以下依次为末点、最大、RMSE（cm）")
    for name in ("odom", "optimized"):
        errors = [100 * math.hypot(float(t[name+"_x"]) - float(r["x"]),
                                   float(t[name+"_y"]) - float(r["y"]))
                  for r, t in zip(ref, track)]
        rmse = math.sqrt(sum(e*e for e in errors) / len(errors))
        print(name, *(f"{v:.2f}" for v in (errors[-1], max(errors), rmse)))
PY
```

两次实验里，末点误差都从约 11 cm 降到了 2 cm 以内。全程 RMSE 一次略升，一次下降。回环给位姿图增加了约束，沿途的位姿也会跟着调整。只看最后一个点，很容易漏掉中途变差的那一段。

回到开头那个纸箱。两个检测框的交并比有 0.961，位置很接近，名字却不同。假如下一步要让机械臂去拿它，我还得确认目标类别、获取深度、把像素换算到机器人坐标系。底盘绕货架时则要看哪些格子确实被雷达观测过。即使相机没有给出任何类别，货架仍然挡在前面。

[学习笔记](README.md) · [课程仓库](https://github.com/datawhalechina/hello-robot)
