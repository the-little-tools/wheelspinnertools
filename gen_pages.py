import pathlib,re,urllib.parse,json
here=pathlib.Path(__file__).parent
base=(here/"index.html").read_text()
skip={"index.html","about.html","how-to-use.html","privacy.html"}
new_pages=[
 ("coin-flip","en","Coin Flip Online — Heads or Tails","Free online coin flip: flip a virtual coin for heads or tails with a 3D animation and tally. No sign-up, runs locally.","🪙 Coin Flip","coin","Flip a fair virtual coin. Heads or tails, 50/50 every flip, with a running tally."),
 ("dice-roller","en","Dice Roller Online — Roll 1 to 6 Dice","Free online dice roller: roll up to 6 dice with animation and total. No sign-up, runs locally.","🎲 Dice Roller","dice","Roll one to six fair dice for board games and decisions, with the total shown."),
 ("random-number-generator","en","Random Number Generator — Pick a Number in Range","Free random number generator: pick a random number between any minimum and maximum. No sign-up, runs locally.","🔢 Random Number Generator","number","Pick a fair random number in any range for draws, games and decisions."),
]
def build(slug,lang,title,desc,h1,tool,preset,section):
    s=base
    s=re.sub(r'<title>.*?</title>',f'<title>{title}</title>',s,count=1)
    s=re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{desc}">',s,count=1)
    s=re.sub(r'<link rel="canonical" href="[^"]*">',f'<link rel="canonical" href="https://wheelspinnertools.pages.dev/{slug}">',s,count=1)
    s=re.sub(r'<html lang="[^"]*">',f'<html lang="{lang}">',s,count=1)
    s=s.replace("applyLang(detectLang());",f"applyLang(localStorage.getItem('ws-lang')?detectLang():'{lang}');",1)
    metas='<meta name="page-title" content="1">'+f'<meta name="page-h1" content="{urllib.parse.quote(h1)}">'
    if tool: metas+=f'<meta name="page-tool" content="{tool}">'
    if preset: metas+=f'<meta name="page-entries" content="{preset}">'
    s=s.replace("</head>",metas+"</head>",1)
    if section: s=s.replace("<footer",section+"\n<footer",1)
    (here/f"{slug}.html").write_text(s)

for f in sorted(here.glob("*.html")):
    if f.name in skip: continue
    old=f.read_text(); slug=f.stem
    def m(pat,default=""):
        mm=re.search(pat,old); return mm.group(1) if mm else default
    title=m(r'<title>(.*?)</title>'); desc=m(r'<meta name="description" content="([^"]*)"')
    lang=m(r'<html lang="([^"]*)"',"en")
    h1=urllib.parse.unquote(m(r'<meta name="page-h1" content="([^"]*)"')) or title
    tool=m(r'<meta name="page-tool" content="([^"]*)"')
    preset=m(r'<meta name="page-entries" content="([^"]*)"')
    sec=re.search(r'(<section style="max-width:1100px;margin:auto;padding:0 20px 10px.*?</section>)',old,re.S)
    build(slug,lang,title,desc,h1,tool,preset,sec.group(1) if sec else "")
for slug,lang,title,desc,h1,tool,content in new_pages:
    section=f'<section style="max-width:1100px;margin:auto;padding:0 20px 10px;color:#a7abd0"><h2 style="color:#f4f5ff;font-size:18px">{h1}</h2><p>{content}</p></section>'
    build(slug,lang,title,desc,h1,tool,"",section)
slugs=sorted(f.stem for f in here.glob("*.html") if f.name not in skip)
urls=["https://wheelspinnertools.pages.dev/"]+[f"https://wheelspinnertools.pages.dev/{s}" for s in slugs]+[f"https://wheelspinnertools.pages.dev/{x}" for x in ["about","how-to-use","privacy"]]
sm='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"\n".join(f'  <url><loc>{u}</loc><changefreq>weekly</changefreq><priority>0.8</priority></url>' for u in urls)+"\n</urlset>\n"
(here/"sitemap.xml").write_text(sm)
print(len(slugs),slugs)
