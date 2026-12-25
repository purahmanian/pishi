#!/usr/bin/env python3
"""Builds everything from src/. Usage: python3 build.py [--pdf]   (--pdf needs playwright + chromium)

src/course.json   words, sentences, chants, teacher notes: the only place content is written
src/art, src/audio  one drawing and two recordings per word, plus sentences and chants
src/lesson.html   the lesson engine; every topics/*.html is this file plus one topic's data
content.json      list of every file with its fingerprint; the phone checks downloads against it
"""
import json,re,base64,hashlib,os,sys,glob,random
os.chdir(os.path.dirname(os.path.abspath(__file__)))
C=json.load(open('src/course.json',encoding='utf8')); SLOW=0.76
rd=lambda p:open(p,encoding='utf8').read()
b64=lambda p:base64.b64encode(open(p,'rb').read()).decode()
def uniq(svg,tag):
    svg=re.sub(r'<!--.*?-->|\s*\n\s*','',svg)
    for i in set(re.findall(r'\bid="([^"]+)"',svg)): svg=svg.replace(f'id="{i}"',f'id="{tag}{i}"').replace(f'#{i})',f'#{tag}{i})').replace(f'"#{i}"',f'"#{tag}{i}"')
    return svg
def art(t,k): return uniq(rd(f'src/art/{t}/{k}.svg').strip(),f'{t}-{k}-')
def data(t,light=False):
    d=dict(slug=t['slug'],ico=t['ico'],fa=t['fa'],en=t['en'],little=t['little'],words=[dict(k=w['k'],w=w['w'],svg=art(t['slug'],w['k'])) for w in t['words']])
    keys=['short_'+w['k'] for w in t['words']]
    if not light:
        keys+=[w['k'] for w in t['words']]+[s['k'] for s in t['say']]+[k for c in t['chants'] for k in(c['k'],c['k'].replace('chant','chantslow'))]
        d.update(say=t['say'],chants=t['chants'])
    d['audio']={k:b64(f"src/audio/{t['slug']}/{k}.mp3") for k in keys}
    return '<script>(window.PISHI=window.PISHI||[]).push('+json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+');</script>'
HEAD='''<link rel="manifest" href="../manifest.webmanifest">
<meta name="theme-color" content="#F4A63B">
<link rel="apple-touch-icon" href="../icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">'''
FOOT='<script>if(navigator.serviceWorker&&/^http/.test(location.protocol))navigator.serviceWorker.register("../sw.js",{scope:"../"})["catch"](function(){})</script>'
shell=rd('src/lesson.html').replace('{{SLOW}}',str(SLOW))
def page(title,only,body): return shell.replace('{{TITLE}}',title).replace('{{HEAD}}',HEAD).replace('{{FOOT}}',FOOT).replace('{{ONLY}}',json.dumps(only)).replace('{{DATA}}',body)
def write(p,s):
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True); open(p,'w',encoding='utf8').write(s)
for t in C: write(f"topics/{t['slug']}.html",page(f"پیشی · {t['fa']}",dict(topic=t['slug']),data(t)))
write('games/review.html',page('پیشی · مرور',dict(review=1),'\n'.join(data(t,True) for t in C)))

# puzzles share the same words, drawings and recordings
seen={}; tops=[]
for t in C:
    ws=[w for w in t['words'] if 'en' in w and not(t['slug']=='colors' and w['k'] in('hello','goodbye'))]
    if not ws or t['slug']=='greetings': continue
    tops.append(dict(slug=t['slug'],icon=t['ico'],fa=t['fa'],words=[w['k'] for w in ws]))
    for w in ws: seen[w['k']]=dict(fa=w['fa'],en=w['en'],svg=art(t['slug'],w['k']).replace('width="84" height="84"','width="40" height="40"',1),src=f"src/audio/{t['slug']}/short_{w['k']}.mp3",**{'def':w['def']})
js='var TOPICS='+json.dumps(tops,ensure_ascii=False)+';\nvar WORDS='+json.dumps({k:{x:v[x] for x in v if x!='src'} for k,v in seen.items()},ensure_ascii=False).replace('</','<\\/')+';\nvar AUDIO='+json.dumps({k:'data:audio/mpeg;base64,'+b64(v['src']) for k,v in seen.items()})+';'
for g in('wordsearch','crossword'): write(f'games/{g}.html',rd(f'src/{g}.html').replace('/*__DATA__*/',js))
cc={k:f'src/audio/colors/{k}.mp3' for w in C[1]['words'] for k in(w['k'],'short_'+w['k'])}
write('games/color-cup.html',rd('src/color-cup.html').replace('/*__AUDIO__*/',',\n'.join(f"  '{k}': 'data:audio/mpeg;base64,{b64(p)}'" for k,p in cc.items())))

def outline(svg):
    """colouring-book version: white shapes, dark lines, faint shadows removed"""
    svg=uniq(svg,'o')  # own ids, or a shared shape would be taken from the coloured drawing
    svg=re.sub(r'<(ellipse|circle|path|rect)[^>]*(?:opacity="0?\.0\d+")[^>]*/>','',svg)
    def f(m):
        s=m.group(0); fill=re.search(r'fill="([^"]*)"',s); st=re.search(r'stroke="([^"]*)"',s); sw=re.search(r'stroke-width="([\d.]+)"',s)
        dark=fill and re.fullmatch(r'#(3b3b3b|111111|37474F|333|222|2E2620)',fill.group(1),re.I)
        if (fill and fill.group(1)=='none') or s.startswith('<line') or (st and not fill):
            w=float(sw.group(1)) if sw else 3
            if w>=9:  # a body drawn as one fat line: dark line underneath, white line on top
                bare=re.sub(r'\s(stroke|stroke-width|opacity)="[^"]*"','',s).replace('/>','')
                return f'{bare} stroke="#333" stroke-width="{w+3}"/>{bare} stroke="#fff" stroke-width="{w-3}"/>'
            return re.sub(r'stroke="[^"]*"','stroke="#333"',re.sub(r'stroke-width="[^"]*"',f'stroke-width="{min(w,4)}"',s))
        if dark: return s
        s=re.sub(r'\s(stroke|stroke-width|opacity|fill)="[^"]*"','',s)
        return s.replace('/>',' fill="#fff" stroke="#333" stroke-width="3"/>') if s.endswith('/>') else s[:-1]+' fill="#fff" stroke="#333" stroke-width="3">'
    return re.sub(r'<(?:ellipse|circle|path|rect|polygon|line)\b[^>]*>',f,svg)

def printable(t):
    s=t['slug']; W={w['k']:w for w in t['words']}; G=t['guide']; fa=lambda n:str(n).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
    en=lambda x:f'<span class="en">{x}</span>'
    mix=lambda x:re.sub(r"([A-Za-z#][A-Za-z'’ ,\-–—/…]*(?:[?!.…]+(?: ?[—/]? ?[A-Za-z][A-Za-z'’ ,…]*[?!.…]*)*)?)",lambda m:en(m.group(1).strip())+(' ' if m.group(1).endswith(' ') else ''),x)
    foot=lambda n:f'<div class="foot"><span>پیشی · {t["fa"]}</span><span>{n}</span></div>'
    P=[]
    fc=lambda k,o=False:f'<div class="fc">{outline(art(s,k)) if o else art(s,k)}<b>{W[k]["w"]}</b></div>'
    n=2 if t['little'] else 4; ks=list(W)
    for i in range(0,len(ks),n): P.append(f'<section><div class="cards{" two" if n==2 else ""}">{"".join(fc(k) for k in ks[i:i+n])}</div></section>')
    dbl=len(ks)<=8; P.append(f'<section><h1 style="height:14mm">✂️ کارت‌های کوچک <small>{"ببرید و با جفت‌ها بازی حافظه کنید" if dbl else "ببرید؛ برای بازی حافظه این صفحه را دو بار چاپ کنید"}</small></h1><div class="cards mini">{"".join(fc(k) for k in (ks+ks if dbl else ks))}</div></section>')
    # worksheet: line drawings, so it prints cheaply in black and white and children can colour it
    hd=f'<div class="hd" style="direction:ltr"><h1>{t["ico"]} {t["en"]}</h1><span style="font-size:15px">⭐ ⭐ ⭐</span></div>'
    key=''
    if G['rows']:
        w1='<h2><span class="n">1</span>Listen and circle <small dir="rtl">گوش کن و دور تصویر درست خط بکش</small></h2>'+''.join(f'<div class="rowx"><span class="l">{i+1}</span>{"".join(f"<div class=bx>{outline(art(s,k))}</div>" for k in r[1])}</div>' for i,r in enumerate(G['rows']))
        key='، '.join(f'{fa(i+1)}: {en(W[r[0]]["w"])}' for i,r in enumerate(G['rows']))
        used=[r[0] for r in G['rows']]
    else:
        drops=['red','blue','green','yellow','orange','purple']; order=['yellow','blue','red','purple','green','orange']
        w1='<h2><span class="n">1</span>Listen and color <small dir="rtl">معلم شماره و رنگ را می‌گوید؛ همان را رنگ کن</small></h2><div class="col" style="flex-wrap:wrap;gap:3mm 0;margin-bottom:5mm">'+''.join(f'<div class="c" style="width:33%">{outline(art(s,k))}<b style="font-size:20px">{i+1}</b></div>' for i,k in enumerate(order))+'</div>'
        key='، '.join(f'{fa(i+1)}: {en(k)}' for i,k in enumerate(order)); used=['red','green','blue']
    if t['little']:
        w2=f'<h2 style="margin-top:7mm"><span class="n">2</span>Color Pishi! <small dir="rtl">پیشی را رنگ کن و بلند بگو: Hello!</small></h2><div style="display:flex;justify-content:center" class="big">{outline(art(s,"hello")).replace("width=","data-w=",1).replace("height=","data-h=",1).replace("<svg","<svg style=width:112mm;height:112mm",1)}</div>'
    elif not G['rows']:
        r=random.Random(3); wd=used[:]; r.shuffle(wd)
        w2='<h2><span class="n">2</span>Color and say <small dir="rtl">رنگ کن و بلند بگو</small></h2><div class="col">'+''.join(f'<div class="c">{outline(art(s,k))}<div class="bub">{k}</div></div>' for k in used)+'</div>'
    else:
        rest=(G.get('match') or [k for k in ks if k not in used])[:4]
        while len(rest)<4: rest.append(used[len(rest)])
        rr=rest[:]; r=random.Random(len(s))
        while any(a==b for a,b in zip(rr,rest)): r.shuffle(rr)
        w2='<h2 style="margin-top:4mm"><span class="n">2</span>Match <small dir="rtl">هر تصویر را به کلمه‌اش وصل کن</small></h2><div class="mt"><div>'+''.join(f'<div class="p">{outline(art(s,k))}<i class="dot"></i></div>' for k in rest)+'</div><div>'+''.join(f'<div class="p"><i class="dot"></i><b>{W[k]["w"]}</b></div>' for k in rr)+'</div></div>'
        q=[x for x in t['say']]; w2+=f'<h2><span class="n">3</span>Say it! <small dir="rtl">با دوستت بلند بگو</small></h2><div class="col">'+''.join(f'<div class="bub">{x["en"]}</div>' for x in q[:3])+'</div>'
    P.append(f'<section class="ws">{hd}{w1}{w2}</section>')
    ch=''; sm=' sm' if len(t['chants'])>1 else ''
    for c in t['chants']: ch+=f'<div class="lines{sm}">'+''.join(f'<div class="li"><span class="e">{a}</span><div style="flex:1"><b>{b}</b><span class="fa">{g}</span></div></div>' for a,b,g in c['lines'])+'</div>'+('<div style="height:6mm"></div>' if sm else '')
    P.append(f'<section><div class="hd"><h1>🎵 سرود {t["fa"]}</h1><span>صدا: دکمهٔ «سرود» در فایل همین درس</span></div>{ch}<p style="margin-top:5mm">اول فقط شما با حرکت بخوانید؛ بعد بچه‌ها فقط حرکت‌ها را انجام دهند؛ بار سوم همه با هم.</p></section>')
    steps=([(4,'سلام پیشی','سرود را با حرکت بخوانید. هر جلسه با همین سرود شروع می‌شود.'),(7,'کارت‌ها','هر کارت را نشان دهید، صدایش را پخش کنید، با هم تکرار کنید. هر کلمه یک حرکت دارد.'),(8,G['game'][0],G['game'][1]),(4,'جمله',G['sent']),(5,'بازی گوشی','تب «بازی» را باز کنید؛ هر بار یک بچه انتخاب می‌کند.'),(5,'برگه','جواب‌های تمرین ۱ — '+key+'. بعد پیشی را رنگ می‌کنند.'),(2,'خداحافظی','با هر بچه Goodbye! بگویید.')] if t['little'] else
      [(5,'سلام و مرور','با Hello! شروع کنید. بعد «مرور چند موضوع» را باز کنید و از درس‌های قبل پنج کلمه بپرسید.'),(10,'کلمه‌های تازه','کارت را نشان دهید، صدا را پخش کنید، دو بار تکرار کنند: یک بار بلند، یک بار آهسته.'),(8,G['game'][0],G['game'][1]),(7,'جمله',G['sent']),(7,'سرود','برگهٔ سرود را ببینید. بار اول فقط شما اجرا کنید.'),(6,'برگهٔ تمرین','تمرین ۱ را با این ترتیب بخوانید: '+key+'.'),(2,'خداحافظی','دم در، هر بچه یک کلمهٔ امروز را می‌گوید. Goodbye!')])
    tot=sum(x[0] for x in steps); 
    P.append(f'<section class="tg"><div class="hd"><h1>راهنمای معلم <small>{t["fa"]} · {t["age"]} · {fa(tot)} دقیقه</small></h1><span style="font-size:26px">{t["ico"]}</span></div><div class="boxs"><div class="wl en" style="display:block">{" · ".join(w["w"] for w in t["words"])}</div><div class="wl en" style="display:block;color:#a85a00">{" — ".join(x["en"] for x in t["say"][:3])}</div></div><ul class="steps">'+''.join(f'<li><span class="m">{fa(m)} دقیقه</span><div><b>{a}</b>{mix(b) if "<span" not in b else re.sub(r"([^<>]+)(?=<span|$)",lambda q:mix(q.group(1)),b) if False else b if "<span" in b else mix(b)}</div></li>' for m,a,b in steps)+f'</ul><div class="boxs" style="background:#FFF8EC"><h3>👂 تلفظ: به این‌ها گوش کنید</h3>'+''.join(f'<p><b>{mix(a)}</b> — {mix(b)}</p>' for a,b in G['pit'])+'</div><div class="boxs"><h3>🔌 پرینتر یا اینترنت نیست؟</h3><p>دکمهٔ ⛶ در فایل درس، تصویرها را تمام‌صفحه نشان می‌دهد؛ گوشی جای کارت‌ها را می‌گیرد. همه‌چیز بدون اینترنت کار می‌کند.</p></div></section>')
    par=f'<div class="half"><h1>🏠 برای خانواده — {t["fa"]}</h1><p>در این درس یاد گرفتیم:</p><p class="wl en" style="display:block">{" · ".join(w["w"] for w in t["words"])}</p><ol><li>فایل صدایی را که معلم فرستاده، روزی چند دقیقه پخش کنید؛ در ماشین یا سر سفره.</li><li>بچه بلند تکرار کند. غلط گفت؟ تصحیح نکنید؛ فقط دوباره پخش کنید.</li><li><b>بازی خانگی:</b> {mix(G["home"])}</li></ol><p>لازم نیست خودتان انگلیسی بلد باشید. تشویق شما کافی است. 🌟</p></div>'
    P.append(f'<section>{par}{par}</section>')
    if t['little']:
        P.append(f'<section><div class="hd"><h1>🐱 عروسک پیشی</h1><span>ببرید و پشتش مداد بچسبانید</span></div><div style="border:1.5px dashed #999;border-radius:50%;width:165mm;height:165mm;margin:14mm auto 0;display:flex;align-items:center;justify-content:center">{art(s,"hello").replace("<svg","<svg style=width:138mm;height:138mm",1)}</div><p style="text-align:center;margin-top:9mm;font-size:18px">{en("What’s your name?")}<br>{en("Nice to meet you!")}</p></section>')
    css=rd('src/print.css').replace('FONT','data:font/woff2;base64,'+b64('src/fonts/Vazirmatn.woff2'))
    return f'<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><title>پیشی · {t["fa"]}</title><style>{css}</style></head><body>'+''.join(P)+'</body></html>'
if '--pdf' in sys.argv:
    from playwright.sync_api import sync_playwright
    exe=(glob.glob('/root/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')+glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome')+[None])[0]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=exe); q=b.new_page()
        for t in C:
            q.set_content(printable(t)); q.evaluate('document.fonts.ready'); 
            over=q.evaluate("[...document.querySelectorAll('section')].map((s,i)=>[i+1,s.scrollHeight-s.clientHeight]).filter(x=>x[1]>2)")
            q.pdf(path=f"print/{t['slug']}-print.pdf",prefer_css_page_size=True,print_background=True); print(t['slug'],'OVERFLOW '+str(over) if over else 'fits')
        b.close()

tile=lambda t:f'''<div class="t" data-f="topics/{t['slug']}.html print/{t['slug']}-print.pdf"><div class="i">{t['ico']}</div><h3>{t['fa']}</h3><div class="s"><span class="en">{t['en']}</span> · {t['age']}</div><div class="r"><a class="b" href="topics/{t['slug']}.html">▶ درس</a><a class="b p" href="print/{t['slug']}-print.pdf">🖨 چاپ</a><button class="m q" data-do="more" aria-label="بیشتر" aria-expanded="false">⋯</button></div><div class="more"><button class="q" data-do="page" data-s="{t['slug']}">📤 فرستادن این درس</button><button class="q" data-do="sound" data-s="{t['slug']}">🎧 صدا برای خانواده</button></div></div>'''
write('index.html',rd('src/index.html').replace('{{TOPICS}}','\n'.join(map(tile,C))).replace('{{OFFLINE}}',rd('src/offline.js')).replace('{{SHARE}}',rd('src/share.js')).replace('{{SLUGS}}',json.dumps([t['slug'] for t in C])))

# what the phone should keep, in the order it matters
F=[('index.html',1),('manifest.webmanifest',1),('icon.svg',1),('icon.png',1)]+[(f"topics/{t['slug']}.html",1) for t in C]+[(f'games/{g}.html',1) for g in('review','color-cup','wordsearch','crossword')]+[(f"print/{t['slug']}-print.pdf",2) for t in C]
write('content.json',json.dumps(dict(files=[dict(u=u,g=g,b=os.path.getsize(u),h=hashlib.sha256(open(u,'rb').read()).hexdigest()) for u,g in F]),separators=(',',':')))
print('files',len(F),'MB',round(sum(os.path.getsize(u) for u,_ in F)/1e6,1),'largest page',max((os.path.getsize(u)//1000,u) for u,_ in F))
