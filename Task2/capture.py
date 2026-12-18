"""从课程根目录用 Isaac Sim Python 运行，保存 G2 相机未标注的第 180 帧。"""
import argparse
from pathlib import Path
import sys

import cv2

sys.path.insert(0, str(Path.cwd() / "code"))
from code_chapter7.demo_common import G2VisionDemoRuntime, add_common_arguments

parser = argparse.ArgumentParser(description=__doc__)
add_common_arguments(parser)
parser.set_defaults(headless=True, max_frames=180)
args = parser.parse_args()
runtime = G2VisionDemoRuntime(args)
try:
    for _ in range(args.max_frames):
        runtime.step()
    image = runtime.camera.capture_bgr()
    output = Path(__file__).parent / "images" / "warehouse.png"
    if image is None or not cv2.imwrite(str(output), image):
        raise RuntimeError("相机图像保存失败")
    print(output, image.shape)
finally:
    runtime.close()
