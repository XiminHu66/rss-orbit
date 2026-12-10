const $ = id => document.getElementById(id);
const demo = window.ORBIT_DEMO;
const compact = matchMedia("(max-width:900px)");
const keyOf = item => item.source + "/" + item.id;
const stamp = value => value ? new Date(value).toLocaleString("zh-CN", {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"}) : "日期未知";
const prefix = "rss-orbit.public.";
function stored(key, fallback) {
  try { return JSON.parse(localStorage.getItem(prefix + key)) ?? fallback; }
  catch { return fallback; }
}
function persist(key, value) {
  try { localStorage.setItem(prefix + key, JSON.stringify(value)); } catch {}
}
function node(tag, text, cls) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (cls) element.className = cls;
  return element;
}
const read = new Set(stored("read", []));
const saved = new Set(stored("saved", []));
let feed, selected = null, filter = "all", oldest = false, shown = [], sources = new Map();
let firstLoad = true, loading = false;
document.documentElement.dataset.theme = stored("theme","light");
function activeView() {
  try { return decodeURIComponent(location.hash.slice(1)) || "all"; } catch { return "all"; }
}
function inDay(item) {
  const time = Date.parse(item.published);
  const now = feed.asOf * 1000;
  return time <= now && time >= now - 86400000;
}
function today(item) {
  return item.published && new Date(item.published).toDateString() === new Date(feed.asOf*1000).toDateString();
}
function setMenu(open) {
  $("sidebar").classList.toggle("open",open);
  document.querySelector(".scrim").classList.toggle("show",open);
  document.querySelector(".mobile-menu").setAttribute("aria-expanded",String(open));
  document.body.classList.toggle("overlay",compact.matches && (open || $("panel").classList.contains("open")));
  if (open) document.querySelector(".mobile-close").focus();
}
function navigate(view) {
  setMenu(false);
  if (activeView() !== view) location.hash = encodeURIComponent(view);
}
function navButton(group, view, title, symbol, count, main=false) {
  const button = node("button","",main?"nav-item":"feed-item");
  button.classList.toggle("active",view===activeView());
  if (view===activeView()) button.setAttribute("aria-current","page");
  button.append(node(main?"span":"i",symbol),node(main?"b":"span",title),node("em",String(count)));
  button.onclick = () => navigate(view);
  $(group).append(button);
}
function preview(item, mark=true) {
  selected=item;
  if (mark) { read.add(keyOf(item));persist("read",[...read]); }
  render();
  if (compact.matches) $("close").focus();
}
function closePreview() {
  const key=selected && keyOf(selected);
  selected=null;
  render();
  const target=[...$("items").children].find(row=>row.dataset.key===key);
  (target || $("search")).focus({preventScroll:true});
}
function renderReader() {
  $("placeholder").hidden=!!selected;
  $("readerArticle").hidden=!selected;
  $("panel").classList.toggle("open",!!selected);
  document.body.classList.toggle("overlay",compact.matches && (!!selected || $("sidebar").classList.contains("open")));
  if (!selected) return;
  const src=sources.get(selected.source), key=keyOf(selected);
  $("initial").textContent=src.name.slice(0,1);
  $("source").textContent=src.name;
  $("date").textContent=stamp(selected.published);
  $("category").textContent=src.category;
  $("headline").textContent=selected.title;
  $("summary").textContent=selected.summary || "此来源仅提供标题。";
  $("save").textContent=saved.has(key)?"★ 已收藏":"☆ 收藏";
  $("save").setAttribute("aria-pressed",String(saved.has(key)));
  $("read").textContent=read.has(key)?"标为未读":"标为已读";
  const link=$("original");
  link.hidden=!/^https?:\/\//i.test(selected.url);
  link.href=link.hidden?"":selected.url;
  link.textContent=demo?"查看示例来源 ↗":"阅读原文 ↗";
}
function render() {
  if (!feed) return;
  const view=activeView(), query=$("search").value.trim().toLowerCase();
  const focused=document.activeElement?.dataset.key;
  const items=feed.items.filter(i=>sources.has(i.source));
  const views=[
    ["all","全部文章","⌂",items],["today","今日更新","◷",items.filter(today)],
    ["unread","未读","●",items.filter(i=>!read.has(keyOf(i)))],["hot","今日热点","◉",items.filter(inDay)]
  ];
  const categoryMap=new Map();
  for (const src of sources.values()) {
    if (!categoryMap.has(src.category)) categoryMap.set(src.category,[]);
    categoryMap.get(src.category).push(src.id);
  }
  for (const id of ["views","categories","sources","filters","items"]) $(id).replaceChildren();
  for (const [id,title,icon,group] of views) navButton("views",id,title,icon,group.length,true);
  for (const [name,ids] of categoryMap) navButton("categories","category/"+name,name,"",items.filter(i=>ids.includes(i.source)).length);
  for (const src of sources.values()) navButton("sources",src.id,src.name+(src.stale?" · 暂不可用":""),"",items.filter(i=>i.source===src.id).length);
  $("sourceCount").textContent=sources.size;
  const category=view.startsWith("category/")?view.slice(9):null;
  const src=sources.get(view), main=views.find(v=>v[0]===view);
  $("title").textContent=main?.[1] || src?.name || category || "全部文章";
  $("edition").textContent=demo?"演示快照 · "+new Date(feed.asOf*1000).toISOString().slice(0,10):"自托管 · "+sources.size+" 个来源";
  $("status").textContent=view==="hot"?"最近 24 小时发布":src?.stale?"来源暂不可用 · 保留上次快照":src?.success?"最近成功 "+stamp(src.success*1000):"";
  for (const [id,name] of [["all","全部"],["unread","仅未读"],["saved","已收藏"]]) {
    const btn=node("button",name,"filter-pill");
    btn.setAttribute("aria-pressed",String(filter===id));
    btn.onclick=()=>{filter=id;selected=null;render();$("filters").querySelector('[aria-pressed=true]').focus();};
    $("filters").append(btn);
  }
  const group=main?.[3] || (src?items.filter(i=>i.source===src.id):category?items.filter(i=>sources.get(i.source).category===category):items);
  shown=group.filter(i=>(filter!=="unread"||!read.has(keyOf(i))) && (filter!=="saved"||saved.has(keyOf(i))) &&
    [i.title,i.summary,sources.get(i.source).name].join(" ").toLowerCase().includes(query));
  shown.sort((a,b)=>{
    if(!a.published || !b.published) return Number(!a.published)-Number(!b.published);
    return (oldest?1:-1)*(Date.parse(a.published)-Date.parse(b.published));
  });
  if (firstLoad && !compact.matches) selected=shown[0] || null;
  firstLoad=false;
  $("count").textContent=shown.length;
  $("empty").hidden=shown.length>0;
  $("sort").textContent=oldest?"最早优先 ↑":"最新优先 ↓";
  for (const item of shown) {
    const key=keyOf(item), row=node("button","","article-card no-image");
    row.dataset.key=key;
    row.classList.toggle("selected",!!selected && keyOf(selected)===key);
    row.classList.toggle("read",read.has(key));
    const body=node("span","","article-main"), meta=node("span","","article-meta");
    meta.append(node("i","","source-dot"),node("b",sources.get(item.source).name),node("time",stamp(item.published)));
    if(saved.has(key)) meta.append(node("span","★ 已收藏"));
    body.append(meta,node("strong",item.title,"headline"),node("span",item.summary,"snippet"));
    row.append(node("span","","unread-dot"),body);
    row.onclick=()=>preview(item);
    $("items").append(row);
    if (focused===key) row.focus({preventScroll:true});
  }
  renderReader();
}
async function load(manual=false) {
  if (loading) return;
  loading=true;$("refresh").disabled=true;
  try {
    if(manual&&!demo) {
      const result=await fetch("./api/refresh",{method:"POST",headers:{"X-Orbit-Refresh":"1"}});
      if(!result.ok)throw Error();
    }
    const result=await fetch(demo?"./snapshot.json":"./api/feed",{cache:"no-store"});
    if(!result.ok)throw Error();
    feed=await result.json();sources=new Map(feed.sources.map(s=>[s.id,s]));
    if(selected) selected=feed.items.find(i=>keyOf(i)===keyOf(selected)) || null;
    render();
    if(manual) $("status").textContent=demo?"已重新载入演示快照":"已请求刷新";
  } catch { $("status").textContent="读取失败，请重试。"; }
  finally {loading=false;$("refresh").disabled=false;}
}
$("close").onclick=closePreview;
$("save").onclick=()=>{
  const key=keyOf(selected);if(saved.has(key))saved.delete(key);else saved.add(key);
  persist("saved",[...saved]);render();
};
$("read").onclick=()=>{
  const key=keyOf(selected);if(read.has(key))read.delete(key);else read.add(key);
  persist("read",[...read]);render();
};
$("theme").onclick=()=>{
  const theme=document.documentElement.dataset.theme==="dark"?"light":"dark";
  document.documentElement.dataset.theme=theme;persist("theme",theme);
};
$("sort").onclick=()=>{oldest=!oldest;render();};
$("search").oninput=()=>{selected=null;render();};
$("refresh").onclick=()=>load(true);
document.querySelector(".mobile-menu").onclick=()=>setMenu(true);
for (const cls of [".scrim",".mobile-close"]) document.querySelector(cls).onclick=()=>{
  setMenu(false);document.querySelector(".mobile-menu").focus();
};
window.onhashchange=()=>{filter="all";selected=null;render();document.querySelector(".workspace").scrollTop=0;window.scrollTo(0,0);};
compact.onchange=()=>{selected=null;setMenu(false);render();};
document.addEventListener("keydown",e=>{
  if(e.key==="Escape") {
    if($("sidebar").classList.contains("open")) document.querySelector(".mobile-close").click();
    else if(selected)closePreview();
    else $("search").blur();
    return;
  }
  if(e.ctrlKey||e.metaKey||e.altKey||e.target.matches("input,textarea"))return;
  if(e.key==="/"){e.preventDefault();$("search").focus();}
  if(["j","k"].includes(e.key)&&shown.length){
    const idx=selected?shown.findIndex(i=>keyOf(i)===keyOf(selected)):-1;
    preview(shown[Math.max(0,Math.min(shown.length-1,idx+(e.key==="j"?1:-1)))]);
  }
  if(e.key==="s"&&selected)$("save").click();
});
load();
if(!demo)setInterval(()=>{if(!document.hidden)load();},30000);
