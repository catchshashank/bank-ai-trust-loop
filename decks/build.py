"""Stitch each deck folder into one standalone HTML file you can open in a browser.
Usage: python decks/build.py   ->  decks/<deck>.html  (arrow keys to move, N toggles speaker notes)
"""
import json, pathlib, html

HERE = pathlib.Path(__file__).parent
JS = """<script>
const s=[...document.querySelectorAll('section')];let i=0,n=false;
function fit(){const k=Math.min(innerWidth/1920,innerHeight/1080);s.forEach(x=>x.style.transform=`translate(-50%,-50%) scale(${k})`)}
function show(){s.forEach((x,j)=>x.style.display=j==i?'flex':'none');document.querySelectorAll('aside').forEach(a=>a.style.display=n?'block':'none');location.hash=i+1}
addEventListener('keydown',e=>{if(['ArrowRight',' ','PageDown'].includes(e.key))i=Math.min(i+1,s.length-1);if(['ArrowLeft','PageUp'].includes(e.key))i=Math.max(i-1,0);if(e.key=='n')n=!n;show()});
addEventListener('click',e=>{i=e.clientX>innerWidth/2?Math.min(i+1,s.length-1):Math.max(i-1,0);show()});
addEventListener('resize',fit);i=Math.max(0,(+location.hash.slice(1)||1)-1);fit();show();
</script>"""
BASE = ("body{margin:0;background:#111;overflow:hidden}"
        "section{position:absolute;left:50%;top:50%;width:1920px;height:1080px;transform-origin:center}"
        "aside{position:absolute;left:0;right:0;bottom:0;max-height:45%;overflow:auto;background:#fffbe6;color:#222;"
        "font:20px/1.4 Arial;padding:16px 24px;white-space:pre-wrap;z-index:9}")

for d in sorted(p for p in HERE.iterdir() if (p / "deck.json").exists()):
    meta = json.loads((d / "deck.json").read_text(encoding="utf-8"))
    fonts = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in meta.get("faces", {}).values())
    css = (d / "deck.css").read_text(encoding="utf-8")
    body = "\n".join((d / "slides" / f"{sid}.html").read_text(encoding="utf-8") for sid in meta["order"])
    out = HERE / f"{d.name}.html"
    out.write_text(f'<!doctype html><meta charset="utf-8"><title>{html.escape(meta.get("title", d.name))}</title>'
                   f'{fonts}<style>{css}\n{BASE}</style>{body}{JS}', encoding="utf-8")
    print(f"{out.name}: {len(meta['order'])} slides")
