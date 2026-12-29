from pathlib import Path
import shutil,re
d=Path('/root/hello-robot/Datawhale-Hello-Robot/Task4/data')
for folder,log,trace in [('red','inference','red-trace'),('paired10','chunk10','chunk10'),('paired50','chunk50','chunk50')]:
 lines=(Path(folder)/'run.log').read_text().splitlines()
 assert any(line.startswith(('[结束]','[完成]')) for line in lines)
 out=[]
 for line in lines:
  if re.match(r'^\[(启动 [1-4]/4|VLA|动作意图|夹爪调试|策略|Task|完成|结束)\]',line) or re.fullmatch(r'\s*\[\[?[-0-9. ]+\]\]?',line):
   out.append(line)
 (d/(log+'.log')).write_text('\n'.join(out)+'\n')
 shutil.copyfile(Path(folder)/'trace.csv',d/(trace+'.csv'))
 print(folder,len(out),out[-1])
