"""用第 8 章的关键帧轨迹、参考位置和 PLY 文件生成笔记中的两张图。"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
import numpy as np

OUT = Path(__file__).resolve().parent / "images"
DATA = Path(os.environ.get("TASK2_MAP_DIR", "outputs/task2/offline"))
FONT = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
if FONT.exists():
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams.update({"axes.unicode_minus": False, "font.size": 11, "text.color": "#1b3144",
                     "axes.labelcolor": "#445565", "xtick.color": "#445565", "ytick.color": "#445565"})


def compare_paths():
    track = np.loadtxt(DATA / "warehouse_trajectory.csv", delimiter=",", skiprows=1)
    ref = np.loadtxt(DATA / "reference.csv", delimiter=",", skiprows=1)
    np.testing.assert_array_equal(track[:, 0], ref[:, 0])
    truth = ref[:, 2:4]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.6, 4.5), gridspec_kw={"width_ratios": [1, 1.4]})
    left.plot(*truth.T, color="#334155", lw=1.6, ls=":", label="仿真参考")
    for name, xy, color, style in [("里程计", track[:, 1:3], "#d06b23", "--"),
                                    ("回环优化后", track[:, 4:6], "#007e80", "-")]:
        error = 100 * np.linalg.norm(xy - truth, axis=1)
        rmse = np.sqrt(np.mean(error**2))
        print(name, "RMSE (cm)", rmse, "max (cm)", error.max())
        left.plot(*xy.T, style, color=color, lw=2, label=name)
        right.plot(track[:, 0], error, style, color=color, lw=2,
                   label=f"{name}   RMSE {rmse:.2f} cm")
    left.set_aspect("equal")
    left.set(xlabel="x (m)", ylabel="y (m)")
    left.legend(loc="center", frameon=False)
    right.set(xlabel="关键帧编号", ylabel="平面位置误差 (cm)", ylim=(0, None))
    right.legend(loc="upper left", frameon=False)
    for ax in (left, right):
        ax.grid(color="#e0e7ec")
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    fig.tight_layout(pad=1.4)
    fig.savefig(OUT / "trajectory.png", dpi=160)
    plt.close(fig)


def preview_cloud():
    path = DATA / "warehouse.ply"
    with path.open() as stream:
        for line in stream:
            if line.startswith("element vertex "):
                count = int(line.split()[-1])
            if line.strip() == "end_header":
                break
        points = np.loadtxt(stream)
    assert points.shape == (count, 4)
    print("XYZI", count, points.min(axis=0), points.max(axis=0))
    x, y, z = points[:, :3].T
    az, el = np.deg2rad([32, 32])
    u = x*np.cos(az) - y*np.sin(az)
    v = x*np.sin(az) + y*np.cos(az)
    order = np.argsort(z*np.sin(el) - v*np.cos(el))
    h = z*np.cos(el) + v*np.sin(el)
    fig, ax = plt.subplots(figsize=(11, 7), facecolor="#0b1927")
    dots = ax.scatter(u[order], h[order], c=z[order], cmap="turbo", s=0.8,
                      vmin=0, vmax=6, edgecolors="none")
    ax.set_aspect("equal")
    ax.axis("off")
    ax.margins(0.015)
    bar = fig.colorbar(dots, ax=ax, fraction=0.028, pad=0.025, shrink=0.75)
    bar.ax.tick_params(colors="white")
    bar.outline.set_visible(False)
    bar.set_label("高度 (m)", color="white")
    fig.savefig(OUT / "cloud.png", dpi=165, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


if __name__ == "__main__":
    compare_paths()
    preview_cloud()
