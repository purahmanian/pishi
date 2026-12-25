import time,urllib.request,shutil,os,glob,json,re,subprocess,sys,tempfile
from playwright.sync_api import sync_playwright
# Breaks the internet on purpose and checks the lessons survive. Needs playwright + chromium.
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=tempfile.mkdtemp(); W=T+'/site'; OLD=T+'/old'; B='http://localhost:8812/pishi/'
os.makedirs(OLD); subprocess.run(f'git -C "{R}" archive 879b0cb | tar x -C "{OLD}"',shell=True,check=True)  # the last version before this rebuild
def st(q): return json.loads(urllib.request.urlopen('http://localhost:8812/__set?'+q).read())
exe=(glob.glob('/root/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')+glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome')+[None])[0]
def deploy(src):
    shutil.rmtree(W,ignore_errors=True); shutil.copytree(src,W,ignore=shutil.ignore_patterns('.git','src'))
def kept(p): return p.evaluate("async()=>{const c=await caches.open('pishi-keep');return (await c.keys()).filter(r=>!/content.json/.test(r.url)).length}")
def msg(p): return p.evaluate("(document.getElementById('o1')?.textContent||'')+' | '+(document.getElementById('o2')?.textContent||'')")
def wait(p,js,t=60000): p.wait_for_function(js,timeout=t)
OK="document.getElementById('off')&&document.getElementById('off').className.includes('ok')"
BAD="document.getElementById('off').className.includes('bad')"
deploy(R); proc=subprocess.Popen([sys.executable,R+'/tests/server.py','8812',W]); time.sleep(1)
res=[]
def check(n,c,x=''): res.append(bool(c)); print(('PASS ' if c else 'FAIL ')+n,x,flush=True)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=exe)
    def fresh(): c=b.new_context(viewport={'width':390,'height':844},service_workers='allow'); p=c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e))); return c,p
    c,p=fresh(); st('mode=some&fail=topics/,print/,games/'); p.goto(B); wait(p,BAD); check('1 downloads fail: page admits it is not complete','هنوز کامل نیست' in msg(p),msg(p))
    st('mode=ok'); p.click('#retry'); wait(p,OK); check('1b connection returns: resumes and completes',kept(p)==30,msg(p))
    st('mode=cut'); t=time.time(); p.goto(B+'topics/animals.html'); check('2 offline: animals opens',p.locator('.card').count()==15,f'{time.time()-t:.1f}s'); 
    st('mode=hang'); t=time.time(); p.goto(B+'topics/food.html'); d=time.time()-t; check('3 throttled to nothing: saved lesson opens fast',d<2,f'{d:.2f}s')
    t=time.time(); p.goto(B); check('3b home page too',time.time()-t<2,f'{time.time()-t:.2f}s')
    st('mode=filter'); p.goto(B+'topics/body.html'); check('4 filter page: lesson still there',p.locator('.card').count()==8); p.goto(B); time.sleep(2); check('4b filter page: nothing overwritten',kept(p)==30,msg(p))
    # update published, connection dies during it
    for f in glob.glob(W+'/topics/*.html')+[W+'/index.html']: open(f,'a').write('<!-- v2 -->')
    j=json.load(open(W+'/content.json')); import hashlib
    for f in j['files']: f['h']=hashlib.sha256(open(W+'/'+f['u'],'rb').read()).hexdigest()
    json.dump(j,open(W+'/content.json','w'))
    st('mode=some&fail=topics/'); p.goto(B); wait(p,"document.getElementById('retry').style.display!=='none'"); check('5 update cut off: all 30 files still on the phone',kept(p)==30,msg(p))
    st('mode=cut'); ok=0
    for s in [os.path.basename(x) for x in glob.glob(W+'/topics/*.html')]: p.goto(B+'topics/'+s); ok+=p.locator('.card').count()>=6
    check('5b every old lesson still opens offline',ok==11,ok)
    st('mode=ok'); p.goto(B); wait(p,OK); check('5c later the update finishes',p.evaluate("async()=>/v2/.test(await (await caches.match(new URL('topics/food.html',location.href).href)).text())"),msg(p))
    # truncated / tampered file
    open(W+'/topics/food.html','a').write('garbage'); j['files'][4]['h']='0'*64; json.dump(j,open(W+'/content.json','w')); p.goto(B); wait(p,"document.getElementById('retry').style.display!=='none'"); check('6 file that does not match its fingerprint is refused, old copy kept',kept(p)==30); c.close()
    # she already has the old version
    deploy(OLD); c,p=fresh(); st('mode=ok&reset=1'); p.goto(B); time.sleep(7); n=p.evaluate("async()=>{let n=0;for(const k of await caches.keys())n+=(await (await caches.open(k)).keys()).length;return n}")
    deploy(R); st('mode=some&fail=topics/f,topics/g'); p.goto(B); time.sleep(3); p.goto(B); wait(p,"document.getElementById('retry')&&document.getElementById('retry').style.display!=='none'")
    st('mode=cut'); p.goto(B+'topics/food.html'); check('7 moving from her old version, connection dies: old lesson still opens',p.locator('.card').count()>=8,f'had {n} files')
    st('mode=ok'); p.goto(B); wait(p,OK); ks=p.evaluate('caches.keys()'); check('7b completes, old copies cleaned up only then',ks==['pishi-keep'],ks)
    p.goto(B+'nothing.html'); st('mode=cut'); p.goto(B+'nope.html'); check('8 unsaved page offline: plain explanation, not a wrong page','هنوز روی گوشی ذخیره نشده' in p.inner_text('body'))
    p.goto(B); wait(p,OK); check('no page errors',not p.errs,p.errs); p.screenshot(path=T+'/home.png',full_page=True)
    # forwardable files, made while offline
    with p.expect_download(timeout=60000) as d: p.click('[data-do=whole]'); p.click('#ad')
    d.value.save_as(T+'/pishi.html'); 
    with p.expect_download(timeout=90000) as d: p.click('[data-do=pack]'); p.wait_for_selector('#ask.on',timeout=60000); p.click('#ad')
    d.value.save_as(T+'/pishi.zip')
    p.click('.t:has(h3:text-is("خوراکی‌ها")) [data-do=more]'); 
    with p.expect_download(timeout=60000) as d: p.click('[data-do=sound][data-s=food]'); p.wait_for_selector('#ask.on'); p.click('#ad')
    d.value.save_as(T+'/food.mp3'); check('9 files made with no internet',True,[os.path.getsize(T+'/'+x)//1000 for x in('pishi.html','pishi.zip','food.mp3')]); c.close()
    # the new worker can arrive before the new home page does: then the old home page must not be served for ever
    c3,p3=fresh(); deploy(OLD); st('mode=ok'); p3.goto(B); time.sleep(6); deploy(R); p3.goto(B+'topics/food.html'); time.sleep(3); p3.goto(B+'topics/food.html'); time.sleep(1); p3.goto(B)
    try: wait(p3,OK,40000); good=True
    except Exception: good=False
    check('7c new worker first, old home page: still moves over',good,'' if good else 'STUCK on the old page'); c3.close()
    c4,p4=fresh(); deploy(OLD); p4.goto(B); time.sleep(6); deploy(R); p4.goto(B+'topics/food.html'); time.sleep(3); st('mode=hang'); t=time.time(); p4.goto(B); d=time.time()-t; check('7d same, on a dead line: old home page still opens',p4.locator('.topic').count()>5 and d<9,f'{d:.1f}s'); c4.close(); st('mode=ok')
    b.close()
finally: proc.kill()
print(sum(res),'of',len(res)); print(T); sys.exit(0 if all(res) else 1)
