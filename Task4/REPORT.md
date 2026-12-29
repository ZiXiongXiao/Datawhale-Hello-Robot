# 从一句指令到红块入盒

2026 年 12 月 29 日 · 第 13、14 章实验记录 · [返回笔记与 GIF](README.md)

## 1. 不启动仿真，先核对结果

[复算程序](check.py)只读仓库里的日志和 CSV，默认只需 Python 3。它核对预测次数、每次执行长度、采样步数和完成标志，再计算每一段轨迹中红块离盒心的水平距离及最大抬升。可对照[本次输出](data/check.txt)。

```bash
cd /root/hello-robot
task="$PWD/Datawhale-Hello-Robot/Task4"
python3 "$task/check.py"
# 绘图另需 Matplotlib 和 Noto Sans CJK 字体
python3 "$task/check.py" --plot /tmp/g2-trace.png
```

[主实验 CSV](data/red-trace.csv) 的 `arm_x_m`、`arm_y_m`、`arm_z_m` 是**红块中心**在 `arm_base_link` 坐标系中的位置，单位为米。这里的桌面平行于 x-z 平面，向上时 y 变小。盒心在水平方向的坐标为 (0.59, −0.63)。每条轨迹的红块初始中心都是 (0.5600, 0.5325, −0.4300)。

- 水平距离（厘米）为 `100 × hypot(x − 0.59, z + 0.63)`。
- 相对起点的抬升（厘米）为 `100 × (0.5325 − y)`。

以第 53 帧为例，中心是 (0.599091, 0.508500, −0.651015)，水平距离约 2.29 厘米。对照 [头部相机](images/head-53.png) 和 [右腕相机](images/red-success-wrist.png)，两根手指已经分开。

课程代码 `simulation.py` 中的 `G2BlockTask.update` 先检查右夹爪指令对应的闭合程度，低于 0.45 时才检查位置。盒子内部宽 24 厘米、深 20 厘米，水平判定每侧再留 2 厘米容差。结合挡墙高 11 厘米、方块边长 7.5 厘米和桌面 y = 0.57 米，中心需同时满足下列范围。

| 坐标 | 下限（米） | 上限（米） |
| --- | ---: | ---: |
| x | 0.4500 | 0.7300 |
| y | 0.4225 | 0.6075 |
| z | −0.7500 | −0.5100 |

第 49 帧的 y 是 0.303028 米，水平位置虽已靠近中心，高度仍超出判定范围。第 53 帧是记录中首次出现 `red_complete=1` 的采样点。程序在物理步中途就可能更新状态，并且一旦完成便保留标记。这次没有做松手后长时间静置的测试。

## 2. 实验环境和目录

GPUFree 课程镜像，RTX 4090 24 GB，驱动 580.126.09，Isaac Sim 5.0.0。仿真由 Isaac 的 Python 启动，Qwen3-VL 与 OpenPI 各有独立环境。下面先启动一个仿真终端，每次用新目录存结果。

```bash
cd /root/hello-robot
source env.sh
sim=/root/isaacsim/python.sh
task="$PWD/Datawhale-Hello-Robot/Task4"
work=$(mktemp -d "$PWD/outputs/task4.XXXXXX")
printf '实验目录 %s\n' "$work"
export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost
set -o pipefail
```

## 3. 第 13 章的指令对照

[observe.py](observe.py) 调用课程的感知程序，另外写出三种颜色的检测摘要。扫描时每秒尝试检测 5 次，YOLO-World 使用 `yolov8l-world.pt`，候选词为 `box`，输入尺寸 640，置信度阈值 0.08，IoU 阈值 0.45。框内 HSV 用来判断颜色，有效深度点反投影到世界坐标后取中位数。各颜色留下得分最高的一次观测。

```bash
mkdir -p "$work/vlm"
ROS_DOMAIN_ID=37 "$sim" "$task/observe.py" --headless \
  --instruction '请导航到蓝色物体' --output-dir "$work/vlm" \
  2>&1 | tee "$work/vlm/perception.log"
```

| [候选目标](images/targets.jpg) | 检测置信度 | 世界坐标 x, y（米） |
| --- | ---: | --- |
| red | 0.262 | −3.120, 0.281 |
| blue | 0.265 | 0.366, −3.556 |
| yellow | 0.115 | −0.274, −1.863 |

[感知日志](data/perception.log)的蓝色结果来自关键词规则。另用 [prompts.py](prompts.py) 在同一份图片和 JSON 上调用 Qwen3-VL-4B-Instruct，关闭随机采样，最多输出 128 个新 token。第 13 章的 `local_vlm.py` 从回复中取出 JSON，检查所选颜色是否在候选集合中。对照时可以同时检查[原文和校验后的字段](data/prompts.json)，避免把程序拦截的输出当成模型主动拒选。

```bash
env -u PYTHONPATH -u PYTHONHOME -u LD_LIBRARY_PATH -u LD_PRELOAD \
  HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1 \
  .runtime/qwen3-vl/bin/python "$task/prompts.py" --output "$work/prompts.json"
```

这条命令默认读笔记里的观察板和检测摘要。要换成新一轮扫描，追加 `--image "$work/vlm/target_observation_board.jpg" --detections "$work/vlm/detections.json"`。本次使用 PyTorch 2.7.0+cu128 和 Transformers 4.57.1。共享盘读取慢，本次把模型分片暂存到内存盘，按镜像下载清单验证两个分片的 SHA-256，运行时只调整了模型读取目录。

第一次测试四条指令。为检查含糊指令的结果，又从头加载模型跑了六条。前四条的关键词、目标、理由和原始回复逐条一致。后两条分别补上限制条件和目标颜色，每条都独立传入，模型不保留上一轮对话。仅有一张观察板，这个对照只能说明本次输入下发生了什么。

## 4. 示教和策略分开跑

我用第 14 章的脚本专家各做一次红、绿、蓝方块的示教。默认位置噪声为零。每个回合 101 帧，每帧包含头部、左右腕三张图、16 维状态和 16 维动作。转换器默认跳过失败的红块回合，剩下两段共 202 帧，采样频率 10 Hz。

```bash
"$sim" code/code_chapter14/collect_data.py --episodes 3 --seed 7 --headless \
  --output "$work/raw" 2>&1 | tee "$work/collect.log"
(
  source deployment/openpi_env.sh
  code/code_chapter14/openpi/.venv/bin/python code/code_chapter14/convert_dataset.py \
    --raw-dir "$work/raw" --lerobot-home "$work/lerobot"
) 2>&1 | tee "$work/convert.log"
```

[原始清单](data/demos.json) · [采集与转换日志](data/collection.log) · [LeRobot 元数据](data/lerobot.json)

这些示教用来检查数据格式和复盘失败回合。下文直接使用课程提供的彩色方块 LoRA 权重，未拿这两段示教训练模型。

## 5. 第 14 章的策略服务与执行

### 模型终端

新开一个终端，单独加载 OpenPI 环境。下面是课程镜像中共享盘可以正常读取时的命令。

```bash
cd /root/hello-robot/code/code_chapter14
source ../../deployment/openpi_env.sh
export OPENPI_DATA_HOME=/root/gpufree-data/hello-robot/shared/openpi
ckpt=/root/gpufree-data/hello-robot/chapter14/checkpoints/pi05_g2_color_blocks/color_blocks_lora_v1/9999
openpi/.venv/bin/python -u serve_model.py --model finetuned --checkpoint "$ckpt" --port 8014
```

我这里直接读取共享盘时遇到 I/O 错误。把 `checkpoints` 下这套权重按原相对路径复制到本机，依照镜像的 `test_logs/model_manifest.json` 核对 17 个文件的大小和清单里提供的校验值后，再启动服务。[服务日志](data/policy-server.log)保留了实验当时的路径。下方命令使用整理后的缓存目录。若在这台机器使用已经校验的副本，可在模型终端执行下面的命令替代上一段的最后一行。只对当前进程设置缓存根目录。

```bash
openpi/.venv/bin/python -u - <<'PY'
import logging, sys
from pathlib import Path
import config, serve_model
config.CHECKPOINT_ROOT = Path("/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs/cache14")
path = config.CHECKPOINT_ROOT / "pi05_g2_color_blocks/color_blocks_lora_v1/9999"
sys.argv = ["serve_model.py", "--model", "finetuned", "--checkpoint", str(path), "--port", "8014"]
logging.basicConfig(level=logging.INFO, force=True)
serve_model.main()
PY
```

### 仿真终端

看到 `server listening on 127.0.0.1:8014` 后，回到第 2 节的终端。先跑五轮试推理，客户端保持当前关节姿态，[日志](data/dry-run.log)结尾显示未完成是预期结果。随后保持服务运行，开始真实执行。

```bash
args=(--host 127.0.0.1 --port 8014 --headless --target-color red --debug-actions)
"$sim" code/code_chapter14/run_inference.py "${args[@]}" --dry-run --max-replans 5 \
  2>&1 | tee "$work/dry.log"
record_red() {
  local folder="$work/$1"
  mkdir "$folder" || return 1
  OUT="$folder" "$sim" "$task/record.py" "${args[@]}" --execute-chunk "$2" \
    --max-replans "$3" 2>&1 | tee "$folder/run.log"
}
record_red red 10 80
python3 "$task/make_gif.py" "$work/red" "$work/pi05-red.gif"
```

[record.py](record.py) 在第 14 章 `ChunkRunner` 上加了固定相机和写盘逻辑，执行仍由原程序完成。策略输出绝对关节目标。每个动作保持 4 个物理步，物理频率 120 Hz，渲染频率 30 Hz。回到初始姿态后开始计数，每 12 个物理步录一次。主实验的第 16 次预测结束时总计 640 个物理步，约 5.33 秒仿真时间。记录包括起点、第 12 到第 636 步，以及完成时补录的第 640 步。

[合成程序](make_gif.py) 使用 Pillow 和 Noto Sans CJK 字体。每帧按相同编号并排放置固定机位与右腕原图，文字来自 CSV。录制时还存了头部图。GIF 的播放时间包含慢放和首尾停留，不能用来计算仿真用时。

### 重新启动服务后的两组对照

两次各重启一次模型终端中的服务，等待监听后直接执行对应的一行，不做试推理。每组都从新建的场景开始。每个动作块执行完才检查是否停止。

```bash
# 第一次重新启动服务后
record_red chunk10 10 20
# 再次重新启动服务后
record_red chunk50 50 4
```

| 对照 A，第 792 个物理步 | 对照 B，第 792 个物理步 |
| --- | --- |
| ![每次执行十步，红块仍在桌上](images/chunk10-end.png) | ![每次执行五十步，红块仍在桌上](images/chunk50-end.png) |

每轮执行了 200 个动作，共 800 个物理步。两轮都没有成功标记，录制器按 12 步间隔写到第 792 步。最后 8 步没有单独存图，结束状态以[对照 A 日志](data/chunk10.log)和[对照 B 日志](data/chunk50.log)为准。仓库中的日志摘录保留了相关的启动、推理和结束行，省去了仿真引擎加载信息。服务使用随机采样，场景的物理接触也会有差异，复跑不保证在同一帧得到同样的结果。
