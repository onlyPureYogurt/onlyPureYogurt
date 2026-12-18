from pathlib import Path
import sys,re,json,datetime as dt
from xml.sax.saxutils import escape, quoteattr
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parent
cache=root/'calendar.json'
if len(sys.argv)>1:
    raw=Path(sys.argv[1]).read_text()
    cells=sorted(re.findall(r'data-date="([\d-]+)"[^>]*data-level="([0-4])"',raw))
    assert len(cells)>182
    cache.write_text(json.dumps(dict(cells),indent=1))
days={dt.date.fromisoformat(d):int(l) for d,l in json.loads(cache.read_text()).items()}
end=max(days)
start=end-dt.timedelta(days=175+(end.weekday()+1)%7)
def txt(x,y,s,size=18,w=500,color=None,spacing=0,mono=False):
    font='Menlo,Consolas,monospace' if mono else 'Inter,-apple-system,BlinkMacSystemFont,Arial,sans-serif'
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{w}" letter-spacing="{spacing}" fill="{color or ink}">{escape(s)}</text>'
def rect(x,y,w,h,r,c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
def save(name,w,h,bg,body,title):
    s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{escape(title)}</title><clipPath id="edge">{rect(0,0,w,h,28,"white")}</clipPath><g clip-path="url(#edge)">{rect(0,0,w,h,0,bg)}{body}</g></svg>'
    ET.fromstring(s)
    (root/'assets'/f'{name}-{mode}.svg').write_text(s)
pins=json.loads((root/'pins.json').read_text())[:2]
links={}
for i,pin in enumerate(pins,1):
    path=pin['nameWithOwner']
    if not re.fullmatch(r'[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+',path):
        raise ValueError(path)
    links[f'pin-{i}']='https://github.com/'+path

def fit(value,limit):
    width=0
    for i,ch in enumerate(value):
        width+=2 if ord(ch)>255 or ch in 'MW@' else 1
        if width>limit:
            return value[:i-1].rstrip()+'…'
    return value

for mode in ('light','dark'):
    dark=mode=='dark'
    ink,muted,accent,gray,lav,blue=('#f4f5ff','#b4bdd0','#b9adff','#191e28','#252039','#182837') if dark else ('#151830','#505970','#5d49bb','#f3f5f9','#f2efff','#ebf5fc')
    a,b,c=('#171b31','#252453','#413188') if dark else ('#f4f5ff','#e3e8ff','#beb8ff')
    body=f'<defs><linearGradient id="sky"><stop stop-color="{a}"/><stop offset=".55" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient><linearGradient id="line"><stop stop-color="{accent}" stop-opacity="0"/><stop offset=".45" stop-color="{accent}"/><stop offset="1" stop-color="#70caff"/></linearGradient></defs>'
    for i in range(55):
        body+=f'<path d="M 480 {258+i*2} C 700 {295-i*6} 765 {-160+i*8} 1040 {88+i*2.8:.1f}" fill="none" stroke="url(#line)" stroke-width="1.25" opacity=".65"/>'
    body+=txt(48,62,'@onlyPureYogurt',18,500,accent,0,True)+txt(44,144,'Hi, I’m Yucheng.',66,700,ink,-3)+txt(48,194,'I build native Mac apps and developer tools.',24,400,muted,-.5)
    save('intro',1000,255,'url(#sky)',body,'Yucheng Chen — Mac apps and developer tools')
    for i,(name,pin) in enumerate(zip(links,pins)):
        bg,col=(lav,accent) if not i else (blue,'#83d4fc' if dark else '#17648f')
        path=pin['nameWithOwner']
        title=path.split('/')[1]
        desc=' '.join((pin.get('description') or path).split())
        lang=(pin.get('primaryLanguage') or {}).get('name','Repository')
        stats=f"★ {pin['stargazerCount']}   Forks {pin['forkCount']}"
        body=txt(32,45,fit(lang,17),16,500,col,0,True)+txt(244,45,stats,15,500,muted)
        body+=f'<path d="M441 48l17-17m-16 0h16v16" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
        body+=txt(31,103,fit(title,29),min(36,680//max(1,len(title))),700,ink,-.8) if len(title)<=29 else txt(31,103,fit(title,29),21,700,ink,-.5)
        short=desc.split('. ')[0]+'.' if '. ' in desc else desc
        body+=txt(32,147,fit(short,48),17,400,muted,-.25)
        save(name,492,184,bg,body,title+' — '+desc)
    palette=['#303749','#54468c','#7960c7','#a48aff','#d1bdff'] if dark else ['#dfe3ef','#c7bcfc','#a08af6','#7a5ce4','#5032bf']
    body=txt(30,44,'Contributions',25,650,ink,-.8)+txt(370,43,'26 weeks',16,500,muted,0,True)
    for i in range(182):
        d=start+dt.timedelta(days=i)
        if d<=end: body+=rect(31+i//7*16.7,66+i%7*16.7,13,13,3,palette[days[d]])
    save('activity',492,207,gray,body,f'GitHub contributions, {start} to {end}')
    body=txt(30,44,'Toolkit',25,650,ink,-.8)
    for i,(key,val) in enumerate([('Language','Swift'),('Platform','macOS'),('Terminal','Ghostty + zsh')]):
        y=86+43*i
        body+=txt(31,y,key,19,400,muted)+txt(231,y,val,19,550,ink,0,True)
        if i<2: body+=rect(31,y+13,429,1,0,palette[0])
    save('toolkit',492,207,gray,body,'Swift, macOS, Ghostty and zsh')
def card(n,preview=False):
    width='100%' if n=='intro' else '49%'
    title=ET.parse(root/'assets'/f'{n}-light.svg').getroot().find('{*}title').text
    s=f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{n}-dark.svg"><img width="{width}" alt={quoteattr(title)} src="assets/{n}-light.svg"></picture>'
    return f'<a href="{links[n]}">{s}</a>' if n in links else s
rows=[['intro']]+([list(links)] if links else [])+[['activity','toolkit']]
(root/'README.md').write_text('\n\n'.join('<p align="center">'+' '.join(map(card,row))+'</p>' for row in rows)+'\n')
html="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>onlyPureYogurt · SVG 主页预览</title>
<style>
body{margin:0;background:#fff;color:#30354a;font:14px system-ui}body.dark{background:#0d1117;color:#d8def0}main{max-width:1000px;margin:5vh auto;padding:0 3%}header,nav,section{display:flex;align-items:center;justify-content:space-between}header{margin-bottom:24px}section{gap:16px;margin-bottom:16px}section:nth-of-type(2)>a:only-child{max-width:49%}section>*{flex:1;min-width:0}picture,img{display:block;width:100%}button{background:none;color:inherit;border:none;padding:7px 12px;border-radius:20px;cursor:pointer}button[aria-pressed=true]{background:#6552c4;color:white}a:hover{transform:translateY(-2px)}footer{opacity:.75;font-size:12px} @media(max-width:640px){section:nth-of-type(2)>a:only-child{max-width:100%}section{display:grid;gap:10px;margin-bottom:10px}button{padding:6px}header{font-size:12px}}
</style><main><header><b>onlyPureYogurt / README.md</b><nav><button>自动</button><button>浅色</button><button>深色</button></nav></header>"""
html+=''.join('<section>'+''.join(map(card,row))+'</section>' for row in rows)
html+=f'<footer>GitHub 公开贡献 · {start} — {end}</footer></main>'
html+="""<script>
const media=matchMedia('(prefers-color-scheme: dark)'),buttons=document.querySelectorAll('button');let mode=0;
function paint(){document.body.classList.toggle('dark',mode===2||mode===0&&media.matches);buttons.forEach((b,i)=>b.setAttribute('aria-pressed',i===mode));document.querySelectorAll('source').forEach(s=>s.media=['(prefers-color-scheme: dark)','not all','all'][mode])}
buttons.forEach((b,i)=>b.onclick=()=>{mode=i;paint()});media.onchange=paint;paint()
</script></html>"""
(root/'preview.html').write_text(html)
