"""Recalculate the navigation and arm results from the saved data (Python 3.9+)."""
import csv
from itertools import groupby
from math import atan2, cos, dist, sin
from pathlib import Path
import re
import sys

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "data"


def xy(row):
    return float(row["x_m"]), float(row["y_m"])


def navigation(name):
    with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    last = rows[-1]
    assert last["state"] == "SUCCEEDED"
    dt = float(last["sim_s"]) - float(rows[0]["sim_s"])
    assert all(abs(float(b["sim_s"]) - float(a["sim_s"]) - 0.05) < 1e-6
               for a, b in zip(rows, rows[1:]))
    length = sum(dist(xy(a), xy(b)) for a, b in zip(rows, rows[1:]))
    error = dist(xy(last), (3.6, 3.2))
    yaw = float(last["yaw_rad"]) - 1.57
    angle = abs(atan2(sin(yaw), cos(yaw)))
    assert error <= 0.12 and angle <= 0.12
    print(f"{name}: {len(rows)} samples, {dt:.2f} s, {length:.5f} m, "
          f"goal error {error:.6f} m, {angle:.6f} rad")
    for msg, group in groupby(rows, lambda row: row["message"]):
        segment = list(group)
        if "绕行" in msg:
            print("  detour samples %.2f to %.2f s" %
                  (float(segment[0]["sim_s"]), float(segment[-1]["sim_s"])))
    if name == "dynamic":
        gaps = [(dist(xy(r), (float(r["obstacle_x"]), float(r["obstacle_y"]))),
                 float(r["sim_s"])) for r in rows]
        closest, t = min(gaps)
        print(f"  minimum sampled centre distance {closest:.6f} m at {t:.2f} s")
        print(f"  disc clearance at that sample {closest - 2 * 0.34:.6f} m")
    else:
        assert all(not r["obstacle_x"] and not r["obstacle_y"] for r in rows)
    return length, dt


baseline = navigation("static")
moving = navigation("dynamic")
print("difference: %+.5f m, %+.2f s" % tuple(a-b for a, b in zip(moving, baseline)))
arm = folder / "arm.log"
if arm.is_file():
    log = arm.read_text(encoding="utf-8")
    paths = re.findall(r"路径长度 ([\d.]+) -> ([\d.]+) rad，轨迹 ([\d.]+) s", log)
    assert len(paths) == 3 and "[完成]" in log
    for index, (raw, opt, duration) in enumerate(paths, 1):
        print(f"arm {index}: reduction {100 * (1 - float(opt)/float(raw)):.2f}%, {duration} s")
    print("planned total %.2f s" % sum(float(path[2]) for path in paths))
