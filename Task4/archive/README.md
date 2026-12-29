# Task 4 · 三次抓放和三段示教

## π0.5 闭环执行

每个 ZIP 解压后生成一个同名目录，含同步的头部、右腕、固定机位 PNG 和一份 `trace.csv`。共 189 个采样时刻、567 张原图。

| 下载 | 每次执行 | 采样时刻 | 图片数 | 结果 | 日志 |
| --- | ---: | ---: | ---: | --- | --- |
| [red.zip](runs/red.zip) | 10 步 | 55 | 165 | 第 16 次预测后入盒 | [主实验](logs/red/run.log) |
| [paired10.zip](runs/paired10.zip) | 10 步 | 67 | 201 | 200 个动作内未入盒 | [对照 A](logs/paired10/run.log) |
| [paired50.zip](runs/paired50.zip) | 50 步 | 67 | 201 | 200 个动作内未入盒 | [对照 B](logs/paired50/run.log) |

从仓库根目录执行下列命令可重做[主实验 GIF](../images/pi05-red.gif)。用的是 Pillow 和 Noto Sans CJK 字体，合成不依赖 Isaac Sim 或显卡。

```bash
dest=$(mktemp -d)
python3 -m zipfile -e Task4/archive/runs/red.zip "$dest"
python3 Task4/make_gif.py "$dest/red" "$dest/pi05-red.gif"
```

## 脚本专家示教

[原始 NPZ 和清单](raw/)含红、绿、蓝各一个回合，每回合 101 帧。红块示教失败，转成 [LeRobot 数据集](lerobot/chapter14/g2_color_blocks/)时留下绿块和蓝块两段，共 202 帧。Parquet 文件与 `meta` 目录应保持当前相对位置。[Task 5](../../Task5/README.md) 的光流对照取自红块示教。

## 感知和复现资料

- [第 13 章](vlm/)保存了相机图、观察板、检测摘要和两轮指令测试的原始回复。
- [预览图](previews/)包含头部视角动图、示教截图和按帧对照图。[全部实验日志](logs/)也保留了首轮加载失败和排错信息。成功启动策略服务对应 [server2.log](logs/server2.log)。
- [模型清单](weights.json)记录权重仓库、版本、文件大小及原始清单提供的 SHA-256。模型文件需从相应来源取得。
- [运行脚本](scripts/)中的缓存和输出路径已更新到实验机的 `/root/hello-robot/outputs/Hello-Robot-2026-12-29/runs`，日志保留实验时的路径。复跑时请按[实验报告](../REPORT.md)新建输出目录，避免覆盖已有数据。[robot87](robot87/)是早期按 manipulation 权重准备的工具，本次实测使用彩色方块微调权重。

[学习笔记](../README.md) · [文字摘要](Task4.txt)
