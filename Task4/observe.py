"""先保存第 13 章的检测摘要并跑关键词基线，再单独用 prompts.py 做模型推理。"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / 'code/code_chapter13'))
import demo_vlm_navigation as demo

discover = demo.discover_targets


def save_targets(*args, **kwargs):
    observations, ranges = discover(*args, **kwargs)
    summaries = [observations[c][0].summary() for c in demo.TARGET_COLORS if c in observations]
    output_dir = Path(sys.argv[sys.argv.index('--output-dir') + 1])
    (output_dir / 'detections.json').write_text(
        json.dumps(summaries, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return observations, ranges


if __name__ == '__main__':
    demo.discover_targets = save_targets
    sys.argv.extend(['--skip-vlm', '--perception-only'])
    demo.main()
