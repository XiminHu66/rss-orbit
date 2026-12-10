const $ = id => document.getElementById(id);
const el = (tag, text, cls) => Object.assign(document.createElement(tag), {textContent:text, className:cls || ""});
const demo = window.ORBIT_DEMO;
let feed, active, expanded = new Set();
const stamp = value => value ? new Date(value).toLocaleString("zh-CN",{hour12:false}) : "日期未知";
function choice(parent, id, label) {
  const button = el("button", label);
  button.setAttribute("aria-pressed", String(id === active));
  button.onclick = () => { location.hash = encodeURIComponent(id); };
  parent.append(button);
}
function render() {
  if (!feed) return;
  try { active = decodeURIComponent(location.hash.slice(1)) || "all"; } catch { active = "all"; }
  const focusKey = document.activeElement?.closest("details")?.dataset.key;
  const sources = new Map(feed.sources.map(s => [s.id,s]));
  if (!sources.has(active) && active !== "hot") active="all";
  $("views").replaceChildren(); $("sources").replaceChildren();
  choice($("views"),"all","常看来源"); choice($("views"),"hot","今日热点");
  for (const s of sources.values()) choice($("sources"),s.id,s.name+(s.stale?" · 暂不可用":""));
  const selected = sources.get(active);
  $("title").textContent = selected?.name || (active==="hot"?"今日热点":"常看来源");
  $("edition").textContent = demo ? "公开演示 · "+new Date(feed.asOf*1000).toISOString().slice(0,10)+" 快照" : "自托管阅读台";
  const hot = active==="hot", now=feed.asOf*1000;
  $("status").textContent = selected ? selected.category+(selected.attempt?" · 最近尝试 "+stamp(selected.attempt*1000):"")+" · 最近成功 "+(selected.success?stamp(selected.success*1000):"暂无记录")+(selected.stale?" · "+(selected.error || "来源暂不可用")+"，保留上次快照":"") : hot ? "最近 24 小时发布的短讯，按发布时间倒序。" : "按发布时间排列，点击标题展开摘要。";
  const q=$("search").value.trim().toLowerCase();
  const items=feed.items.filter(i=>(!selected||i.source===active)&&(!hot||(Date.parse(i.published)<=now&&Date.parse(i.published)>=now-86400000))&&[i.title,i.summary].join(" ").toLowerCase().includes(q)).sort((a,b)=>(Date.parse(b.published)||0)-(Date.parse(a.published)||0));
  $("count").textContent=items.length+" 条";
  $("items").replaceChildren();
  for (const item of items) {
    const key=item.source+"/"+item.id, row=document.createElement("details"), head=document.createElement("summary");
    row.dataset.key=key;
    row.open=expanded.has(key);
    row.ontoggle=()=>{if(row.isConnected){if(row.open) expanded.add(key); else expanded.delete(key);}};
    head.append(el("span",sources.get(item.source)?.name+"  /  "+stamp(item.published),"meta"),el("strong",item.title));
    row.append(head,el("p",item.summary || "此来源仅提供标题。","summary"));
    if (/^https?:\/\//i.test(item.url)) {
      const a=el("a",demo?"浏览示例来源 ↗":"阅读原文 ↗");a.href=item.url;a.target="_blank";a.rel="noopener noreferrer";row.append(a);
    }
    $("items").append(row);
    if (focusKey===key) head.focus({preventScroll:true});
  }
  if (!items.length) $("items").append(el("p","没有符合条件的短讯。"));
}
async function load(manual=false) {
  $("refresh").disabled=true;
  try {
    if(manual&&!demo){const r=await fetch("./api/refresh",{method:"POST",headers:{"X-Orbit-Refresh":"1"}});if(!r.ok)throw Error();}
    const r=await fetch(demo?"./snapshot.json":"./api/feed",{cache:"no-store"});
    if(!r.ok)throw Error();
    const next=await r.json();
    const changed=!feed || JSON.stringify([feed.sources,feed.items])!==JSON.stringify([next.sources,next.items]);
    feed=next;
    if (manual||changed||active==="hot") render();
    if(manual)$("status").textContent=demo?"已重新载入演示快照。":"已请求刷新，各来源完成后自动显示。";
  }catch{$("status").textContent="读取失败，请重试。已有内容仍可阅读。";}
  finally{$("refresh").disabled=false;}
}
$("refresh").onclick=()=>load(true);$("search").oninput=render;window.onhashchange=render;
load();if(!demo)setInterval(()=>{if(!document.hidden&&!$("refresh").disabled)load();},30000);
