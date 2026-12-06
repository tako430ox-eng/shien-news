"""内部レビュー用：作った site/ の各ページを、見出し・リンク先・畳んだ欄・隠れた場面ごとに文字にする（docs/review-process.md の手順2）。
使い方：python scripts/build.py && python scripts/review_extract.py site <出力フォルダ>
スクリプトの中で文を作るページ（yachin・shitsugyo・shigoto・sake-gamble）は、ページ内のスクリプトも担当に渡すこと。"""
import sys, re
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Tag
site = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
BLOCK = {'p','li','h1','h2','h3','h4','h5','h6','summary','dt','dd','td','th','figcaption','blockquote','label','legend','button','caption','pre'}
def render(node, buf):
    for c in node.children:
        if isinstance(c, NavigableString):
            if c.parent.name in ('script','style','noscript','template'): 
                if c.parent.name in ('noscript','template'): buf.append(str(c))
                continue
            buf.append(re.sub(r'\s+',' ',str(c)))
        elif isinstance(c, Tag):
            n=c.name
            if n in ('script','style'): continue
            attrs=[]
            if c.get('id'): attrs.append('#'+c['id'])
            if c.get('hidden') is not None: attrs.append('HIDDEN')
            if n=='a':
                buf.append('['); render(c,buf); buf.append(f"]({c.get('href','')}{' target='+c['target'] if c.get('target') else ''}{' rel='+' '.join(c['rel']) if c.get('rel') else ''})")
                continue
            if n=='img': buf.append(f"[img alt={c.get('alt')!r}]"); continue
            if n in ('input','select','textarea'):
                buf.append(f"[{n} type={c.get('type')} name={c.get('name')} id={c.get('id')} value={c.get('value')!r} aria-label={c.get('aria-label')!r}]"); 
                if n=='select': render(c,buf)
                continue
            if n=='details': buf.append(f"\n<<details{' OPEN' if c.get('open') is not None else ''} {' '.join(attrs)}>>\n"); render(c,buf); buf.append("\n<</details>>\n"); continue
            if n=='br': buf.append('\n'); continue
            pre=''
            if n in ('h1','h2','h3','h4'): pre='#'*int(n[1])+' '
            elif n=='li': pre='- '
            elif n=='summary': pre='▶ '
            elif n=='button': pre='[BUTTON] '
            if n in BLOCK or n in ('section','div','ol','ul','table','tr','form','fieldset','nav','header','footer','main','aside'):
                if n in ('section','aside','nav','header','footer','form') or attrs:
                    buf.append(f"\n<{n} {' '.join(attrs)}{' class='+' '.join(c.get('class',[])) if c.get('class') else ''}>\n")
                else: buf.append('\n')
                buf.append(pre); render(c,buf); buf.append('\n')
            else:
                render(c,buf)
for f in sorted(site.rglob('*.html')):
    rel=f.relative_to(site)
    s=BeautifulSoup(f.read_text(encoding='utf-8'),'html.parser')
    head=[]
    t=s.find('title'); head.append('TITLE: '+(t.get_text() if t else ''))
    for m in s.find_all('meta'):
        if m.get('name') in ('description','referrer','robots') or m.get('http-equiv'): head.append(f"META {m.get('name') or m.get('http-equiv')}: {m.get('content')}")
    for l in s.find_all('link', rel=True):
        if 'canonical' in l['rel']: head.append('CANONICAL '+l.get('href',''))
    buf=[]; render(s.body,buf)
    txt=''.join(buf); txt=re.sub(r'[ \t]+\n','\n',txt); txt=re.sub(r'\n{3,}','\n\n',txt)
    o=out/(str(rel).replace('/','__').replace('.html','.txt')); o.write_text('\n'.join(head)+'\n\n'+txt,encoding='utf-8')
