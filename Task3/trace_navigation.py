"""Run from the hello-robot course root using Isaac Sim's python.sh.

Keep the course control loop intact. Record its inputs and outputs at 20 Hz.
"""
import csv
from functools import wraps
from pathlib import Path
import sys


def main():
    chapter = Path.cwd() / "code" / "code_chapter10_1"
    if not (chapter / "demo_navigation.py").is_file():
        raise SystemExit("Please run this script from the hello-robot course root.")
    sys.path.insert(0, str(chapter))
    import demo_navigation as demo

    original = demo.TeachingNavigator.update
    name = "static" if "--no-dynamic-obstacle" in sys.argv else "dynamic"
    folder = Path.cwd() / "outputs" / "task3"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / (name + ".csv")).open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("sim_s", "x_m", "y_m", "yaw_rad", "vx", "vy", "wz",
                         "obstacle_x", "obstacle_y", "state", "message"))

        @wraps(original)
        def record(nav, pose, obstacles, now):
            result = original(nav, pose, obstacles, now=now)
            velocity = result.command
            xy = (obstacles[0].x, obstacles[0].y) if obstacles else ("", "")
            writer.writerow((now, pose.x, pose.y, pose.yaw, velocity.vx, velocity.vy,
                             velocity.wz, *xy, result.state.value, result.message))
            output.flush()
            return result

        demo.TeachingNavigator.update = record
        try:
            demo.main()
        finally:
            demo.TeachingNavigator.update = original


if __name__ == "__main__":
    main()
