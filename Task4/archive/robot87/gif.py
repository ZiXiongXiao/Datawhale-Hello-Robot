"""Use recorded camera frames or a real screen recording. Never infer experiment success from the GIF."""
from pathlib import Path
import shutil,subprocess,sys,os
p=Path(sys.argv[1]).resolve(strict=True)
dest=p if p.is_dir() else p.parent
for cmd in ['ffmpeg','ffprobe']:
    if not shutil.which(cmd): raise SystemExit(f'缺 {cmd}。可下载整个结果目录到装有 FFmpeg 的电脑重试。')
if p.is_dir():
    frames=sorted(p.glob('head-*.ppm'))
    if len(frames)<2: raise SystemExit('少于两帧，请核查 run.log')
    if not any(x.read_bytes()!=frames[0].read_bytes() for x in frames[1:]): raise SystemExit('全部画面相同，请排查相机')
    src=['-framerate',os.environ.get('FPS','5'),'-i',str(p/'head-%04d.ppm')]
    output=dest/'head-replans.gif'
else:
    src=['-ss',os.environ.get('START','0'),'-i',str(p),'-t',os.environ.get('DURATION','12')]
    output=p.with_suffix('.gif')
filters=('' if p.is_dir() else 'fps=8,')+'scale=560:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer'
subprocess.run(['ffmpeg','-loglevel','error','-n',*src,'-filter_complex',filters,'-loop','0',str(output)],check=True)
n=int(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames','-of','csv=p=0',str(output)]))
assert n>1,'单帧文件不可交'
print(output,n,'帧',output.stat().st_size,'bytes。请检查动作、终端结果和清晰度。')
