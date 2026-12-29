"""Add loopback binding or recording to a verified in-memory copy of the course entry point."""
from pathlib import Path
import sys,os

def shot(images):
    frame=images[0]
    h,w,c=frame.shape
    assert c==3 and str(frame.dtype)=='uint8'
    file=Path(os.environ['OUT'])/f'head-{shot.count:04d}.ppm'
    with file.open('xb') as fh:
        fh.write(f'P6\n{w} {h}\n255\n'.encode('ascii'))
        fh.write(frame.tobytes())
    shot.count+=1
shot.count=0

def compiled(mode):
    server=mode=='serve'
    path=Path('serve_model.py' if server else 'run_inference.py').resolve()
    src=path.read_text(encoding='utf-8-sig')
    changes=[('host="0.0.0.0"', 'host="127.0.0.1"')] if server else [
        ('images = sim.cameras.capture()', 'images = sim.cameras.capture()\n            save_frame(images)'),
        ('runner.execute(actions)', 'runner.execute(actions)\n                if intent.is_complete(sim.task.completed):\n                    save_frame(sim.cameras.capture())')]
    for old,new in changes:
        if src.count(old)!=1: raise SystemExit(f'{path.name} 与第14章核验版本不同，停止。请按 README 的原版命令操作。')
        src=src.replace(old,new)
    return path,compile(src,str(path),'exec')

if __name__=='__main__':
    mode=sys.argv.pop(1)
    if mode=='check':
        for m in ['serve','record']: print(compiled(m)[0],'接口检查通过')
    else:
        path,code=compiled(mode)
        sys.path.insert(0,str(path.parent))
        sys.argv[0]=str(path)
        exec(code,{'__file__':str(path),'__name__':'__main__','__package__':None,'save_frame':shot})
