from bs4 import BeautifulSoup
from pathlib import Path
from base64 import b64encode
import mimetypes
import mistune
root=Path('Datawhale-Hello-Robot/Task2')
md=(root/'README.md').read_text()+'\n\n'+(root/'REPORT.md').read_text()
render=mistune.create_markdown(plugins=['table']) if hasattr(mistune, 'create_markdown') else mistune.markdown
html=BeautifulSoup(render(md),'html.parser')
def url(p):
    mime=mimetypes.guess_type(p)[0] or 'application/octet-stream'
    return f'data:{mime};base64,'+b64encode((root/p).read_bytes()).decode()
for h, anchor in zip(html.select('h1'), ('note','report')):
    h['id']=anchor
for a in html.find_all('a'):
    if a['href'].startswith('https://'): continue
    p=a['href']
    if p in ('REPORT.md','README.md'):
        a['href']='#report' if p=='REPORT.md' else '#note'
        continue
    if p.endswith(('.jpg','.png')):
        a['href']='#'+Path(p).stem
        if html.find(id=Path(p).stem): continue
        figure=html.new_tag('figure', id=Path(p).stem)
        figure.append(html.new_tag('img',src=p,alt=a.get_text()))
        a.parent.insert_after(figure)
    else:
        a['download']=Path(p).name
        a['href']=url(p)
for im in html.find_all('img'):
    im['src']=url(im['src'])
assert len(html.find_all("table"))==8 and len(html.find_all('img'))==18
style="""
*{box-sizing:border-box}body{margin:0;color:#162e39;background:white;font:17px/1.85 system-ui,'Noto Sans CJK SC',sans-serif}
main{max-width:940px;margin:auto;padding:3em 5% 6em;border-top:7px solid #087973}
h1,h2,h3{line-height:1.43;text-wrap:balance}h1{font-size:clamp(26px,4.4vw,40px);letter-spacing:-.025em}h1+p{color:#087973;font-weight:600}
h2{font-size:1.52em;border-top:1px solid #d6e2e1;padding-top:1.1em;margin-top:2em}h3{margin-top:2em;font-size:1.2em}
img{max-width:100%;max-height:690px;display:block;margin:1.4em auto;object-fit:contain}
a{color:#006d6f;text-underline-offset:4px}figure{margin:0}table{border-collapse:collapse;width:100%;font-size:0.94em}
td,th{padding:.5em .6em;border-bottom:1px solid #c7d8d7}th{background:#eaf4f3}td img{margin:0;width:100%}
pre{padding:1.35em;background:#112b36;color:#edfaf5;border-radius:8px;overflow:auto}code{font-size:.9em;overflow-wrap:anywhere}
p code{background:#ebf3f3;padding:.16em .3em;border-radius:.2em}
#report{margin-top:3em;border-top:6px solid #087973;padding-top:1em;break-before:page}
td,th{overflow-wrap:anywhere}pre{line-height:1.6}
@media(max-width:650px){table{display:block;overflow:auto}td,th{min-width:6em}}
@media print{main{padding:0}pre{white-space:pre-wrap}figure,table,img{break-inside:avoid}h2,h3{break-after:avoid}}
"""
out=Path("outputs/Task2.html")
out.write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Task 2 · G2 视觉感知与双雷达建图</title><style>'+style+'</style><main>'+str(html)+'</main></html>')
print(out,out.stat().st_size,len(html.find_all("img")),len(html.find_all("table")))
