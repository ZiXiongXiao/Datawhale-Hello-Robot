"""用同一张 G2 原图对比课程默认检测器和开放词汇检测器。"""
import json
import sys
from pathlib import Path
from unittest.mock import patch
from functools import partial

import cv2

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
VISION = ROOT / "code" / "code_chapter9"
sys.path.insert(0, str(VISION / "third_party" / "CLIP"))
import clip
from ultralytics import YOLO, YOLOWorld


def detect(model, name, image, threshold):
    result = model.predict(image, conf=threshold, iou=0.45, imgsz=640, verbose=False)[0]
    records = []
    for box in result.boxes:
        records.append(dict(label=result.names[int(box.cls.item())],
                            score=round(box.conf.item(), 5),
                            xyxy=box.xyxy[0].round().int().tolist()))
    print(name, len(records), records)
    if not cv2.imwrite(str(HERE / "images" / f"{name}.jpg"),
                       result.plot(line_width=2, font_size=12)):
        raise RuntimeError("保存失败")
    return records


if __name__ == "__main__":
    image = cv2.imread(str(HERE / "images" / "warehouse.png"))
    if image is None:
        raise FileNotFoundError("请先运行 capture.py 或使用笔记附带的图像")
    standard = YOLO(str(ROOT / "yolo26s.pt"))
    labels = list(standard.names.values())
    weights = VISION / "weights"
    world = YOLOWorld(str(weights / "yolov8s-worldv2.pt"))
    with patch.object(clip, "load", partial(clip.load, download_root=str(weights / "clip"))):
        world.set_classes(["cardboard box", "suitcase"])
    results = {"default_labels": labels}
    for model, name in [(standard, "yolo26s"), (world, "world")]:
        results[name] = detect(model, name, image, 0.25)
    (HERE / "data" / "detections.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8")
