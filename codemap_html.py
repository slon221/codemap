"""codemap html - one self-contained page (.codemap/codemap.html, works offline): files, outline, search, bugs, TODO."""
import json, os, time

TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>codemap - __NAME__</title>
<style>
:root{--bg:#0f1115;--pan:#161a21;--pan2:#1c212a;--line:#262c37;--tx:#d8dde6;--mut:#8a93a3;--acc:#7cc4ff;
--fn:#7cc4ff;--cls:#ffb86b;--sig:#c792ea;--exp:#8be28b;--var:#9aa5b5;--cst:#f2d16b;--bug:#ff6b6b;--ok:#5fd38d}
@media (prefers-color-scheme:light){:root{--bg:#f6f7f9;--pan:#fff;--pan2:#f0f2f5;--line:#e2e5ea;--tx:#1d2330;--mut:#6a7384;--acc:#1f6fd1;
--fn:#1f6fd1;--cls:#b3620e;--sig:#8a3fc0;--exp:#2a8a3a;--var:#5a6475;--cst:#96760a;--bug:#d33a3a;--ok:#1d9a55}}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--tx);font:14px/1.45 system-ui,Segoe UI,sans-serif}
header{display:flex;align-items:center;gap:18px;padding:12px 18px;border-bottom:1px solid var(--line);background:var(--pan)}
header h1{font-size:16px;margin:0;font-weight:650;letter-spacing:.2px}header h1 b{color:var(--acc)}
.stats{display:flex;gap:14px;color:var(--mut);font-size:12.5px}.stats span b{color:var(--tx);font-variant-numeric:tabular-nums}
.tabs{margin-left:auto;display:flex;gap:4px}.tabs button{background:none;border:1px solid transparent;color:var(--mut);padding:6px 12px;border-radius:8px;cursor:pointer;font:inherit}
.tabs button.on{background:var(--pan2);border-color:var(--line);color:var(--tx)}.tabs .cnt{background:var(--bug);color:#fff;border-radius:9px;padding:0 6px;font-size:11px;margin-left:4px}
main{display:grid;grid-template-columns:320px 1fr;height:calc(100% - 55px)}
aside{border-right:1px solid var(--line);display:flex;flex-direction:column;min-height:0;background:var(--pan)}
input[type=search]{margin:12px;padding:8px 11px;border-radius:8px;border:1px solid var(--line);background:var(--pan2);color:var(--tx);font:inherit;outline:none}
input[type=search]:focus{border-color:var(--acc)}
.list{overflow:auto;padding:0 6px 12px}.dir{color:var(--mut);font-size:11.5px;text-transform:uppercase;letter-spacing:.6px;padding:10px 8px 4px}
.f{display:flex;justify-content:space-between;gap:8px;padding:5px 8px;border-radius:7px;cursor:pointer;white-space:nowrap}
.f:hover{background:var(--pan2)}.f.on{background:var(--pan2);box-shadow:inset 3px 0 0 var(--acc)}.f .n{overflow:hidden;text-overflow:ellipsis}.f .m{color:var(--mut);font-size:12px;font-variant-numeric:tabular-nums}
.f .bd{color:var(--bug);font-weight:700}
section{overflow:auto;padding:18px 26px;min-height:0}
h2{margin:0 0 2px;font-size:18px}.sub{color:var(--mut);margin-bottom:16px;font-size:12.5px}
.row{display:grid;grid-template-columns:86px 74px 1fr;gap:10px;padding:4px 8px;border-radius:6px;align-items:baseline}
.row:hover{background:var(--pan2)}.row .ln{color:var(--mut);font:12.5px ui-monospace,Consolas,monospace;text-align:right;font-variant-numeric:tabular-nums}
.k{font-size:11px;padding:1px 7px;border-radius:10px;border:1px solid currentColor;justify-self:start;opacity:.9}
.k.func,.k.method{color:var(--fn)}.k.class,.k.class_name,.k.extends,.k.struct,.k.interface,.k.trait,.k.impl,.k.namespace,.k.module,.k.object,.k.protocol,.k.extension,.k.record,.k.type,.k.union{color:var(--cls)}.k.signal{color:var(--sig)}.k.export,.k.onready{color:var(--exp)}
.k.var{color:var(--var)}.k.const,.k.enum{color:var(--cst)}.k.TODO,.k.FIXME,.k.BUG,.k.HACK,.k.XXX{color:var(--bug)}
.nm{font:13px ui-monospace,Consolas,monospace;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.nm b{font-weight:650}.nm i{color:var(--mut);font-style:normal}
.ind{padding-left:22px}.cp{opacity:0;margin-left:8px;cursor:pointer;color:var(--acc);font-size:12px}.row:hover .cp{opacity:1}
.filt{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}.filt label{font-size:12px;color:var(--mut);display:flex;gap:4px;align-items:center;cursor:pointer}
.bug{border:1px solid var(--line);background:var(--pan);border-radius:10px;padding:12px 14px;margin-bottom:10px}
.bug.done{opacity:.55}.bug h3{margin:0 0 6px;font-size:14.5px;display:flex;gap:8px;align-items:center}
.st{font-size:11px;padding:1px 8px;border-radius:10px;color:#fff;background:var(--bug)}.st.done{background:var(--ok)}
.loc{font:12.5px ui-monospace,Consolas,monospace;color:var(--acc);cursor:pointer}.note{color:var(--mut);font-size:13px;margin-top:3px}
.empty{color:var(--mut);padding:40px;text-align:center}
.toast{position:fixed;bottom:18px;right:18px;background:var(--pan2);border:1px solid var(--line);padding:8px 14px;border-radius:8px;opacity:0;transition:.2s}
.toast.on{opacity:1}
.hit{background:color-mix(in srgb,var(--acc) 25%,transparent);border-radius:3px}
</style></head><body>
<header><h1><b>codemap</b> · __NAME__</h1><div class="stats" id="stats"></div>
<div class="tabs"><button data-t="code" class="on">Code</button><button data-t="bugs">Bugs<span class="cnt" id="bc"></span></button><button data-t="todo">TODO</button></div></header>
<main><aside><input type="search" id="q" placeholder="Search files or functions…  ( / )"><div class="list" id="files"></div></aside>
<section id="view"></section></main><div class="toast" id="toast"></div>
<script>
const D=__DATA__;
const $=s=>document.querySelector(s),esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let tab='code',cur=null,q='',kinds=new Set(['func','method','class','signal','export','onready','const','enum','var','class_name','extends']);
const CONT=new Set(['class','struct','interface','enum','trait','impl','namespace','module','object','protocol','extension','record','type','union']);
const grp=k=>CONT.has(k)&&k!='enum'?'class':k;
const files=Object.keys(D.files).sort(),openBugs=D.bugs.filter(b=>b.status!='done');
const bugsIn=f=>openBugs.filter(b=>b.at.some(a=>a.file==f)).length;
const nsym=Object.values(D.files).reduce((a,f)=>a+f.sy.length,0),nfn=Object.values(D.files).reduce((a,f)=>a+f.sy.filter(s=>s.k=='func'||s.k=='method').length,0);
$('#stats').innerHTML=`<span><b>${files.length}</b> files</span><span><b>${nfn}</b> functions</span><span><b>${nsym}</b> symbols</span><span>indexed ${esc(D.time)}</span>`;
$('#bc').textContent=openBugs.length||'';if(!openBugs.length)$('#bc').remove();
function toast(t){const e=$('#toast');e.textContent=t;e.classList.add('on');setTimeout(()=>e.classList.remove('on'),1400)}
function copy(t){navigator.clipboard&&navigator.clipboard.writeText(t);toast('copied: '+t)}
function hl(s){if(!q)return esc(s);const i=s.toLowerCase().indexOf(q);return i<0?esc(s):esc(s.slice(0,i))+'<span class=hit>'+esc(s.slice(i,i+q.length))+'</span>'+esc(s.slice(i+q.length))}
function renderFiles(){let h='',last=null;
 for(const f of files){const F=D.files[f],m=!q||f.toLowerCase().includes(q)||F.sy.some(s=>s.n.toLowerCase().includes(q));if(!m)continue;
  const dir=f.includes('/')?f.slice(0,f.lastIndexOf('/')):'.';if(dir!=last){h+=`<div class=dir>${esc(dir)}</div>`;last=dir}
  const b=bugsIn(f),nf=F.sy.filter(s=>s.k=='func'||s.k=='method').length;
  h+=`<div class="f${f==cur?' on':''}" data-f="${esc(f)}"><span class=n>${hl(f.split('/').pop())}</span><span class=m>${b?`<span class=bd>● ${b}</span> `:''}${nf} fn</span></div>`}
 $('#files').innerHTML=h||'<div class=empty>nothing</div>';
 document.querySelectorAll('.f').forEach(e=>e.onclick=()=>{cur=e.dataset.f;tab='code';setTab();render()})}
function span(s){return s.e==s.l?''+s.l:s.l+'–'+s.e}
function renderCode(){if(!cur){ // widok wynikow szukania albo powitanie
  if(q){let h='<h2>Results</h2><div class=sub>symbols matching “'+esc(q)+'”</div>',n=0;
   for(const f of files)for(const s of D.files[f].sy)if(s.n.toLowerCase().includes(q)&&n++<300)
    h+=`<div class=row><span class=ln>${span(s)}</span><span class="k ${s.k}">${s.k}</span><span class=nm><b>${hl(s.n)}</b><i>${esc(s.sig||'')}</i> <span class=loc data-f="${esc(f)}">${esc(f)}</span></span></div>`;
   $('#view').innerHTML=n?h:'<div class=empty>no matches</div>';
   document.querySelectorAll('.loc').forEach(e=>e.onclick=()=>{cur=e.dataset.f;q='';$('#q').value='';renderFiles();render()});return}
  $('#view').innerHTML='<div class=empty>Pick a file on the left, or start typing to search.</div>';return}
 const F=D.files[cur];let h=`<h2>${esc(cur.split('/').pop())}</h2><div class=sub>${esc(cur)} · ${F.n} lines</div><div class=filt>`;
 for(const k of ['func','class','signal','export','onready','const','enum','var'])h+=`<label><input type=checkbox data-k=${k} ${kinds.has(k)?'checked':''}>${k}</label>`;
 h+='</div>';
 for(const s of F.sy){if(!kinds.has(grp(s.k))&&!(s.k=='method'&&kinds.has('func'))&&!['class_name','extends'].includes(s.k))continue;
  h+=`<div class="row${s.p?' ind':''}"><span class=ln>${span(s)}</span><span class="k ${s.k}">${s.k}</span><span class=nm><b>${hl(s.n)}</b><i>${esc(s.sig||'')}</i>${['func','method'].includes(s.k)?`<span class=cp data-c="codemap show ${esc(cur.split('/').pop())} ${esc((s.p?s.p+'.':'')+s.n)}">copy</span>`:''}</span></div>`}
 for(const t of F.td)h+=`<div class=row><span class=ln>${t.l}</span><span class="k ${t.t}">${t.t}</span><span class=nm>${esc(t.m)}</span></div>`;
 const bs=D.bugs.filter(b=>b.at.some(a=>a.file==cur));if(bs.length)h+='<h2 style="margin-top:22px">Bugs in this file</h2>'+bs.map(bugCard).join('');
 $('#view').innerHTML=h;
 document.querySelectorAll('.filt input').forEach(e=>e.onchange=()=>{e.checked?kinds.add(e.dataset.k):kinds.delete(e.dataset.k);render()});
 document.querySelectorAll('.cp').forEach(e=>e.onclick=()=>copy(e.dataset.c))}
function bugCard(b){const L=b.at.map(a=>{const F=D.files[a.file],nm=a.func.split('.').pop(),s=F&&F.sy.find(x=>x.n==nm);
  return `<div><span class=loc data-f="${esc(a.file)}">${esc(a.file)}${s?':'+span(s):' (function is gone!)'} → ${esc(a.func)}()</span>${a.note?`<div class=note>${esc(a.note)}</div>`:''}</div>`}).join('')||'<div class=note>location: not found yet</div>';
 return `<div class="bug ${b.status=='done'?'done':''}"><h3><span class="st ${b.status=='done'?'done':''}">${b.status=='done'?'fixed':'open'}</span>#${b.id} ${esc(b.desc)}</h3>${L}${b.notes.map(n=>`<div class=note>• ${esc(n)}</div>`).join('')}${b.fix?`<div class=note>✔ ${esc(b.fix)}</div>`:''}<div class=note style="font-size:11.5px">added ${esc(b.added||'')}</div></div>`}
function renderBugs(){const bs=[...openBugs,...D.bugs.filter(b=>b.status=='done')];
 $('#view').innerHTML='<h2>Bugs</h2><div class=sub>add one: <code>/bug description</code> in Claude Code · '+openBugs.length+' open</div>'+(bs.map(bugCard).join('')||'<div class=empty>No bugs 🎉</div>');
 document.querySelectorAll('.loc').forEach(e=>e.onclick=()=>{cur=e.dataset.f;tab='code';setTab();renderFiles();render()})}
function renderTodo(){let h='<h2>TODO / FIXME</h2><div class=sub>comments in the code</div>',n=0;
 for(const f of files)for(const t of D.files[f].td){n++;h+=`<div class=row><span class=ln>${t.l}</span><span class="k ${t.t}">${t.t}</span><span class=nm>${esc(t.m)} <span class=loc data-f="${esc(f)}">${esc(f)}</span></span></div>`}
 $('#view').innerHTML=n?h:'<div class=empty>No TODOs</div>';document.querySelectorAll('.loc').forEach(e=>e.onclick=()=>{cur=e.dataset.f;tab='code';setTab();renderFiles();render()})}
function setTab(){document.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t==tab))}
function render(){tab=='code'?renderCode():tab=='bugs'?renderBugs():renderTodo()}
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{tab=b.dataset.t;setTab();render()});
$('#q').oninput=e=>{q=e.target.value.trim().toLowerCase();if(q)cur=null;renderFiles();render()};
document.addEventListener('keydown',e=>{if(e.key=='/'&&document.activeElement!=$('#q')){e.preventDefault();$('#q').focus()}});
renderFiles();render();
</script></body></html>"""


def write(root, idx, bugs, out=None):
    files = {}
    for r, f in idx['files'].items():
        files[r] = {'n': f['n'], 'td': f['td'],
                    'sy': [{'k': s['k'], 'n': s['n'], 'l': s['l'], 'e': s['e'], **({'p': s['p']} if s.get('p') else {}),
                            'sig': _sig(s)} for s in f['sy']]}
    data = {'files': files, 'bugs': bugs.get('bugs', []), 'time': time.strftime('%Y-%m-%d %H:%M')}
    html = TEMPLATE.replace('__NAME__', os.path.basename(root.rstrip('\\/')) or root).replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
    p = out or os.path.join(root, '.codemap', 'codemap.html')
    open(p, 'w', encoding='utf-8').write(html)
    return p


def _sig(s):
    sg = s.get('s', ''); i = sg.find(s['n'])
    if s['k'] in ('class_name', 'extends', 'enum') or i < 0: return ''
    return sg[i + len(s['n']):].strip()[:90]
