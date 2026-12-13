"""把当天数据渲染成 HTML 日报（单文件、无外部依赖，双击即可用浏览器打开）。"""
import json, os, re, html, glob
from collections import Counter

CSS = r"""
:root{--bg:#f6f7f9;--card:#fff;--ink:#1a1d23;--sub:#5d6573;--mute:#8a93a3;--line:#e6e8ec;
--acc:#2563eb;--acc-soft:#e8effd;--up:#0f8a5f;--up-soft:#e3f5ec;--new:#c2410c;--new-soft:#fdeee4;
--bar:#cfdcf8;--shadow:0 1px 2px rgba(16,24,40,.05)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0f1115;--card:#171a21;--ink:#e8eaef;
--sub:#a8b0bd;--mute:#727b8a;--line:#262a33;--acc:#7aa2ff;--acc-soft:#1b2540;--up:#4cc794;--up-soft:#12281f;
--new:#ff9a62;--new-soft:#2d1c12;--bar:#243560;--shadow:none}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.wrap{max-width:1080px;margin:0 auto;padding:28px 16px 64px}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:20px}
h1{font-size:26px;margin:0;letter-spacing:.5px}
.date{color:var(--sub);font-size:14px;margin-top:2px}
.nav a{font-size:13px;color:var(--acc);padding:6px 12px;border:1px solid var(--line);border-radius:999px;background:var(--card);margin-left:6px;display:inline-block}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:24px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow);min-width:0}
.tile .k{font-size:12px;color:var(--mute)}
.tile .v{font-size:24px;font-weight:650;margin-top:2px;font-variant-numeric:tabular-nums}
.tile .v.sm{font-size:15px;line-height:1.4;margin-top:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tile .v small{font-size:13px;color:var(--up);font-weight:600}
h2{font-size:18px;margin:32px 0 12px;display:flex;align-items:center;gap:8px}
h2 .hint{font-size:12px;font-weight:400;color:var(--mute)}
.insight{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:12px}
.box{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;box-shadow:var(--shadow)}
.box h3{margin:0 0 10px;font-size:14px;color:var(--sub);font-weight:600}
.box ul{margin:0;padding:0;list-style:none}
.box li{padding:8px 0;border-top:1px dashed var(--line);font-size:14px}
.box li:first-child{border-top:0;padding-top:0}
.box li b{display:block;font-size:14.5px;margin-bottom:2px}
.box li b a{color:var(--acc)}
.box li span{color:var(--sub)}
.bar-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0 12px}
.tabs{display:flex;gap:4px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:4px}
.tabs button{border:0;background:none;color:var(--sub);font:inherit;font-size:14px;padding:6px 14px;border-radius:7px;cursor:pointer}
.tabs button.on{background:var(--acc-soft);color:var(--acc);font-weight:600}
.tabs button em{font-style:normal;font-size:12px;color:var(--mute);margin-left:4px}
input,select{font:inherit;font-size:14px;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:10px;padding:7px 12px;outline:none}
input{flex:1;min-width:160px}
input:focus,select:focus{border-color:var(--acc)}
.list{display:flex;flex-direction:column;gap:8px}
.item{display:grid;grid-template-columns:34px 1fr auto;gap:12px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
.item:hover{border-color:var(--acc)}
.rank{font-size:15px;font-weight:700;color:var(--mute);text-align:center;padding-top:1px;font-variant-numeric:tabular-nums}
.item:nth-child(-n+3) .rank{color:var(--acc)}
.name{font-size:15.5px;font-weight:600;word-break:break-all}
.name .own{color:var(--mute);font-weight:400}
.name a:hover{color:var(--acc)}
.badges{display:inline-flex;gap:6px;margin-left:6px;vertical-align:2px}
.b{font-size:11.5px;padding:1px 7px;border-radius:999px;background:var(--bg);color:var(--sub);border:1px solid var(--line);font-weight:500;white-space:nowrap}
.b.new{background:var(--new-soft);color:var(--new);border-color:transparent}
.desc{color:var(--sub);font-size:14px;margin-top:3px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.tags{margin-top:6px;display:flex;gap:6px;flex-wrap:wrap}
.tags span{font-size:12px;color:var(--acc)}
.num{text-align:right;min-width:128px}
.num .big{font-size:18px;font-weight:700;color:var(--up);font-variant-numeric:tabular-nums;white-space:nowrap}
.num .lab{font-size:11.5px;color:var(--mute)}
.num .meta{font-size:12.5px;color:var(--sub);margin-top:4px;white-space:nowrap;font-variant-numeric:tabular-nums}
.meter{height:4px;background:var(--line);border-radius:4px;margin-top:6px;overflow:hidden}
.meter i{display:block;height:100%;background:var(--acc);border-radius:4px}
.cloud{display:flex;flex-wrap:wrap;gap:8px}
.cloud span{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:13.5px}
.cloud span em{font-style:normal;color:var(--mute);margin-left:4px;font-size:12px}
.empty{color:var(--mute);text-align:center;padding:40px 0}
.note{font-size:12px;color:var(--mute);margin-top:28px;line-height:1.8}
.days{display:flex;flex-direction:column;gap:8px}
.days a{display:flex;justify-content:space-between;gap:12px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
.days a:hover{border-color:var(--acc)}
.days b{font-size:16px}.days span{color:var(--sub);font-size:14px;text-align:right}
@media (max-width:760px){.tiles{grid-template-columns:repeat(2,1fr)}.insight{grid-template-columns:1fr}
.item{grid-template-columns:26px 1fr}.num{grid-column:2;text-align:left;display:flex;gap:12px;align-items:baseline;flex-wrap:wrap;min-width:0}
.num .meter{display:none}.num .meta{margin:0}.tabs{width:100%;overflow-x:auto}}
"""

JS = r"""
const D=JSON.parse(document.getElementById('data').textContent);
let tab='trend';const q=document.getElementById('q'),lang=document.getElementById('lang'),list=document.getElementById('list');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=n=>n==null?'?':n>=10000?(n/10000).toFixed(1).replace(/\.0$/,'')+' 万':n.toLocaleString('zh-CN');
function draw(){
 const kw=q.value.trim().toLowerCase(),lg=lang.value;
 let rows=D[tab].filter(r=>(!lg||r.lang===lg)&&(!kw||(r.name+r.desc+r.tags.join(' ')).toLowerCase().includes(kw)));
 const key=tab==='trend'?'gained':'spd',mx=Math.max(1,...D[tab].map(r=>r[key]));
 list.innerHTML=rows.length?rows.map((r,i)=>{
  const [own,rep]=r.name.split('/');
  const big=tab==='trend'?`+${fmt(r.gained)}`:`${fmt(r.spd)}`;
  const lab=tab==='trend'?'今日新增星':'日均涨星';
  const meta=tab==='trend'?`总 ${fmt(r.stars)} 星`:`总 ${fmt(r.stars)} 星 · ${r.age} 天前创建`+(r.delta!=null?` · 较上次采集 +${fmt(r.delta)}`:'');
  return `<div class="item"><div class="rank">${i+1}</div><div style="min-width:0">
   <div class="name"><a href="${esc(r.url)}" target="_blank"><span class="own">${esc(own)} / </span>${esc(rep)}</a>
   <span class="badges">${r.isnew?'<span class="b new">首次上榜</span>':''}${r.lang?`<span class="b">${esc(r.lang)}</span>`:''}</span></div>
   <div class="desc" title="${esc(r.desc)}">${esc(r.desc)}</div>
   ${r.tags.length?`<div class="tags">${r.tags.map(t=>`<span>#${esc(t)}</span>`).join('')}</div>`:''}</div>
   <div class="num"><div class="big">${big}</div><div class="lab">${lab}</div><div class="meta">${meta}</div>
   <div class="meter"><i style="width:${Math.max(3,r[key]/mx*100)}%"></i></div></div></div>`}).join('')
  :'<div class="empty">没有匹配的项目</div>';
}
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('on'));b.classList.add('on');tab=b.dataset.t;draw()});
q.oninput=draw;lang.onchange=draw;draw();
"""

def e(s): return html.escape(str(s or ""))

def linkify(text, names):
    """把洞察文本里的 **粗体** 转成 <b>"""
    t = e(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)

def page(title, body, extra_head=""):
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title>
<style>{CSS}</style>{extra_head}</head><body><div class="wrap">{body}</div></body></html>"""

def render_day(root, today, new7, new30, trend, tr, zh, first_seen, topics_zh):
    def item(r, trend_mode=False):
        return {"name": r["name"], "url": r["url"], "desc": tr(r["name"], r["desc"]),
                "lang": r.get("lang") or "", "stars": r.get("stars"),
                "gained": r.get("stars_gained", 0), "spd": r.get("stars_per_day", 0),
                "age": r.get("age_days"), "delta": r.get("delta"),
                "isnew": bool(first_seen) and r["name"] in first_seen,
                "tags": [zh.get("topic:" + t, t) for t in r.get("topics", [])][:4]}
    T = [item(r) for r in sorted(trend, key=lambda x: -x["stars_gained"])]
    N7 = [item(r) for r in sorted(new7, key=lambda x: -x["stars_per_day"])[:30]]
    n7 = {r["name"] for r in new7}
    N30 = [item(r) for r in sorted(new30, key=lambda x: -x["stars_per_day"]) if r["name"] not in n7][:30]
    data = {"trend": T, "n7": N7, "n30": N30}
    langs = sorted({r["lang"] for L in data.values() for r in L if r["lang"]})

    top = T[0] if T else None
    fastest = N7[0] if N7 else None
    tiles = f"""<div class="tiles">
<div class="tile"><div class="k">今日热榜项目</div><div class="v">{len(T)}</div></div>
<div class="tile"><div class="k">首次上榜</div><div class="v{' sm' if first_seen is None else ''}">{'首日建档，明天起统计' if first_seen is None else sum(1 for L in data.values() for r in L if r['isnew'])}</div></div>
<div class="tile"><div class="k">今日涨星冠军</div><div class="v sm">{e(top['name'].split('/')[1]) if top else '-'} <small>+{top['gained'] if top else 0}</small></div></div>
<div class="tile"><div class="k">新项目中涨得最快</div><div class="v sm">{e(fastest['name'].split('/')[1]) if fastest else '-'} <small>{fastest['spd'] if fastest else 0} 星/天</small></div></div>
</div>"""

    ins_path = os.path.join(root, "data", "洞察", f"{today}.json")
    ins = ""
    if os.path.exists(ins_path):
        I = json.load(open(ins_path))
        urlmap = {r["name"].split("/")[1].lower(): r["url"] for L in data.values() for r in L}
        urlmap.update({r["name"].lower(): r["url"] for L in data.values() for r in L})
        def li(x):
            t = e(x.get("title", "")); u = urlmap.get(str(x.get("title", "")).lower())
            if u: t = f'<a href="{e(u)}" target="_blank">{t}</a>'
            return f"<li><b>{t}</b><span>{linkify(x.get('text',''), None)}</span></li>"
        ins = f"""<h2>需求洞察 <span class="hint">由 Claude 根据当天数据总结</span></h2><div class="insight">
<div class="box"><h3>🔥 今日值得关注</h3><ul>{''.join(li(x) for x in I.get('highlights', []))}</ul></div>
<div class="box"><h3>📈 需求趋势</h3><ul>{''.join(li(x) for x in I.get('trends', []))}</ul></div>
<div class="box"><h3>💡 机会点</h3><ul>{''.join(li(x) for x in I.get('opportunities', []))}</ul></div></div>"""

    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    cloud = "".join(f"<span>{e(t)}<em>{n}</em></span>" for t, n in topics_zh)
    body = f"""<header><div><h1>GitHub 需求雷达</h1><div class="date">{today} · 每天自动收集 GitHub 涨星最快的项目</div></div>
<div class="nav"><a href="index.html">日历</a></div></header>
{tiles}{ins}
<h2>项目榜单</h2>
<div class="bar-row"><div class="tabs">
<button class="on" data-t="trend">今日热榜<em>{len(T)}</em></button>
<button data-t="n7">近 7 天新项目<em>{len(N7)}</em></button>
<button data-t="n30">近 30 天新项目<em>{len(N30)}</em></button></div>
<input id="q" placeholder="搜索项目名、简介或话题…"><select id="lang"><option value="">全部语言</option>{''.join(f'<option>{e(l)}</option>' for l in langs)}</select></div>
<div class="list" id="list"></div>
<h2>新项目热门话题 <span class="hint">数字为出现该话题的项目数</span></h2><div class="cloud">{cloud}</div>
<div class="note">说明：今日热榜来自 GitHub Trending，包含老项目；新项目榜只收近 7 / 30 天内创建、星数 20 以上的项目，按「日均涨星 = 总星数 ÷ 创建天数」排序，近 30 天榜已去掉与近 7 天榜重复的项目。「较上次采集」为与上一次收集相比新增的星数。</div>
<script type="application/json" id="data">{data_json}</script>
<script>{JS}</script>"""
    out = os.path.join(root, "日报", f"{today}.html")
    open(out, "w").write(page(f"GitHub 需求雷达 {today}", body))
    render_index(root)
    return out

CAL_CSS = r"""
.cal-head{display:flex;align-items:center;gap:8px;margin:0 0 12px}
.cal-head .ym{font-size:20px;font-weight:650;flex:1;font-variant-numeric:tabular-nums}
.cal-head button{font:inherit;font-size:14px;color:var(--acc);background:var(--card);border:1px solid var(--line);border-radius:999px;padding:6px 14px;cursor:pointer}
.cal-head button:hover:not(:disabled){border-color:var(--acc)}
.cal-head button:disabled{color:var(--mute);cursor:default;opacity:.5}
.grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}
.dow{font-size:12px;color:var(--mute);text-align:center;padding:2px 0 4px}
.cell{min-height:96px;border-radius:12px;padding:8px 10px;border:1px solid transparent;display:flex;flex-direction:column;min-width:0}
.cell .d{font-size:14px;font-weight:600;width:26px;height:26px;line-height:26px;text-align:center;margin-left:-4px;border-radius:999px;font-variant-numeric:tabular-nums}
.cell.none .d{color:var(--mute);font-weight:400}
.cell.has{background:var(--card);border-color:var(--line);box-shadow:var(--shadow);cursor:pointer}
.cell.has:hover,.cell.has:focus-visible{border-color:var(--acc);outline:none}
.cell.today .d{background:var(--acc);color:var(--card)}
.cell .p{margin-top:auto;font-size:13px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cell .g{font-size:12px;color:var(--up);font-weight:600;font-variant-numeric:tabular-nums}
.pop{position:absolute;z-index:9;width:340px;max-width:calc(100vw - 24px);background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:0 8px 28px rgba(16,24,40,.16);pointer-events:none;display:none}
.pop h4{margin:0 0 2px;font-size:14px}
.pop .top{font-size:13px;color:var(--sub);margin-bottom:8px}
.pop .top b{color:var(--up)}
.pop ul{margin:0;padding:0;list-style:none}
.pop li{font-size:13px;padding:6px 0;border-top:1px dashed var(--line);color:var(--sub);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.pop li b{color:var(--ink)}
.pop .go{font-size:12px;color:var(--acc);margin-top:6px}
.mlist{display:none;margin-top:20px}
@media (max-width:760px){.cell{min-height:52px;padding:6px;align-items:center}.cell .d{margin:0}
.cell .p,.cell .g{display:none}.cell.has::after{content:"";width:6px;height:6px;border-radius:50%;background:var(--up);margin-top:4px}
.mlist{display:flex}.pop{display:none!important}}
"""

CAL_JS = r"""
const DAYS=JSON.parse(document.getElementById('days').textContent);
const keys=Object.keys(DAYS).sort();
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const pad=n=>String(n).padStart(2,'0');
const now=new Date(),todayKey=`${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}`;
const last=keys.length?keys[keys.length-1]:todayKey, first=keys.length?keys[0]:todayKey;
const ymOf=k=>k.slice(0,7), minYM=ymOf(first), maxYM=ymOf(last>todayKey?last:todayKey);
let [y,m]=last.split('-').map(Number);
const grid=document.getElementById('grid'),ym=document.getElementById('ym'),pop=document.getElementById('pop'),
 mlist=document.getElementById('mlist'),prev=document.getElementById('prev'),next=document.getElementById('next');
function draw(){
 const cur=`${y}-${pad(m)}`; ym.textContent=`${y} 年 ${m} 月`;
 prev.disabled=cur<=minYM; next.disabled=cur>=maxYM;
 const lead=(new Date(y,m-1,1).getDay()+6)%7, n=new Date(y,m,0).getDate();
 let h=['一','二','三','四','五','六','日'].map(w=>`<div class="dow">${w}</div>`).join('')+'<div></div>'.repeat(lead), rows='';
 for(let d=1;d<=n;d++){
  const k=`${cur}-${pad(d)}`, v=DAYS[k], t=k===todayKey?' today':'';
  if(v){h+=`<a class="cell has${t}" href="${k}.html" data-k="${k}"><span class="d">${d}</span>`+
    (v.top?`<span class="p">${esc(v.top)}</span><span class="g">+${v.gained.toLocaleString('zh-CN')}</span>`:'')+`</a>`;
   rows=`<a href="${k}.html"><b>${k}</b><span>${v.top?`涨星冠军 ${esc(v.top)} +${v.gained}`:''}</span></a>`+rows;}
  else h+=`<div class="cell none${t}"><span class="d">${d}</span></div>`;
 }
 grid.innerHTML=h; mlist.innerHTML=rows||'<div class="empty">这个月还没有日报</div>'; pop.style.display='none';
 grid.querySelectorAll('.cell.has').forEach(c=>{c.onmouseenter=c.onfocus=()=>show(c);c.onmouseleave=c.onblur=()=>pop.style.display='none'});
}
function show(c){
 const k=c.dataset.k,v=DAYS[k];
 pop.innerHTML=`<h4>${k}</h4>`+(v.top?`<div class="top">涨星冠军 ${esc(v.top)} <b>+${v.gained.toLocaleString('zh-CN')}</b></div>`:'')+
  (v.hl.length?`<ul>${v.hl.map(x=>`<li><b>${esc(x[0])}</b>　${esc(x[1])}</li>`).join('')}</ul>`:'<div class="top">当天没有洞察摘要</div>')+
  '<div class="go">点击查看完整日报 →</div>';
 pop.style.display='block';
 const r=c.getBoundingClientRect(),pw=pop.offsetWidth,ph=pop.offsetHeight,vw=document.documentElement.clientWidth;
 const left=Math.min(Math.max(12,r.left),vw-pw-12);
 const below=r.bottom+8+ph<=window.innerHeight||r.top-8-ph<0;
 pop.style.left=left+window.scrollX+'px';
 pop.style.top=(below?r.bottom+8:r.top-8-ph)+window.scrollY+'px';
}
function step(d){m+=d;if(m<1){m=12;y--}if(m>12){m=1;y++}draw()}
prev.onclick=()=>step(-1);next.onclick=()=>step(1);
document.getElementById('latest').onclick=()=>{[y,m]=last.split('-').map(Number);draw()};
draw();
"""

def render_index(root):
    """日历首页：点某天进入当天日报；同时给每篇日报补上「前一天 / 日历 / 后一天」导航。"""
    days = {}
    for p in sorted(glob.glob(os.path.join(root, "data", "20??-??-??.json"))):
        d = os.path.basename(p)[:-5]
        if not os.path.exists(os.path.join(root, "日报", f"{d}.html")): continue
        D = json.load(open(p)); t = sorted(D.get("trending", []), key=lambda x: -x.get("stars_gained", 0))
        hl = []
        ip = os.path.join(root, "data", "洞察", f"{d}.json")
        if os.path.exists(ip):
            try: hl = [[x.get("title", ""), re.sub(r"\*\*(.+?)\*\*", r"\1", x.get("text", ""))] for x in json.load(open(ip)).get("highlights", [])][:5]
            except Exception: hl = []
        days[d] = {"top": t[0]["name"].split("/")[1] if t else "", "gained": t[0].get("stars_gained", 0) if t else 0, "hl": hl}
    keys = sorted(days)
    off = ' aria-disabled="true" style="opacity:.4;pointer-events:none"'
    for i, d in enumerate(keys):
        a = f'<a href="{keys[i-1]}.html">← {keys[i-1][5:]}</a>' if i > 0 else f'<a{off}>← 前一天</a>'
        b = f'<a href="{keys[i+1]}.html">{keys[i+1][5:]} →</a>' if i < len(keys) - 1 else f'<a{off}>后一天 →</a>'
        nav = f'<div class="nav">{a}<a href="index.html">日历</a>{b}</div>'
        fp = os.path.join(root, "日报", f"{d}.html"); s = open(fp).read()
        s2 = re.sub(r'<div class="nav">.*?</div>', lambda _: nav, s, count=1, flags=re.S)
        if s2 != s: open(fp, "w").write(s2)
    data_json = json.dumps(days, ensure_ascii=False).replace("</", "<\\/")
    sub = f"共 {len(keys)} 期 · 最新 {keys[-1]} · 点击日期查看当天日报" if keys else "还没有日报"
    body = f"""<header><div><h1>GitHub 需求雷达 · 日报日历</h1><div class="date">{sub}</div></div></header>
<div class="cal-head"><div class="ym" id="ym"></div><button id="prev" aria-label="上个月">‹ 上月</button><button id="latest">最新</button><button id="next" aria-label="下个月">下月 ›</button></div>
<div class="grid" id="grid"></div><div class="days mlist" id="mlist"></div><div class="pop" id="pop"></div>
<div class="note">格子里是当天 GitHub 热榜的涨星冠军和它当天新增的星数；鼠标停在某天可预览当天洞察要点。灰色日期表示当天没有生成日报。</div>
<script type="application/json" id="days">{data_json}</script><script>{CAL_JS}</script>"""
    open(os.path.join(root, "日报", "index.html"), "w").write(page("GitHub 需求雷达 · 日报日历", body, f"<style>{CAL_CSS}</style>"))
