"""在 GPUFree 课程根目录运行。复用第 8 章前后端，巡航结束后只重建一次地图。"""
import csv
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "code"))
from code_chapter8.config import LidarConfig, SimulationConfig
from code_chapter8.demo_common import save_results
from code_chapter8.lidar import DualRtxLidar
from code_chapter8.simulation import G2MappingSimulation, SquarePatrol
from code_chapter8.slam import DriftedOdometry, MappingBackend

OUTPUT = Path(os.environ.get("TASK2_MAP_DIR", "outputs/task2/offline"))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    patrol = SquarePatrol()
    odometry = DriftedOdometry()
    backend = MappingBackend(build_2d=True, build_3d=True)
    sim = G2MappingSimulation(SimulationConfig(headless=True), enable_ros2=False)
    try:
        start = patrol.pose(0)
        sim.set_pose(start)
        lidar = DualRtxLidar(LidarConfig(), show_visual=False, publish_raw_ros=False)
        odometry.reset(start)
        for _ in range(12):
            sim.step(start)
        reference = []
        last_scan = -4
        for frame in range(1560):
            if not sim.is_running():
                raise RuntimeError("仿真提前停止")
            pose = patrol.pose(frame)
            sim.step(pose)
            odom = odometry.update(pose)
            cloud, _ = lidar.capture(sim.sim_time)
            if not len(cloud) or frame - last_scan < 4:
                continue
            last_scan = frame
            if backend.slam.should_add_keyframe(odom):
                key, loop = backend.slam.add_keyframe(cloud, odom)
                reference.append((key.index, frame, pose.x, pose.y, pose.yaw))
                print(f"[scan] frame={frame} index={key.index} points={len(cloud)}")
                if loop:
                    print("[loop]", loop)
        if not reference:
            raise RuntimeError("未收到有效点云")
        with (OUTPUT / "reference.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["index", "frame", "x", "y", "yaw"])
            writer.writerows(reference)
        print("正在用优化后的位姿生成地图")
        backend.rebuild_maps()
        save_results(OUTPUT / "warehouse", backend, build_3d=True, build_2d=True)
    except Exception:
        import traceback
        traceback.print_exc()
        raise
    finally:
        sim.close()


if __name__ == "__main__":
    main()
