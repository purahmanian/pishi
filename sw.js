/* Pishi offline worker, v4.
 * Rules, each one learnt from a real failure:
 *  1. A saved file is answered from the phone at once. The network is never waited for, because during
 *     throttling it neither answers nor fails.
 *  2. Nothing from the network is saved here. offline.js saves files, and only after their fingerprint
 *     matches content.json, so a filter page or a cut download can never replace a lesson.
 *  3. Old copies are not deleted here. offline.js removes them once every new file is safely in place.
 */
var KEEP='pishi-keep';
self.addEventListener('install',function(){self.skipWaiting()});
self.addEventListener('activate',function(e){e.waitUntil(self.clients.claim())});
function key(u){u=new URL(u);u.search='';u.hash='';if(/\/$/.test(u.pathname))u.pathname+='index.html';return u.href}
function saved(k){return caches.open(KEEP).then(function(c){return c.match(k)}).then(function(r){
  if(r)return r;
  // saved by an older version of this site; its index page is the only one stored under "/"
  return caches.match(k).then(function(o){return o||(/index\.html$/.test(k)?caches.match(k.replace(/index\.html$/,'')):undefined)})})}
function net(req,ms){return new Promise(function(ok,no){var t=setTimeout(function(){no(new Error('timeout'))},ms);
  fetch(req).then(function(r){clearTimeout(t);ok(r)},function(e){clearTimeout(t);no(e)})})}
var MISSING='<!DOCTYPE html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>پیشی</title><body style="font-family:Tahoma,sans-serif;background:#FFF8EC;color:#333;text-align:center;padding:60px 20px;line-height:2"><div style="font-size:64px">🐱💤</div><p style="font-size:18px">این فایل هنوز روی گوشی ذخیره نشده و الان اینترنت نیست.</p><p><a href="HOME" style="display:inline-block;background:#F4A63B;color:#3a2400;border-radius:14px;padding:12px 24px;text-decoration:none;font-weight:bold">درس‌های ذخیره‌شده</a></p></body></html>';
self.addEventListener('fetch',function(e){
  var r=e.request;if(r.method!=='GET')return;var u=new URL(r.url);
  if(u.origin!==location.origin||r.url.indexOf(self.registration.scope)!==0)return;
  if(u.searchParams.has('fresh')||/content\.json$/.test(u.pathname))return; // offline.js asking the network on purpose
  var k=key(r.url),page=r.mode==='navigate';
  if(page&&/index\.html$/.test(k)&&k===new URL('index.html',self.registration.scope).href){
    // The home page runs the saver. Until offline.js has stored a checked copy, ask the network first (briefly):
    // otherwise a home page saved by an older version would be served for ever and nothing would ever update.
    e.respondWith(caches.open(KEEP).then(function(c){return c.match(k)}).then(function(r){
      return r||net(new Request(k+'?fresh='+Date.now(),{cache:'no-store'}),6000).then(function(n){return n.text().then(function(t){
        if(!n.ok||t.indexOf('PishiOffline')<0)throw new Error('not the home page');
        return new Response(t,{headers:{'Content-Type':'text/html; charset=utf-8'}})})})['catch'](function(){
          return saved(k).then(function(o){return o||new Response(MISSING.replace('HOME',self.registration.scope),{status:503,headers:{'Content-Type':'text/html; charset=utf-8'}})})})}));return}
  e.respondWith(saved(k).then(function(c){return c||net(r,20000)['catch'](function(){
    return page?new Response(MISSING.replace('HOME',self.registration.scope),{status:503,headers:{'Content-Type':'text/html; charset=utf-8'}}):Response.error()})}));
});
