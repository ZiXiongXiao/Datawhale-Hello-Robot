"""在 GPUFree 课程根目录启动原第 14 章推理程序，同时记录头部、右腕和物块位置。"""
import csv
from pathlib import Path
import os
import sys

import cv2
import numpy as np

chapter = Path.cwd() / "code/code_chapter14"
sys.path.insert(0, str(chapter))
import run_inference
from vla_client import ChunkRunner

out = Path(os.environ["OUT"])
out.mkdir(parents=True, exist_ok=True)
original_home = ChunkRunner.move_home
original_step = ChunkRunner._task_step
original_execute = ChunkRunner.execute


def observed_home(self):
    # 另挂一台固定相机用于回看，模型输入仍由课程程序从三台机载相机读取。
    from isaacsim.sensors.camera import Camera
    from pxr import Gf

    center = self.sim.task.arm_to_world([0.56, 0.40, -0.355])
    eye = center + np.array([0.86, -0.43, 0.68])
    pose = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*center), Gf.Vec3d(0, 0, 1))
    q = pose.GetInverse().ExtractRotationQuat()
    self.observer = Camera("/World/Task4Observer", frequency=30, resolution=(640, 400))
    self.observer.set_world_pose(position=eye, orientation=np.array([q.GetReal(), *q.GetImaginary()]),
                                 camera_axes="usd")
    self.observer.set_focal_length(2.15)
    self.observer.initialize()
    self.observer.add_rgb_to_frame()
    original_home(self)


def capture(runner):
    task = runner.sim.task
    head, _, wrist = runner.sim.cameras.capture()
    frame = (runner.steps + 11) // 12
    view = runner.observer.get_rgba()[:, :, :3]
    for name, image in (("head", head), ("right", wrist), ("view", view)):
        if not cv2.imwrite(str(out / f"{name}-{frame:04d}.png"), image[:, :, ::-1]):
            raise OSError("无法写入相机帧")
    xyz = task.world_to_arm(task.blocks["red"].get_world_pose()[0])
    writer.writerow([frame, runner.steps, runner.replans, *[f"{x:.6f}" for x in xyz],
                     int("red" in task.completed)])
    stream.flush()


def recorded_step(self, action):
    original_step(self, action)
    if hasattr(self, "steps"):
        self.steps += 1
        if self.steps % 12 == 0:
            capture(self)


def recorded_execute(self, actions):
    if not hasattr(self, "steps"):
        self.steps = self.replans = 0
        capture(self)
    self.replans += 1
    print(f"[策略] 第{self.replans}次预测 {actions.shape}", flush=True)
    original_execute(self, actions)
    if "red" in self.sim.task.completed and self.steps % 12:
        capture(self)


if __name__ == "__main__":
    ChunkRunner.move_home = observed_home
    ChunkRunner._task_step = recorded_step
    ChunkRunner.execute = recorded_execute
    with (out / "trace.csv").open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["frame", "physics_steps", "replans", "arm_x_m", "arm_y_m", "arm_z_m", "red_complete"])
        run_inference.main()
