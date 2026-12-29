#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
mode=${1:-check}
source "$HERE/paths.sh"
export PATH="$HOME/.local/bin:$PATH" PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false
fail(){ echo "$*" >&2; exit 2; }
if [[ "$mode" == summary ]]; then python3 task5.py "${2:-summary.md}"; exit; fi
if [[ "$mode" == gif ]]; then python3 gif.py "${2:?provide a recorded run directory or a video file}"; exit; fi
if [[ -z "$CH" || -z "$ISAAC" ]]; then
  roots=()
  for d in /root /opt /workspace /isaac-sim /home /data; do [[ ! -d "$d" ]] || roots+=("$d"); done
  [[ ${#roots[@]} -gt 0 ]] || fail "请设置 paths.sh"
  if [[ -z "$CH" ]]; then
    mapfile -t clients < <(find "${roots[@]}" -maxdepth 8 -path '*/code_chapter14/run_inference.py' 2>/dev/null | sort -u)
    [[ ${#clients[@]} == 1 ]] || { printf '%s\n' "${clients[@]}"; fail "请在 paths.sh 指定 CH（包含 run_inference.py）"; }
    CH="$(dirname "${clients[0]}")"
  fi
  if [[ -z "$ISAAC" ]]; then
    mapfile -t launchers < <(find "${roots[@]}" -maxdepth 7 -iname python.sh -ipath '*isaac*' 2>/dev/null | sort -u)
    [[ ${#launchers[@]} == 1 ]] || { printf '%s\n' "${launchers[@]}"; fail "请在 paths.sh 指定 ISAAC（完整 python.sh 路径）"; }
    ISAAC="${launchers[0]}"
  fi
fi
cd "$CH" || fail "第14章路径错误"
[[ -x "$ISAAC" ]] || fail "未找到可执行的 Isaac python.sh"
echo "CH=$PWD  ISAAC=$ISAAC  PORT=$PORT"
for item in serve_model.py run_inference.py openpi/pyproject.toml download_checkpoint.sh ../assets/robot/G2_omnipicker/robot.usda ../assets/background/room/room_1/background.usda; do
 [[ -s "$item" ]] || fail "课程代码或资产缺失 $item"
 if head -c 100 "$item" | grep -q git-lfs; then fail "资产为 LFS 指针，需下载原件 $item"; fi
done
model=checkpoints/manipulation_pi05
py=openpi/.venv/bin/python
weights(){ [[ -d "$model/params" && -n "$(find "$model/params" -type f -print -quit)" && -n "$(find "$model/assets" -name norm_stats.json -print -quit 2>/dev/null)" ]]; }
case "$mode" in
 check)
  nvidia-smi --query-gpu=name,memory.free,driver_version --format=csv
  df -h . "$HERE" /tmp
  command -v uv || echo '缺 uv，若需建环境请安装'
  command -v ffmpeg || echo '缺 ffmpeg，可下载原始帧后本地转 GIF'
  [[ -x "$py" ]] && echo "OpenPI 环境存在" || echo '需 setup'
  weights && echo '权重目录及统计量存在' || echo '需 weights'
  python3 "$HERE/launch.py" check
  "$ISAAC" -c "import msgpack,websockets;print('Isaac client imports OK')" || fail "请运行 bash run.sh client-deps"
  ;;
 setup)
  command -v uv >/dev/null || fail "缺 uv，请先在独立课程镜像安装 uv"
  (cd openpi && export GIT_LFS_SKIP_SMUDGE=1 && uv sync && uv pip install -e .)
  ;;
 client-deps) "$ISAAC" -m pip install msgpack websockets ;;
 weights)
  if weights; then echo '已有权重与统计量，跳过下载'; exit; fi
  [[ -x "$py" ]] || fail '需 setup'
  [[ -x openpi/.venv/bin/modelscope ]] || uv pip install --python "$py" modelscope
  export PATH="$PWD/openpi/.venv/bin:$PATH"
  bash download_checkpoint.sh manipulation_pi05
  weights || fail '权重缺失'
  ;;
 serve|dry|record)
  weights || fail '权重缺失，请检查 weights'
  [[ -x "$py" ]] || fail '缺 OpenPI 环境，需 setup'
  mkdir -p "$HERE/results"
  OUT="$(mktemp -d "$HERE/results/$(date +%Y%m%d-%H%M%S)-$mode-XXXX")"
  export OUT
  echo "输出目录 $OUT"
  if [[ "$mode" == serve ]]; then
    "$py" -c 'import jax;print(jax.devices());assert jax.default_backend()=="gpu","JAX未发现GPU"'
    "$py" "$HERE/launch.py" serve --model manipulation --port "$PORT" 2>&1 | tee "$OUT/server.log"
    exit
  fi
  python3 -c 'import socket,sys;socket.create_connection(("127.0.0.1",int(sys.argv[1])),timeout=4).close()' "$PORT" || fail '请等待终端 A 开始监听'
  args=(--host 127.0.0.1 --port "$PORT" --target-color red --debug-actions)
  [[ "${GUI:-0}" == 1 ]] || args+=(--headless)
  if [[ "$mode" == dry ]]; then
    "$ISAAC" "$PWD/run_inference.py" "${args[@]}" --dry-run --max-replans 5 2>&1 | tee "$OUT/dry.log"
    grep -F '[DryRun] #5' "$OUT/dry.log" || fail '请检查 dry.log'
  else
    "$ISAAC" "$HERE/launch.py" record "${args[@]}" --execute-chunk "${CHUNK:-10}" --max-replans "${STEPS:-80}" 2>&1 | tee "$OUT/run.log"
    if ! grep -F '[完成]' "$OUT/run.log"; then echo '未确认红块入盒。GIF 仅用于排查。'; fi
    python3 "$HERE/gif.py" "$OUT"
  fi
  ;;
 *) fail "用法 bash run.sh check|setup|client-deps|weights|serve|dry|record|gif|summary" ;;
esac
