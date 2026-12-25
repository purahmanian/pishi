import glob,time,sys,os,re,json
# Every lesson feature, from one forwarded file with no site behind it.
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F='/tmp/pishi-all.html'
S=[t['slug'] for t in json.load(open(R+'/src/course.json'))]; P=[open(f'{R}/topics/{s}.html',encoding='utf8').read() for s in S]; a,z='<!--PISHI-DATA-->','<!--/PISHI-DATA-->'
open(F,'w',encoding='utf8').write(P[0].split(a)[0]+a+''.join(x.split(a)[1].split(z)[0] for x in P)+z+re.sub(r'only=\{[^}]*\}','only=null',P[0].split(z)[1]))
from playwright.sync_api import sync_playwright
exe=(glob.glob('/root/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')+glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome')+[None])[0]
r=[]
def ck(n,c,x=''): r.append(bool(c)); print('PASS' if c else 'FAIL',n,x,flush=True)
SPY="window.__p=[];(function(){var o=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){__p.push(this.src.length);return o.call(this)}})()"
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=exe,args=['--autoplay-policy=user-gesture-required']); c=b.new_context(viewport={'width':390,'height':780},device_scale_factor=2,has_touch=True); c.add_init_script(SPY); p=c.new_page(); errs=[]; p.on('pageerror',lambda e:errs.append(str(e)))
    p.goto('file://'+F); ck('all-in-one opens to 11 lessons + review',p.locator('.home .card').count()==12);
    p.click('.card:has-text("حیوانات")'); time.sleep(.3); ck('animals 15 cards',p.locator('.card').count()==15); p.click('.card >> nth=0'); time.sleep(.6); ck('sound plays, card lights',p.locator('.card.play').count()==1 and p.evaluate('__p.length')==1); time.sleep(3.3); ck('light goes off at the end',p.locator('.card.play').count()==0)
    p.click('#showbtn'); p.click('#sn'); w=p.inner_text('#sw'); p.click('#sh'); ck('big picture: next, then hide',w=='dog' and p.inner_text('#sw')=='' ); p.click('#sn'); ck('stays hidden on next',p.locator('#spic .hid').count()==1); p.click('#spic'); ck('tap reveals',p.inner_text('#sw')=='bird'); p.click('#sx')
    p.click('[data-t=game]'); p.click('.big'); time.sleep(.3); ck('game starts with 3 pictures, no words shown',p.locator('.pick .card').count()==3 and p.locator('.pick .w').count()==0);
    seen=set(); 
    def answer():
        n=p.locator('.pick .card').count(); s0=p.inner_text('.stars').count('⭐')
        for i in range(n):
            k=p.locator('.pick .card').nth(i)
            if k.is_disabled(): continue
            k.click(); 
            if p.inner_text('.stars').count('⭐')>s0: return True
        return False
    sizes=[]
    for i in range(10):
        assert answer(); sizes.append(p.locator('.pick .card').count())
        if i<9: p.wait_for_function("!document.querySelector('.pick .yes')",timeout=12000)
    p.wait_for_selector('text=آفرین',timeout=12000); ck('ten right answers wins; praise not cut off',True,sizes)
    p.click('[data-t=say]'); time.sleep(.3); ck('3 sentences',p.locator('.say').count()==3); p.click('.say >> nth=2'); time.sleep(.3); ck('sentence plays',p.locator('.say.play').count()==1)
    p.click('[data-t=chant]'); time.sleep(.3); ck('both animal chants present',p.locator('.line').count()==16); p.click('.big >> nth=0'); time.sleep(3.6); ck('line follows the song',p.locator('.line.now').count()==1 and 'monkey' in p.inner_text('.line.now'),p.inner_text('.line.now b')); p.click('.big >> nth=0'); time.sleep(.2); ck('stop works',p.locator('.line.now').count()==0 and p.evaluate("document.querySelector('.big').textContent.includes('سرود')"))
    p.go_back(); p.go_back(); ck('phone back button goes back a step',p.locator('.pick,.say').count()>0)
    p.evaluate("location.hash=''"); time.sleep(.2); p.click('.card:has-text("مرور")'); p.click('text=شروع ▶'); ck('review asks to choose first',p.is_visible('#note')); p.click('.chip >> nth=1'); p.click('.chip >> nth=5'); p.click('text=شروع ▶'); p.click('.big'); time.sleep(.3); ck('mixed review runs',p.locator('.pick .card').count()==3 and answer())
    p.evaluate("location.hash='greetings/game'"); time.sleep(.2); p.click('.big'); time.sleep(.2); ck('little ones get 2 choices',p.locator('.pick .card').count()==2)
    for f in ['wordsearch','crossword','color-cup','review']:
        p.goto(f'file://{R}/games/{f}.html'); time.sleep(.3)
        if f=='crossword':
            for i in range(80):
                if p.locator('#win.show').count(): break
                p.click('#hintBtn'); time.sleep(.02)
            time.sleep(.5); ck('crossword: hints can now finish the puzzle',p.locator('#win.show').count()==1,i)
        if f=='wordsearch': ck('word search draws',p.locator('td').count()==49);
        if f=='color-cup': p.click('text=شروع بازی'); ck('color cup starts',p.locator('.team').count()==2)
        if f=='review': ck('review page alone',p.locator('.chip').count()==11)
    ck('no errors anywhere',not errs,errs); b.close()
print(sum(r),'of',len(r)); sys.exit(0 if all(r) else 1)
