"""用 Python 标准库复核三次闭环记录。添加 --plot PATH 可用 Matplotlib 画距离曲线。"""
import argparse
import csv
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
# 来自第 14 章 TaskConfig.box_arm_position 和 ControlConfig。
BOX_X, BOX_Z = 0.59, -0.63
STEPS_PER_ACTION = 4


def read_run(name, log, chunk):
    with (DATA / f"{name}.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    text = (DATA / f"{log}.log").read_text(encoding="utf-8")
    calls = [int(n) for n in re.findall(r"^\[策略\] 第(\d+)次预测 \(50, 16\)$", text, re.M)]
    assert calls == list(range(1, len(calls)+1)) and calls
    assert re.findall(r"即将执行(\d+)步", text) == [str(chunk)] * len(calls)
    steps = [int(row["physics_steps"]) for row in rows]
    total = len(calls) * chunk * STEPS_PER_ACTION
    # 成功时若未到 12 步间隔，record.py 会额外记录块末帧。
    success = "[完成]" in text
    expected = list(range(0, total+1, 12))
    if success and total % 12:
        expected.append(total)
    assert steps == expected
    flags = [int(row["red_complete"]) for row in rows]
    assert flags == sorted(flags) and flags[-1] == int(success)
    assert ("[结束]" in text) == (not success)
    for i, row in enumerate(rows):
        assert int(row["frame"]) == i
        assert int(row["replans"]) == math.ceil(steps[i] / (chunk * STEPS_PER_ACTION))
    coords = [(float(r["arm_x_m"]), float(r["arm_y_m"]), float(r["arm_z_m"])) for r in rows]
    assert coords[0] == (0.56, 0.5325, -0.43)
    distance = [100 * math.hypot(x-BOX_X, z-BOX_Z) for x, y, z in coords]
    lift = [100 * (coords[0][1] - y) for x, y, z in coords]
    first = flags.index(1) if success else None
    print(f"{name}  预测 {len(calls)} 次，执行 {total // STEPS_PER_ACTION} 个动作，"
          f"末采样物理步 {steps[-1]}，首次记录完成帧 {first}")
    print(f"  水平距离 {distance[0]:.2f} → {distance[-1]:.2f} cm，"
          f"最大采样抬升 {max(lift):.2f} cm（帧 {lift.index(max(lift))}）")
    if success:
        for i in [14, 24, 46, 49, first]:
            print(f"  帧 {i}  水平距离 {distance[i]:.2f} cm，抬升 {lift[i]:.2f} cm，完成 {flags[i]}")
    return [s / STEPS_PER_ACTION for s in steps], distance, lift


def plot(runs, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties

    font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", size=12)
    fig, axes = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True)
    colors = ["#007b75", "#d26220", "#4b5aa4"]
    labels = ["主实验 · 每 10 步", "对照 · 每 10 步", "对照 · 每 50 步"]
    for ax, col, title in zip(axes, (1, 2), ("红块中心到盒心的水平距离（厘米）", "红块中心相对起点的抬升（厘米）")):
        ax.set_title(title, fontproperties=font, loc="left")
        for run, color, label, style in zip(runs, colors, labels, ("-", "--", ":")):
            x, y = run[0], run[col]
            ax.plot(x, y, color=color, linewidth=2.3, label=label, linestyle=style)
            ax.scatter(x[-1], y[-1], color=color, s=22, zorder=4)
        ax.set(xlim=(0, 201), ylim=(-1.5, 25), yticks=range(0, 25, 5), xticks=range(0, 201, 20))
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce4e9")
        ax.tick_params(length=0, labelcolor="#526576", pad=6)
    axes[0].legend(loc="lower left", prop=font, frameon=False, handlelength=2.7)
    axes[1].set_xlabel("已执行的动作数", fontproperties=font)
    fig.tight_layout(pad=1.5)
    fig.savefig(output, dpi=145)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    dry = (DATA / "dry-run.log").read_text(encoding="utf-8")
    assert dry.count("actions.shape=(50, 16)") == 5
    demos = json.loads((DATA / "demos.json").read_text(encoding="utf-8"))["episodes"]
    meta = json.loads((DATA / "lerobot.json").read_text(encoding="utf-8"))
    kept = [d for d in demos if d["success"]]
    assert (len(kept), sum(d["frames"] for d in kept)) == (meta["total_episodes"], meta["total_frames"])
    data = [read_run("red-trace", "inference", 10), read_run("chunk10", "chunk10", 10),
            read_run("chunk50", "chunk50", 50)]
    if args.plot:
        plot(data, args.plot)
