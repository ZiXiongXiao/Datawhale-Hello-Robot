from pathlib import Path
import sys,re
p=Path(sys.argv[1])
body=p.read_text(encoding='utf-8-sig')
s='\n'.join(line for line in body.splitlines() if not line.strip().startswith(('#','>','<!--')))
count=len(re.findall('[一-鿿]',s))
print('正文汉字数（保守计数）',count)
for key in ['经验','奖励','预测','动作','局限']:
    if key not in s: print('建议自查',key)
if count<500 or '待填' in s: raise SystemExit('请完成个人总结，至少500字，再检查内容。')
print('字数达标，请自行核对两章内容、引用及个人判断。')
