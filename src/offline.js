/* Keeps the whole course on the phone. ES5.
 * Downloads one file at a time, checks its SHA-256 fingerprint, and only then swaps it in. Stops and resumes freely. */
(function(){
var KEEP='pishi-keep',S={total:0,have:0,bytes:0,left:0,files:{},busy:false,fail:false,fresh:false,ready:false},subs=[],running=false,wait=0,tm=null;
var can=!!(window.caches&&navigator.serviceWorker&&window.crypto&&crypto.subtle&&window.Promise);
function tell(){for(var i=0;i<subs.length;i++)subs[i](S)}
function abs(u){return new URL(u,document.baseURI).href}
function hex(b){var a=new Uint8Array(b),s='';for(var i=0;i<a.length;i++)s+=('0'+a[i].toString(16)).slice(-2);return s}
/* gives up when nothing has arrived for `quiet` ms, so a slow line is fine but a dead one is not */
function get(u,quiet){return new Promise(function(ok,no){var x=new XMLHttpRequest(),t;function arm(){clearTimeout(t);t=setTimeout(function(){x.abort();no(new Error('quiet'))},quiet)}
 x.open('GET',u+'?fresh='+Date.now());x.responseType='arraybuffer';x.onprogress=arm;x.onload=function(){clearTimeout(t);x.status===200?ok(x.response):no(new Error('status '+x.status))};x.onerror=function(){clearTimeout(t);no(new Error('net'))};arm();x.send()})}
var TYPE={html:'text/html; charset=utf-8',pdf:'application/pdf',js:'text/javascript',svg:'image/svg+xml',png:'image/png',webmanifest:'application/manifest+json',json:'application/json'};
function put(c,u,buf,h){var x=TYPE[u.split('.').pop()]||'application/octet-stream';return c.put(abs(u),new Response(buf,{headers:{'Content-Type':x,'Content-Length':String(buf.byteLength),'X-Pishi':h}}))}
function parse(buf){var d=JSON.parse(new TextDecoder().decode(buf));if(!d||!d.files||d.files.length<5)throw new Error('bad list');return d}
function list(c){return get(abs('content.json'),12000).then(function(b){var d=parse(b);return c.put(abs('content.json'),new Response(b,{headers:{'Content-Type':'application/json'}})).then(function(){S.live=true;return d})})['catch'](function(){
  S.live=false;return c.match(abs('content.json')).then(function(r){return r?r.arrayBuffer().then(parse):null})})}
function count(c,L){var p=[];S.files={};S.total=L.length;S.have=0;S.left=0;L.forEach(function(f){p.push(c.match(abs(f.u)).then(function(r){var ok=r&&r.headers.get('X-Pishi')===f.h;S.files[f.u]=r?(ok?'ok':'old'):'no';if(ok)S.have++;else S.left+=f.b}))});return Promise.all(p)}
function one(c,f){return caches.match(abs(f.u)).then(function(o){return o?o.arrayBuffer():null}).then(function(b){ // an older copy may already be the right one
   return b?crypto.subtle.digest('SHA-256',b).then(function(d){return hex(d)===f.h?b:null}):null}).then(function(b){
   return b||get(abs(f.u),30000).then(function(n){return crypto.subtle.digest('SHA-256',n).then(function(d){if(hex(d)!==f.h)throw new Error('not the real file');return n})})}).then(function(b){return put(c,f.u,b,f.h)}).then(function(){if(S.files[f.u]==='old'&&f.u==='index.html')S.fresh=true;S.files[f.u]='ok';S.have++;S.left-=f.b;tell()})}
function run(){if(!can||running)return;running=true;clearTimeout(tm);S.busy=true;S.fail=false;tell();
 caches.open(KEEP).then(function(c){return list(c).then(function(d){if(!d)throw new Error('no list');return count(c,d.files).then(function(){S.ready=true;tell();
   var todo=d.files.filter(function(f){return S.files[f.u]!=='ok'}),bad=0;if(!S.live&&todo.length)throw new Error('offline');
   return todo.reduce(function(p,f){return p.then(function(){if(bad>1)return;return one(c,f)['catch'](function(e){bad++;S.why=String(e&&e.message)})})},Promise.resolve()).then(function(){if(S.have<S.total)throw new Error('some')})})})})
 .then(function(){wait=0;S.busy=false;running=false;tell();return caches.keys().then(function(k){return Promise.all(k.map(function(n){return n!==KEEP&&/^pishi-/.test(n)?caches['delete'](n):0}))})})
 ['catch'](function(){running=false;S.busy=false;S.fail=S.have<S.total;tell();if(S.fail){wait=Math.min(wait?wait*2:15,600);tm=setTimeout(run,wait*1000)}})}
window.addEventListener('online',function(){wait=0;run()});
document.addEventListener('visibilitychange',function(){if(!document.hidden&&(S.fail||!S.ready))run()});
/* read a course file: from the phone if saved, else from the network */
function file(u){return caches.match(abs(u)).then(function(r){return r?r.arrayBuffer():get(abs(u),30000)})}
window.PishiOffline={can:can,start:run,on:function(f){subs.push(f);f(S)},file:file,
 keepSafe:function(){return navigator.storage&&navigator.storage.persist?navigator.storage.persist()['catch'](function(){return false}):Promise.resolve(false)}};
})();
