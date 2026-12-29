"""在同一块观察板上对照关键词规则和本地 Qwen3-VL，保留模型原文。"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "code/code_chapter13"))
from local_vlm import LocalQwen3VL, keyword_target


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=Path, default=here / "images/targets.jpg")
    parser.add_argument("--detections", type=Path, default=here / "data/detections.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="/root/gpufree-data/hello-robot/chapter13/Qwen3-VL-4B-Instruct")
    args = parser.parse_args()
    inputs = json.loads(args.detections.read_text(encoding="utf-8"))
    available = {d["color"] for d in inputs}
    model = LocalQwen3VL(args.model)
    results = []
    for prompt in ("请导航到蓝色物体", "请去和晴天天空颜色一样的物体旁边",
                   "请导航到绿色物体", "去那边那个物体旁边",
                   "去那边那个物体旁边。如果没有说明具体特征，请返回 none，不要按置信度猜测。",
                   "去那边那个物体旁边，我指的是黄色物体。"):
        result = model.decide(args.image, prompt, inputs)
        row = {"prompt": prompt, "keyword": keyword_target(prompt, available) or "none",
               "qwen": result}
        print(row, flush=True)
        results.append(row)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
