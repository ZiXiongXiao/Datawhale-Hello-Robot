"""把 record.py 同次录制的两路帧按 trace.csv 合成慢放 GIF。依赖 Pillow 和思源黑体或 Noto Sans CJK。"""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def render(folder, row, last_step, font):
    index = int(row["frame"])
    step = int(row["physics_steps"])
    count = int(row["replans"])
    done = int(row["red_complete"])
    canvas = Image.new("RGB", (884, 394), "#142433")
    draw = ImageDraw.Draw(canvas)
    for name, x, width, title in (("view", 0, 480, "固定机位"), ("right", 484, 400, "右腕相机")):
        path = folder / f"{name}-{index:04d}.png"
        with Image.open(path) as im:
            if im.width * 300 != im.height * width:
                raise ValueError(f"{path} 画幅不匹配")
            canvas.paste(im.convert("RGB").resize((width, 300), Image.LANCZOS), (x, 44))
        draw.text((x+15, 21), title, font=font, anchor="lm", fill="white")
    draw.text((865, 21), "G2   /   π0.5     ·     红块入盒", font=font, anchor="rm", fill="#9adcd8")
    draw.text((15, 365), f"记录帧  {index:02d}      物理步  {step:03d}      预测次数  {count:02d}",
              font=font, anchor="lm", fill="white")
    label = "已判定入盒" if done else ("执行中" if count else "初始位置")
    draw.text((865, 365), label, font=font, anchor="rm", fill="#76e7c8" if done else "#d7e3ed")
    draw.rectangle((0, 389, int(883 * step / last_step), 393), fill="#58d5be")
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args = parser.parse_args()
    with (args.folder / "trace.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) < 2 or [int(r["frame"]) for r in rows] != list(range(len(rows))):
        raise ValueError("记录帧缺失或不连续")
    font = ImageFont.truetype(args.font, 20, index=2 if args.font.endswith(".ttc") else 0)
    frames = [render(args.folder, row, int(rows[-1]["physics_steps"]), font) for row in rows]
    # 所有帧共用调色板，避免静止的桌面在播放时反复变色。
    samples = Image.new("RGB", (442, len(frames) * 197))
    for i, frame in enumerate(frames):
        samples.paste(frame.resize((442, 197)), (0, i * 197))
    palette = samples.quantize(colors=256)
    indexed = [im.quantize(palette=palette, dither=Image.NONE) for im in frames]
    durations = [160] * len(frames)
    durations[0], durations[-1] = 700, 1600
    indexed[0].save(args.output, save_all=True, append_images=indexed[1:], loop=0,
                    duration=durations, optimize=False)
    with Image.open(args.output) as gif:
        assert gif.n_frames == len(rows)
        print(args.output, gif.size, gif.n_frames, args.output.stat().st_size)


if __name__ == "__main__":
    main()
