/* Makes files to forward, from what is already saved on the phone: no internet needed. ES5. */
(function(){
var P=window.PishiOffline,dec=new TextDecoder(),enc=new TextEncoder();
function text(u){return P.file(u).then(function(b){return dec.decode(b)})}
function cut(s){var a=s.indexOf('<!--PISHI-DATA-->'),b=s.indexOf('<!--/PISHI-DATA-->');return a<0||b<0?null:[s.slice(0,a+17),s.slice(a+17,b),s.slice(b)]}
/* every lesson page is the same engine plus its own data, so one file = one engine + all the data */
function whole(slugs){return Promise.all(slugs.map(function(s){return text('topics/'+s+'.html')})).then(function(all){var p=all.map(cut);if(p.some(function(x){return !x}))throw new Error('format');
 return p[0][0].replace(/<title>[^<]*/,'<title>پیشی · همهٔ درس‌ها').replace(/<link rel="(manifest|apple-touch-icon)"[^>]*>/g,'')+p.map(function(x){return x[1]}).join('\n')+p[0][2].replace(/only=\{[^}]*\}/,'only=null')})}
function lesson(s){return text('topics/'+s+'.html').then(function(t){var a=t.indexOf('.push(',t.indexOf('<!--PISHI-DATA-->'))+6,b=t.indexOf(');</'+'script>',a);return JSON.parse(t.slice(a,b))})}
function bytes(b){var s=atob(b),a=new Uint8Array(s.length);for(var i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return a}
function join(l){var n=0,o=0;l.forEach(function(x){n+=x.length});var r=new Uint8Array(n);l.forEach(function(x){r.set(x,o);o+=x.length});return r}
/* one MP3 for parents: words, sentences, chant, slow chant */
function sound(s){return lesson(s).then(function(d){var k=[];d.words.forEach(function(w){k.push(w.k)});d.say.forEach(function(x){k.push(x.k)});d.chants.forEach(function(c){k.push(c.k,c.k.replace('chant','chantslow'))});
 return join(k.map(function(x){return bytes(d.audio[x])}))})}
var T=null;function crc(a){if(!T){T=[];for(var n=0;n<256;n++){var c=n;for(var k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;T[n]=c>>>0}}var r=-1;for(var i=0;i<a.length;i++)r=T[(r^a[i])&255]^(r>>>8);return(r^-1)>>>0}
function zip(files){var out=[],dir=[],at=0;files.forEach(function(f){var n=enc.encode(f[0]),d=f[1],c=crc(d),h=new DataView(new ArrayBuffer(30));
 h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,2048,true);h.setUint16(12,33,true);h.setUint32(14,c,true);h.setUint32(18,d.length,true);h.setUint32(22,d.length,true);h.setUint16(26,n.length,true);
 var g=new DataView(new ArrayBuffer(46));g.setUint32(0,0x02014b50,true);g.setUint16(4,20,true);g.setUint16(6,20,true);g.setUint16(8,2048,true);g.setUint16(14,33,true);g.setUint32(16,c,true);g.setUint32(20,d.length,true);g.setUint32(24,d.length,true);g.setUint16(28,n.length,true);g.setUint32(42,at,true);
 out.push(new Uint8Array(h.buffer),n,d);dir.push(new Uint8Array(g.buffer),n);at+=30+n.length+d.length});
 var ds=0;dir.forEach(function(x){ds+=x.length});var e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,ds,true);e.setUint32(16,at,true);return new Blob(out.concat(dir,[new Uint8Array(e.buffer)]),{type:'application/zip'})}
function pack(slugs){var F=[];function add(n,p){return function(){return p().then(function(b){F.push([n,b instanceof Uint8Array?b:new Uint8Array(b)])})}}
 var jobs=[add('pishi.html',function(){return whole(slugs).then(function(s){return enc.encode(s)})})];
 slugs.forEach(function(s){jobs.push(add('print/'+s+'.pdf',function(){return P.file('print/'+s+'-print.pdf')}));jobs.push(add('audio-home/'+s+'.mp3',function(){return sound(s)}))});
 ['color-cup','wordsearch','crossword'].forEach(function(g){jobs.push(add('games/'+g+'.html',function(){return P.file('games/'+g+'.html')}))});
 return jobs.reduce(function(p,j){return p.then(j)},Promise.resolve()).then(function(){return zip(F)})}
/* save to Downloads: a real file survives even if the browser clears its storage */
function save(blob,name){var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();document.body.removeChild(a);setTimeout(function(){URL.revokeObjectURL(a.href)},60000)}
function send(blob,name){var f;try{f=new File([blob],name,{type:blob.type})}catch(e){}
 if(f&&navigator.canShare&&navigator.canShare({files:[f]}))return navigator.share({files:[f]})['catch'](function(e){if(e&&e.name!=='AbortError')save(blob,name)});save(blob,name);return Promise.resolve()}
window.PishiShare={whole:function(s){return whole(s).then(function(t){return new Blob([t],{type:'text/html'})})},sound:function(s){return sound(s).then(function(b){return new Blob([b],{type:'audio/mpeg'})})},pack:pack,page:function(s){return P.file('topics/'+s+'.html').then(function(b){return new Blob([b],{type:'text/html'})})},save:save,send:send};
})();
