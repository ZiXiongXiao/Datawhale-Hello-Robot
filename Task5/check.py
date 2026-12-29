"""在课程根目录用 Python 3.11 运行。用第 15 章代码检查交接、奖励，再测两个视角的光流。"""
import json
from pathlib import Path
import sys

import cv2
import numpy as np

sys.path.insert(0, str(Path.cwd() / "code/code_chapter15"))
from hil import HILController, ProgressDetector
from value_math import EpisodeInfo, dense_rewards, n_step_advantage, value_targets

here = Path(__file__).resolve().parent
demos = json.loads((here.parent / "Task4/data/demos.json").read_text())["episodes"]
for i, demo in enumerate(demos):
    size = demo["frames"]
    ids, frames = np.full(size, i), np.arange(size)
    info = EpisodeInfo(i, i, size, demo["success"])
    targets = value_targets(ids, frames, {i: info}, {i: size})
    rewards = dense_rewards(targets, ids, frames)
    print(f"{demo['target_color']}  首尾价值目标 {targets[0]:.6f} → {targets[-1]:.6f}，"
          f"末帧奖励 {rewards[-1]:.6f}")
    assert np.isclose(rewards.sum(), targets[0])
    if demo["target_color"] == "red":
        # 固定末帧奖励，改变假设的价值估计。末帧之后没有引导项。
        for estimate in (-0.7, -0.3):
            values = np.full(size, estimate, dtype=np.float32)
            adv = n_step_advantage(rewards, values, ids, frames)
            assert np.isclose(adv[-1], rewards[-1] - estimate)
            print(f"  假设末帧价值估计 {estimate:.2f}，末帧优势 {adv[-1]:+.2f}")

# 人工构造两条状态序列，物块与盒子的距离都保持 20 cm。
for motion, expected in ((0.0, 35), (0.04, 80)):
    state = np.zeros(16)
    detector = ProgressDetector()
    detector.reset(0.2, state)
    for step in range(1, 101):
        state[7] = motion * (step % 2)
        if detector.observe(0.2, state):
            assert step == expected
            print(f"右臂首关节每步变化 {motion:.2f} rad，第 {step} 次检查触发纠正")
            break
    else:
        raise AssertionError("没有触发纠正")

controller = HILController()
sequence = [controller.state.name]
for transition in (controller.start, controller.finish, controller.after_frame):
    transition()
    sequence.append(controller.state.name)
assert sequence == ["POLICY", "ACTIVE", "RELEASE", "POLICY"]
print(" → ".join(sequence))

# 用传统算法看相邻两帧的像素位移，不涉及 Motus 模型推理。
for camera in ("head", "right"):
    a, b = [cv2.imread(str(here / f"frames/{camera}-{i}.png"), 0) for i in (20, 21)]
    flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    distances = np.linalg.norm(flow, axis=-1)
    print(f"{camera} 估计位移超过 2 像素的占比 {np.mean(distances > 2):.2%}")
