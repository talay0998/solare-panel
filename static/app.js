const ICONS={"home": "<path d=\"M3 10.5 12 3l9 7.5\"/><path d=\"M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5\"/>", "user": "<circle cx=\"9\" cy=\"8\" r=\"3.5\"/><path d=\"M2.5 20v-1.5A5.5 5.5 0 0 1 8 13h2a5.5 5.5 0 0 1 5.5 5.5V20\"/><path d=\"M17 5.5a3 3 0 0 1 0 5.5M18 13.5a4.5 4.5 0 0 1 3.5 4.4V20\"/>", "users": "<circle cx=\"9\" cy=\"8.5\" r=\"3.2\"/><path d=\"M3 20a6 6 0 0 1 12 0\"/><path d=\"M16 5.7a3 3 0 0 1 0 5.6M17.5 14.4A5.6 5.6 0 0 1 21 19.7\"/>", "grid": "<rect x=\"3\" y=\"3\" width=\"7.5\" height=\"7.5\" rx=\"1.6\"/><rect x=\"13.5\" y=\"3\" width=\"7.5\" height=\"7.5\" rx=\"1.6\"/><rect x=\"3\" y=\"13.5\" width=\"7.5\" height=\"7.5\" rx=\"1.6\"/><rect x=\"13.5\" y=\"13.5\" width=\"7.5\" height=\"7.5\" rx=\"1.6\"/>", "cursor": "<path d=\"M5 3l14 7.5-6.3 1.7L9.5 19z\"/><path d=\"m12.7 12.2 6 6\"/>", "zap": "<path d=\"M13 2 4 13.5h7L11 22l9-11.5h-7z\"/>", "shield": "<path d=\"M12 2.5 20 6v6c0 5-3.4 8.3-8 9.5-4.6-1.2-8-4.5-8-9.5V6z\"/><path d=\"m9 12 2 2 4-4\"/>", "table": "<rect x=\"3\" y=\"4\" width=\"18\" height=\"16\" rx=\"2\"/><path d=\"M3 9.5h18M3 15h18M9 4v16\"/>", "search": "<circle cx=\"10.5\" cy=\"10.5\" r=\"6.5\"/><path d=\"m15.5 15.5 5 5\"/>", "sun": "<circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4\"/>", "moon": "<path d=\"M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z\"/>", "menu": "<path d=\"M4 7h16M4 12h16M4 17h16\"/>", "server": "<rect x=\"3\" y=\"4\" width=\"18\" height=\"6\" rx=\"1\"/><rect x=\"3\" y=\"14\" width=\"18\" height=\"6\" rx=\"1\"/><path d=\"M7 7h.01M7 17h.01\"/>", "arrow": "<path d=\"M4 12h15M13 6l6 6-6 6\"/>", "copy": "<rect x=\"8\" y=\"8\" width=\"12\" height=\"12\" rx=\"2\"/><path d=\"M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2\"/>", "check": "<path d=\"m4 12.5 5 5L20 6.5\"/>", "x": "<path d=\"M6 6l12 12M18 6 6 18\"/>", "plus": "<path d=\"M12 5v14M5 12h14\"/>", "minus": "<path d=\"M5 12h14\"/>", "edit": "<path d=\"M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17z\"/><path d=\"M13.5 6.5l3 3\"/>", "trash": "<path d=\"M4 7h16M9 7V5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5v2M6.5 7l1 13h9l1-13\"/><path d=\"M10 11.5v5M14 11.5v5\"/>", "dots": "<circle cx=\"5\" cy=\"12\" r=\"1.4\"/><circle cx=\"12\" cy=\"12\" r=\"1.4\"/><circle cx=\"19\" cy=\"12\" r=\"1.4\"/>", "play": "<path d=\"M7 4.5v15l13-7.5z\"/>", "refresh": "<path d=\"M20 11a8 8 0 1 0-1.6 5.6\"/><path d=\"M20 4v7h-7\"/>", "alert": "<path d=\"M10.3 3.8 2.4 17.5a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.8a2 2 0 0 0-3.4 0z\"/><path d=\"M12 9v5M12 17.5h.01\"/>", "info": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 11v5M12 7.5h.01\"/>", "settings": "<circle cx=\"12\" cy=\"12\" r=\"3\"/><path d=\"M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1-2 2-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21h-2.8v-.1a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1-2-2 .1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3v-2.8h.1a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1 2-2 .1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3h2.8v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1 2 2-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21v2.8h-.1a1.6 1.6 0 0 0-1.5 1z\"/>", "boxes": "<path d=\"m12 2 9 5v10l-9 5-9-5V7z\"/><path d=\"m3 7 9 5 9-5M12 12v10\"/>", "terminal": "<rect x=\"2.5\" y=\"4\" width=\"19\" height=\"16\" rx=\"2\"/><path d=\"m6.5 9 3 3-3 3M12.5 15h5\"/>", "clock": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3.5 2\"/>", "palette": "<path d=\"M12 21a9 9 0 1 1 9-9c0 2.5-1.7 4-4 4h-2a2.5 2.5 0 0 0-1.8 4.2c.5.6.3 1.8-1.2 1.8z\"/><circle cx=\"7.5\" cy=\"11\" r=\".8\"/><circle cx=\"10.5\" cy=\"7\" r=\".8\"/><circle cx=\"15\" cy=\"7.5\" r=\".8\"/>", "arrow-up": "<path d=\"M12 19V5M6 11l6-6 6 6\"/>", "arrow-dn": "<path d=\"M12 5v14M6 13l6 6 6-6\"/>", "filter": "<path d=\"M4 5h16l-6.5 7.5V19l-3 2v-8.5z\"/>", "eye": "<path d=\"M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z\"/><circle cx=\"12\" cy=\"12\" r=\"3\"/>", "logout": "<path d=\"M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4\"/><path d=\"M15 8l4 4-4 4M9 12h10\"/>", "mail": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\"/><path d=\"m3.5 7 8.5 6 8.5-6\"/>", "drive": "<rect x=\"3\" y=\"6\" width=\"18\" height=\"12\" rx=\"2\"/><circle cx=\"16.5\" cy=\"12\" r=\"1\"/><path d=\"M6 12h6\"/>", "activity": "<path d=\"M2 12h4l3-7 5 14 3-7h5\"/>", "folder": "<path d=\"M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2.5h8.5A1.5 1.5 0 0 1 21 9v9.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z\"/>", "journal": "<path d=\"M5 3.5h12a2 2 0 0 1 2 2v15H7a2 2 0 0 1-2-2z\"/><path d=\"M5 18.5h14M9 8h6M9 12h6\"/>", "cpu": "<rect x=\"6\" y=\"6\" width=\"12\" height=\"12\" rx=\"2\"/><path d=\"M9 1.5V6M15 1.5V6M9 18v4.5M15 18v4.5M1.5 9H6M1.5 15H6M18 9h4.5M18 15h4.5\"/>", "box": "<path d=\"m12 3 8 4.5v9L12 21l-8-4.5v-9z\"/><path d=\"m4 7.5 8 4.5 8-4.5\"/>", "cloud": "<path d=\"M7 18.5h10.5a4 4 0 0 0 .5-7.96A6.5 6.5 0 0 0 5.3 11 3.8 3.8 0 0 0 7 18.5z\"/>", "tools": "<path d=\"M14.5 6.5a4.5 4.5 0 0 0-5.6 5.6L3.7 17.3a2 2 0 1 0 2.8 2.8l5.2-5.2a4.5 4.5 0 0 0 5.6-5.6l-2.7 2.7-2.8-.7-.7-2.8z\"/>", "archive": "<rect x=\"3\" y=\"3.5\" width=\"18\" height=\"4\" rx=\"1\"/><path d=\"M5 7.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19V7.5M10 12h4\"/>", "bell": "<path d=\"M18 9a6 6 0 1 0-12 0c0 5-2 6.5-2 6.5h16S18 14 18 9z\"/><path d=\"M10 19a2 2 0 0 0 4 0\"/>", "chev-l": "<path d=\"m14 6-6 6 6 6\"/>", "chev-r": "<path d=\"m10 6 6 6-6 6\"/>", "memory": "<rect x=\"5\" y=\"5\" width=\"14\" height=\"14\" rx=\"2\"/><path d=\"M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3\"/>", "swap": "<path d=\"M4 8h15m-4-4 4 4-4 4M20 16H5m4-4-4 4 4 4\"/>", "shield-check": "<path d=\"M12 2.5 20 6v6c0 5-3.4 8.3-8 9.5-4.6-1.2-8-4.5-8-9.5V6z\"/><path d=\"m9 12 2 2 4-4\"/>", "download": "<path d=\"M12 3v12M6.5 10.5 12 16l5.5-5.5M4 20h16\"/>", "upload": "<path d=\"M12 15V3M6.5 8.5 12 3l5.5 5.5M4 20h16\"/>", "file": "<path d=\"M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z\"/><path d=\"M14 3v5h5\"/>", "lock": "<rect x=\"5\" y=\"11\" width=\"14\" height=\"9\" rx=\"2\"/><path d=\"M8 11V8a4 4 0 0 1 8 0v3\"/>", "bot": "<rect x=\"4\" y=\"8\" width=\"16\" height=\"12\" rx=\"3\"/><path d=\"M12 8V4M8 4h8\"/><circle cx=\"9\" cy=\"14\" r=\".8\"/><circle cx=\"15\" cy=\"14\" r=\".8\"/><path d=\"M9.5 17.5h5\"/>", "send": "<path d=\"M21 3 10 14M21 3l-7 18-4-7-7-4z\"/>", "link": "<path d=\"M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1.7 1.7\"/><path d=\"M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1.7-1.7\"/>", "external": "<path d=\"M14 4h6v6M20 4l-9 9\"/><path d=\"M19 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h6\"/>", "grid-view": "<rect x=\"3.5\" y=\"3.5\" width=\"7\" height=\"7\" rx=\"1.6\"/><rect x=\"13.5\" y=\"3.5\" width=\"7\" height=\"7\" rx=\"1.6\"/><rect x=\"3.5\" y=\"13.5\" width=\"7\" height=\"7\" rx=\"1.6\"/><rect x=\"13.5\" y=\"13.5\" width=\"7\" height=\"7\" rx=\"1.6\"/>", "list": "<path d=\"M8.5 6h12M8.5 12h12M8.5 18h12\"/><path d=\"M3.5 6h.01M3.5 12h.01M3.5 18h.01\"/>", "plug": "<path d=\"M9 2.5V8M15 2.5V8\"/><path d=\"M6 8h12v2.5a6 6 0 0 1-12 0z\"/><path d=\"M12 16.5V21.5\"/>", "stop": "<rect x=\"6\" y=\"6\" width=\"12\" height=\"12\" rx=\"2\"/>", "power": "<path d=\"M12 3v8\"/><path d=\"M6.3 6.5a8 8 0 1 0 11.4 0\"/>"};
/* Solare 面板 v4 前端：React 18 + htm 免构建 + v4 Design Token（深浅主题/卡片/状态环） */
const {useState, useEffect, useCallback, useRef} = React;
const html = htm.bind(React.createElement);
const Ic=({n,cls})=>html`<svg class=${'ic '+(cls||'')} viewBox="0 0 24 24"
  dangerouslySetInnerHTML=${{__html:ICONS[n]||ICONS.info}}></svg>`;

async function api(p){const r=await fetch(p);if(r.status===401){location.href='/login';throw 0;}return r.json();}
async function apiSend(p,method,body){const r=await fetch(p,{method,headers:{'Content-Type':'application/json'},
  body:body===undefined?undefined:JSON.stringify(body)});
  if(r.status===401){location.href='/login';throw 0;}return r.json();}
function useFetch(url){
  const [d,setD]=useState(null),[err,setErr]=useState('');
  const load=useCallback(()=>{setErr('');
    api(url).then(setD).catch(e=>{if(e!==0)setErr('加载失败，请刷新重试');});},[url]);
  useEffect(()=>{load();},[load]);
  return [d,err,load];
}
/* Toast */
let toastFn=null;
function toast(msg,kind){if(toastFn)toastFn(msg,kind||'ok');}
function ToastStack(){
  const [items,setItems]=useState([]);
  useEffect(()=>{toastFn=(msg,kind)=>{const id=Date.now()+Math.random();
    setItems(x=>[...x,{id,msg,kind}]);
    setTimeout(()=>setItems(x=>x.map(i=>i.id===id?{...i,out:true}:i)),2800);
    setTimeout(()=>setItems(x=>x.filter(i=>i.id!==id)),3050);};
    return ()=>{toastFn=null;};},[]);
  return html`<div class="toast-stack">${items.map(i=>html`
    <div key=${i.id} class=${'toast '+(i.kind==='ok'?'':i.kind)+(i.out?' out':'')}>
      <${Ic} n=${i.kind==='danger'?'alert':i.kind==='warn'?'alert':'check'}/><span>${i.msg}</span>
    </div>`)}</div>`;
}
/* 确认弹窗 */
function Confirm({title,desc,confirmText,danger,onOk,onCancel}){
  return html`<div class="modal-overlay" onClick=${onCancel}>
    <div class="modal" style=${{maxWidth:'420px'}} onClick=${e=>e.stopPropagation()}>
      <div class="modal-head"><div><h3>${title}</h3>${desc?html`<p>${desc}</p>`:null}</div>
        <button class="icon-x" onClick=${onCancel}><${Ic} n="x"/></button></div>
      <div class="modal-foot">
        <button class="btn" onClick=${onCancel}>取消</button>
        <button class=${'btn '+(danger?'btn-danger':'btn-primary')} onClick=${onOk}>${confirmText||'确定'}</button>
      </div></div></div>`;
}
const Loading=()=>html`<div class="skel-grid">${[1,2,3].map(i=>html`<div class="skel" key=${i}></div>`)}</div>`;
const ErrBox=({msg,retry})=>html`<div class="panel"><div class="panel-body">
  <div class="alert alert-danger" style=${{margin:0}}><${Ic} n="alert"/><span>${msg}</span></div>
  ${retry?html`<button class="btn btn-sm" style=${{marginTop:'12px'}} onClick=${retry}><${Ic} n="refresh"/>重试</button>`:null}
</div></div>`;
const Empty=({icon,title,sub})=>html`<div class="empty-state"><${Ic} n=${icon||'info'}/>
  <h4>${title}</h4>${sub?html`<p>${sub}</p>`:null}</div>`;
const Kv=({k,v})=>html`<div class="kv"><span class="k">${k}</span><span class="v">${v??'-'}</span></div>`;
const Tag=({kind,children})=>html`<span class=${'tag '+(kind||'')}>${children}</span>`;
function statusTag(st){st=String(st||'');
  if(!st)return null;
  if(/可用|正常|active|ok|运行/i.test(st))return html`<${Tag} kind="green">${st}<//>`;
  if(/受限|限|warn|未知/i.test(st))return html`<${Tag} kind="amber">${st}<//>`;
  if(/停用|禁用|失效|down|离线/i.test(st))return html`<${Tag} kind="red">${st}<//>`;
  return html`<${Tag} kind="blue">${st}<//>`;}
const pct=(u,t)=>t?Math.max(0,Math.min(100,Math.round(u/t*100))):0;
const fmtUp=s=>!s?'-':s>=86400?(s/86400).toFixed(1)+' 天':(s/3600).toFixed(1)+' 小时';
const fmtSize=n=>n==null?'—':n>1073741824?(n/1073741824).toFixed(2)+' GB':
  n>1048576?(n/1048576).toFixed(1)+' MB':n>1024?(n/1024).toFixed(1)+' KB':n+' B';
const copyText=async t=>{try{await navigator.clipboard.writeText(t);toast('已复制');}
  catch(e){toast('复制失败','warn');}};

const fmtUptime=v=>{if(v==null||v==='')return '-';
  if(typeof v==='number'||/^\d+(\.\d+)?$/.test(String(v))){const n=+v;
    if(n<60)return Math.round(n)+' 秒';
    if(n<3600)return Math.round(n/60)+' 分钟';
    if(n<86400)return (n/3600).toFixed(1)+' 小时';
    return (n/86400).toFixed(1)+' 天';}
  return String(v);};
/* 目标切换（终端 / 文件共用）：GET /api/targets，只有 local 默认可用 */
function useTargets(){
  const [targets,setTargets]=useState([{id:'local',label:'本机',kind:'local',enabled:true,note:'当前容器'}]);
  const [target,setTarget]=useState('local');
  const [tErr,setTErr]=useState('');
  useEffect(()=>{api('/api/targets').then(d=>{
      const list=(d&&d.targets)||[];
      if(list.length){setTargets(list);
        setTarget(cur=>{const c=list.find(t=>t.id===cur);
          if(c&&c.enabled)return cur;
          const first=list.find(t=>t.enabled);return first?first.id:'local';});}
      else setTErr('目标列表为空，先用本机');
    }).catch(e=>{if(e!==0)setTErr('目标列表加载失败，先用本机');});},[]);
  const cur=targets.find(t=>t.id===target)||targets[0]||{id:'local',label:'本机',enabled:true};
  return {targets,target,setTarget,cur,tErr};
}
function TargetBar({tg,onChange}){
  const {targets,target,cur,tErr}=tg;
  const off=targets.filter(t=>!t.enabled);
  return html`<div class="target-bar">
    <span class="target-label"><${Ic} n="server"/>目标</span>
    <select class="select target-select" aria-label="选择目标" value=${target}
      onChange=${e=>onChange(e.target.value)}>
      ${targets.map(t=>html`<option key=${t.id} value=${t.id} disabled=${!t.enabled}
        title=${t.enabled?(t.note||t.label):(t.reason||'暂不可用')}>
        ${t.label||t.id}${t.enabled?'':'（不可用）'}</option>`)}
    </select>
    ${cur.enabled?html`<span class="pill target-status"><span class="pill-dot"></span>可用</span>`
      :html`<${Tag} kind="amber">不可用<//>`}
    <div class="target-hint">当前目标 <b>${cur.label||cur.id}</b>${cur.note?' · '+cur.note:''}
      ${cur.enabled?'':(' · '+(cur.reason||'暂不可用'))}
      ${tErr?' · '+tErr:''}
      ${off.length?html`<br/><span class="t-off">未启用：${off.map(t=>
        (t.label||t.id)+'（'+(t.reason||'暂不可用')+'）').join('；')}</span>`:null}
    </div>
  </div>`;
}
/* 状态环 SVG 仪表盘（v4：r=30 周长 188.5） */
const Ring=({p,label,sub})=>{
  const c=p>=90?'var(--danger)':p>=75?'var(--warn)':'var(--brand)';
  const off=(188.5*(1-p/100)).toFixed(1);
  return html`<div class="gauge">
    <div class="ring-wrap" style=${{'--c':c,'--off':off}}>
      <svg viewBox="0 0 78 78"><circle class="ring-bg" cx="39" cy="39" r="30"/>
      <circle class="ring-fg" cx="39" cy="39" r="30"/></svg>
      <span class="ring-val">${p}%</span></div>
    <div class="gauge-label">${label}</div><div class="gauge-sub">${sub}</div></div>`;};
const Panel=({icon,iconKind,title,extra,children,foot})=>html`<div class="panel">
  <div class="panel-head"><div class="panel-title">
    <span class=${'title-ico '+(iconKind||'')}><${Ic} n=${icon}/></span>${title}</div>${extra||null}</div>
  <div class="panel-body">${children}</div>
  ${foot?html`<div class="panel-foot">${foot}</div>`:null}</div>`;
const PageHead=({title,sub,actions})=>html`<div class="page-head">
  <div><h2 class="page-title">${title}</h2>${sub?html`<div class="page-sub">${sub}</div>`:null}</div>
  ${actions?html`<div class="page-actions">${actions}</div>`:null}</div>`;
/* 平台 logo：本地 Simple Icons，找不到用首字母渐变卡 */
const LOGO_MAP=[
 [/cloudflare/i,'cloudflare'],[/tailscale/i,'tailscale'],[/github/i,'github'],[/gitee/i,'gitee'],
 [/hugging\s*face|huggingface/i,'huggingface'],[/n8n/i,'n8n'],[/vercel/i,'vercel'],[/netlify/i,'netlify'],
 [/render/i,'render'],[/railway/i,'railway'],[/supabase/i,'supabase'],[/firebase/i,'firebase'],
 [/docker/i,'docker'],[/kubernetes|k8s/i,'kubernetes'],[/nginx/i,'nginx'],[/redis/i,'redis'],
 [/postgres/i,'postgresql'],[/mysql/i,'mysql'],[/mongo/i,'mongodb'],[/oracle/i,'oracle'],
 [/aws|amazon/i,'amazonwebservices'],[/azure/i,'microsoftazure'],[/digitalocean/i,'digitalocean'],
 [/linode|akamai/i,'akamai'],[/vultr/i,'vultr'],[/hetzner/i,'hetzner'],[/telegram/i,'telegram'],
 [/discord/i,'discord'],[/\bqq\b/i,'qq'],[/wechat|微信/i,'wechat'],[/alibaba|阿里/i,'alibabacloud'],
 [/tencent|腾讯/i,'tencentqq'],[/baidu|百度/i,'baidu'],[/openai/i,'openai'],[/anthropic|claude/i,'anthropic'],
 [/deepseek/i,'deepseek'],[/kimi|moonshot/i,'moonshotai'],[/groq/i,'groq'],[/ollama/i,'ollama'],
 [/kaggle/i,'kaggle'],[/colab/i,'googlecolab'],[/replit/i,'replit'],[/codesandbox/i,'codesandbox'],
 [/stackblitz/i,'stackblitz'],[/gitlab/i,'gitlab'],[/bitbucket/i,'bitbucket'],[/notion/i,'notion'],
 [/google/i,'google'],[/gemini/i,'googlegemini'],[/nvidia/i,'nvidia'],[/cloudinary/i,'cloudinary'],
 [/turso/i,'turso'],[/backblaze|b2/i,'backblaze'],[/upstash/i,'upstash'],[/deno/i,'deno'],
 [/fly\.io/i,'flydotio'],[/heroku/i,'heroku'],[/wasmer/i,'wasmer'],[/zeabur/i,'zeabur'],
 [/wasmer/i,'wasmer'],[/upstash/i,'upstash'],[/turso/i,'turso'],[/cockroach/i,'cockroachlabs'],
 [/borg/i,'borgbackup'],[/novu/i,'novu'],[/modal/i,'modal'],[/lightning/i,'lightning'],
 [/colab/i,'googlecolab'],[/kaggle/i,'kaggle'],[/edgessh|lxi|altare|f4h4g/i,'linux'],
 [/bytedance|字节/i,'bytedance'],[/kimi/i,'kimi'],
 [/serv00/i,''],[/daytona/i,''],[/lightning/i,'lightning'],[/modal/i,'modal'],[/e2b/i,''],
 [/novu/i,''],[/solare/i,''],[/gotify/i,''],[/edgeone|edge one/i,''],[/clixad/i,''],[/dsh|harness/i,''],
];
const LETTER_GRADS=['linear-gradient(135deg,#25b858,#158b3b)','linear-gradient(135deg,#2f7ef6,#1c5fd0)',
 'linear-gradient(135deg,#e69500,#c77400)','linear-gradient(135deg,#8b5cf6,#6d28d9)',
 'linear-gradient(135deg,#ec4899,#be185d)','linear-gradient(135deg,#14b8a6,#0f766e)',
 'linear-gradient(135deg,#f97316,#c2410c)','linear-gradient(135deg,#3d4f68,#27364a)'];
function PlatLogo({name,size}){
  const [bad,setBad]=useState(false);
  const hit=LOGO_MAP.find(([re])=>re.test(String(name||'')));
  const slug=hit?hit[1]:'';
  const letter=String(name||'?').trim().charAt(0).toUpperCase()||'?';
  const grad=LETTER_GRADS[[...String(name||'')].reduce((a,c)=>a+c.charCodeAt(0),0)%LETTER_GRADS.length];
  if(slug&&!bad)return html`<span class=${'plat-logo '+(size||'')}>
    <img src=${'/static/icons/'+slug+'.svg'} alt=${name} loading="lazy" onError=${()=>setBad(true)}/></span>`;
  return html`<span class=${'plat-logo '+(size||'')}><span class="letter" style=${{background:grad}}>${letter}</span></span>`;
}
/* ---------------- 总览 ---------------- */
function Overview({go,setWho}){
  const [d,err,load]=useFetch('/api/overview');
  useEffect(()=>{if(d&&d.user)setWho(d.user);},[d]);
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  const s=d.system||{},pl=d.platforms||{},svcs=d.services||[];
  const svcOk=svcs.filter(x=>x.running).length;
  const memP=s.c_mem_max_mb?pct(s.c_mem_cur_mb,s.c_mem_max_mb)
    :pct((s.mem_total_mb||0)-(s.mem_avail_mb||0),s.mem_total_mb);
  const diskUsed=Math.max(0,(s.disk_total_gb||0)-(s.disk_free_gb||0));
  const diskP=pct(diskUsed,s.disk_total_gb);
  const load1=(s.load||[])[0]||0;
  const loadP=Math.min(100,Math.round(load1/Math.max(1,s.c_cpu_cores||1)*100));
  const src={manual:['green','密码已保存'],legacy:['blue','沿用旧配置'],none:['amber','还没填密码']};
  const quick=[['terminal','terminal','终端'],['files','folder','文件'],['logs','journal','日志'],
    ['agent','bot','AI Agent'],['tailscale','link','Tailscale'],['gpu','cpu','GPU'],
    ['cloudflare','cloud','Cloudflare'],['security','shield','安全'],['ops','tools','运维']];
  const alerts=[];
  if(svcOk<svcs.length)alerts.push(svcs.length-svcOk+' 个服务未运行');
  if((d.accounts||[]).some(a=>a.password_source==='none'))alerts.push('有账号还没填密码');
  return html`<div>
  <${PageHead} title="总览" sub=${'容器状态 · 平台资源 · 服务 · 账号 · '+ (s.time||'')}
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>
      <button class="btn btn-primary" onClick=${()=>go('ops')}><${Ic} n="activity"/>一键巡检</button>`}/>
  ${alerts.length?html`<div class="alert-bar"><${Ic} n="alert"/>
    <strong>${alerts.length} 项需要关注</strong><span>${alerts.join('；')}</span>
    <span class="spacer"></span>
    <button class="link-btn" onClick=${()=>go('accounts')}>查看<${Ic} n="arrow"/></button></div>`:null}
  <div class="grid grid-top">
    <${Panel} icon="server" title="本机状态"
      extra=${html`<span class="pill"><span class="pill-dot"></span>在线</span>`}>
      <div class="id-box"><code>${s.hostname||'-'}</code>
        <button class="copy-btn" title="复制主机名" onClick=${()=>copyText(s.hostname||'')}><${Ic} n="copy"/></button></div>
      <${Kv} k="负载" v=${(s.load||[]).join(' / ')||'-'}/>
      <${Kv} k="运行时间" v=${fmtUp(s.uptime_s)}/>
      <${Kv} k="容器内存" v=${s.c_mem_max_mb?((s.c_mem_cur_mb||0)+' / '+s.c_mem_max_mb+' MB'):'-'}/>
      <div class="gauges">
        <${Ring} p=${memP} label="内存" sub=${s.c_mem_max_mb?'容器配额':'宿主机'}/>
        <${Ring} p=${diskP} label="磁盘" sub=${diskUsed.toFixed(0)+' / '+(s.disk_total_gb||'-')+' GB'}/>
        <${Ring} p=${loadP} label="负载" sub=${load1+' / '+(s.c_cpu_cores||1)+' 核'}/>
      </div>
    <//>
    <${Panel} icon="boxes" iconKind="info" title="平台资源库"
      extra=${html`<button class="link-btn" onClick=${()=>go('platforms')}>全部卡片<${Ic} n="arrow"/></button>`}
      foot=${html`<span>更新 ${pl.updated||'-'}</span><span>${pl.available??0}/${pl.total??0} 可用</span>`}>
      <div class="big-stat"><b>${pl.available??0}</b><small>/ ${pl.total??0} 可用</small>
        <span class="ratio">${pct(pl.available,pl.total)}%</span></div>
      <div class="res-list">${(pl.categories||[]).slice(0,6).map(c=>html`
        <div class="res-row" key=${c.name}><span class="res-name">${c.name}</span>
          <span class="res-track"><span class=${'res-fill'+(c.available===c.total?' full':'')}
            style=${{'--w':pct(c.available,c.total)+'%'}}></span></span>
          <span class="res-val">${c.available}/${c.total}</span></div>`)}</div>
    <//>
    <${Panel} icon="activity" title="服务状态"
      extra=${html`<${Tag} kind=${svcOk===svcs.length?'green':'amber'}>${svcOk} / ${svcs.length} 运行<//>`}
      foot=${html`<span>只读展示，启停走各自入口</span>
        <button class="link-btn" onClick=${()=>go('ops')}>运维<${Ic} n="arrow"/></button>`}>
      <div class="svc-list">${svcs.map(x=>html`
        <div class="svc-row" key=${x.name} onClick=${()=>go('ops')}>
          <span class=${'svc-dot'+(x.running?'':' off')}></span>
          <span class="svc-name">${x.name}</span>
          <span class="svc-state" style=${x.running?{}:{color:'var(--danger)'}}>${x.running?'运行中':'未运行'}</span>
        </div>`)}</div>
    <//>
  </div>
  <div class="grid grid-mid">
    <${Panel} icon="zap" title="快捷操作">
      <div class="quick-grid">${quick.map(([k,i,n])=>html`
        <button class="quick" key=${k} onClick=${()=>go(k)}><${Ic} n=${i}/>${n}</button>`)}</div>
    <//>
    <${Panel} icon="clock" iconKind="neutral" title="状态摘要">
      <${Kv} k="平台可用率" v=${pct(pl.available,pl.total)+'%'}/>
      <${Kv} k="服务可用" v=${svcOk+' / '+svcs.length}/>
      <${Kv} k="Solare 账号" v=${(d.accounts||[]).length+' 个'}/>
      <${Kv} k="服务器" v=${Object.keys(d.servers||{}).length+' 台'}/>
      <${Kv} k="本地时间" v=${s.time||'-'}/>
    <//>
  </div>
  <div class="section-head"><h2><${Ic} n="users"/>Solare 账号
    <span class="sub">${(d.accounts||[]).length} 个账号，链式切换</span></h2>
    <button class="btn btn-sm" onClick=${()=>go('accounts')}><${Ic} n="settings"/>管理账号</button></div>
  <div class="grid grid-acc">${(d.accounts||[]).map((a,i)=>html`
    <div class=${'acc-card'+(i===0?' active':'')} key=${a.id||a.username} onClick=${()=>go('accounts')}
      style=${{cursor:'pointer'}}>
      <div class="acc-top"><span class="acc-av">${String(a.label||a.username||'?').charAt(0).toUpperCase()}</span>
        <div class="acc-ident"><div class="acc-name">${a.label||a.id||a.username}
          ${src[a.password_source]?html`<${Tag} kind=${src[a.password_source][0]}>${src[a.password_source][1]}<//>`:null}</div>
          <div class="acc-mail">${a.email||a.username||''}</div></div></div>
      <div class="acc-rows">
        <div class="acc-row"><span class="k">用户名</span><span class="v">${a.username||a.id}</span></div>
        ${a.plan?html`<div class="acc-row"><span class="k">套餐</span><span class="v">${a.plan}</span></div>`:null}
        ${a.quota&&a.quota.slots!==undefined?html`<div class="acc-row"><span class="k">槽位 / CPU</span>
          <span class="v">${a.quota.slots} · ${a.quota.cpu??'-'}%</span></div>
          <div class="acc-row"><span class="k">内存 / 磁盘</span>
          <span class="v">${a.quota.ram??'-'} MB · ${a.quota.disk??'-'} MB</span></div>`:null}
      </div>
      ${a.password_source==='none'?html`<div class="acc-pending"><b>还没填密码</b>，到账号页点「编辑」填写后可测试连接。</div>`:null}
    </div>`)}</div>
  <div class="foot"><span>Solare Panel v4 · 私有控制台</span><span>${s.hostname||''}</span></div>
  </div>`;
}

/* ---------------- 平台资源库 ---------------- */
function Platforms(){
  const [d,err,load]=useFetch('/api/platforms');
  const [q,setQ]=useState('');const [cat,setCat]=useState('');const [st,setSt]=useState('');
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  const all=d.platforms||d.items||[];
  const cats=[...new Set(all.map(p=>p.category||'其他'))];
  let list=all.filter(p=>(!cat||(p.category||'其他')===cat)
    &&(!st||String(p.status||'').includes(st))
    &&(!q.trim()||JSON.stringify(p).toLowerCase().includes(q.trim().toLowerCase())));
  const avail=all.filter(p=>/可用|正常|active|ok/i.test(String(p.status||''))).length;
  const grouped={};list.forEach(p=>{(grouped[p.category||'其他']??=[]).push(p);});
  return html`<div>
  <${PageHead} title="平台资源库" sub=${'共 '+all.length+' 个平台 · 可用 '+avail+' · 更新 '+(d.updated||'-')}
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  <div class="toolbar">
    <div class="search-wrap"><${Ic} n="search"/>
      <input class="input" placeholder="搜索平台 / 账号 / 备注" value=${q} onInput=${e=>setQ(e.target.value)}/></div>
    <select class="select" value=${cat} onChange=${e=>setCat(e.target.value)}>
      <option value="">全部分类</option>${cats.map(c=>html`<option key=${c} value=${c}>${c}</option>`)}</select>
    <div class="seg">${[['','全部'],['可用','可用'],['受限','受限'],['停用','停用'],['未知','未知']].map(([v,n])=>html`
      <button key=${v} class=${st===v?'on':''} onClick=${()=>setSt(v)}>${n}</button>`)}</div>
    <span class="spacer"></span><span class="muted">显示 ${list.length} 个</span>
  </div>
  ${list.length===0?html`<div class="panel"><${Empty} icon="boxes" title="没有匹配的平台" sub="换个关键词或清除筛选试试"/></div>`:null}
  ${Object.entries(grouped).map(([c,ps])=>html`<div key=${c}>
    <div class="section-head"><h2>${c}<span class="sub">${ps.length} 个</span></h2></div>
    <div class="grid grid-cards">${ps.map((p,i)=>html`
      <div class="panel" key=${i}><div class="panel-body">
        <div style=${{display:'flex',gap:'12px',alignItems:'flex-start',marginBottom:'12px'}}>
          <${PlatLogo} name=${p.name||p.title}/>
          <div style=${{flex:1,minWidth:0}}>
            <div style=${{fontWeight:700,fontSize:'13.5px',display:'flex',gap:'7px',alignItems:'center',flexWrap:'wrap'}}>
              ${p.name||p.title||'-'}${statusTag(p.status)}</div>
            <div class="small">${c}${p.plan?' · '+p.plan:''}</div>
          </div>
          ${p.url?html`<a class="icon-btn" title="打开平台" target="_blank" rel="noopener" href=${p.url}><${Ic} n="external"/></a>`:null}
        </div>
        ${p.account?html`<${Kv} k="账号" v=${p.account}/>`:null}
        ${p.quota?html`<${Kv} k="额度" v=${p.quota}/>`:null}
        ${p.host?html`<${Kv} k="接口主机" v=${p.host}/>`:null}
        ${p.env?html`<${Kv} k="环境" v=${p.env}/>`:null}
        ${(p.note||p.remark)?html`<div class="muted" style=${{marginTop:'9px',lineHeight:1.6}}>${p.note||p.remark}</div>`:null}
        ${p.url?html`<div style=${{marginTop:'13px'}}>
          <a class="btn btn-sm" target="_blank" rel="noopener" href=${p.url}><${Ic} n="external"/>打开平台</a></div>`:null}
      </div></div>`)}</div></div>`)}
  </div>`;
}

/* ---------------- Solare 账号 ---------------- */
function Accounts(){
  const [d,err,load]=useFetch('/api/solare-accounts');
  const [form,setForm]=useState(null);const [msg,setMsg]=useState('');const [tests,setTests]=useState({});
  const [delId,setDelId]=useState(null);const [saving,setSaving]=useState(false);
  const [srvReload,setSrvReload]=useState(0);
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  const src={manual:['green','密码已保存'],legacy:['blue','密码沿用旧配置'],none:['amber','还没填密码']};
  const blank={label:'',username:'',password:'',panel_url:'https://we.solare.cc',console_url:'https://me.solare.cc',note:''};
  const save=async()=>{if(!form.username.trim()){setMsg('面板用户名不能为空');return;}
    setSaving(true);
    const body={...form};delete body.id;delete body.password_set;delete body.password_source;
    const r=form.id?await apiSend('/api/solare-accounts/'+form.id,'PUT',body)
                   :await apiSend('/api/solare-accounts','POST',body);
    setSaving(false);
    if(r.ok){setForm(null);load();setSrvReload(x=>x+1);toast('账号已保存');}else setMsg(r.error||'保存失败');};
  const test=async id=>{setTests(t=>({...t,[id]:{busy:true}}));
    try{const r=await apiSend('/api/solare-accounts/'+id+'/test','POST',{});
      setTests(t=>({...t,[id]:{ok:!!r.ok,text:r.ok?r.detail:(r.error||'失败')}}));}
    catch(e){setTests(t=>({...t,[id]:{ok:false,text:'测试失败'}}));}};
  const F=(label,key,type,ph,hint)=>html`<div class="form-group"><label>${label}</label>
    <input type=${type||'text'} placeholder=${ph||''} value=${form[key]||''}
      onInput=${e=>setForm({...form,[key]:e.target.value})}/>
    ${hint?html`<div class="form-hint">${hint}</div>`:null}</div>`;
  return html`<div>
  <${PageHead} title="Solare 账号" sub="多个账号统一管理，链式切换；密码加密保存在本机，页面永不显示明文"
    actions=${html`<button class="btn btn-primary" onClick=${()=>{setForm({...blank});setMsg('');}}>
      <${Ic} n="plus"/>添加账号</button>`}/>
  <div class="grid grid-accounts">${(d.accounts||[]).map(a=>html`
    <div class="acc-card" key=${a.id}>
      <div class="acc-top"><span class="acc-av">${String(a.label||a.username||'?').charAt(0).toUpperCase()}</span>
        <div class="acc-ident"><div class="acc-name">${a.label}
          ${src[a.password_source]?html`<${Tag} kind=${src[a.password_source][0]}>${src[a.password_source][1]}<//>`:null}</div>
          <div class="acc-mail">${a.username}${a.note?' · '+a.note:''}</div></div></div>
      <div class="acc-rows">
        <div class="acc-row"><span class="k">面板</span><span class="v">${a.panel_url}</span></div>
        <div class="acc-row"><span class="k">控制台</span><span class="v">${a.console_url}</span></div>
      </div>
      ${tests[a.id]?html`<div class=${'alert '+(tests[a.id].busy?'alert-info':tests[a.id].ok?'alert-ok':'alert-danger')}
        style=${{margin:'12px 0 0'}}><${Ic} n=${tests[a.id].busy?'refresh':tests[a.id].ok?'check':'alert'}/>
        <span>${tests[a.id].busy?'测试连接中…':tests[a.id].text}</span></div>`:null}
      <div class="acc-actions">
        <a class="btn btn-sm" target="_blank" rel="noopener" href=${a.panel_url}><${Ic} n="external"/>面板</a>
        <a class="btn btn-sm" target="_blank" rel="noopener" href=${a.console_url}>控制台</a>
        <button class="btn btn-sm" onClick=${()=>test(a.id)}>测试</button>
        <button class="btn btn-sm" onClick=${()=>{setForm({...a,password:''});setMsg('');}}><${Ic} n="edit"/>编辑</button>
        <button class="btn btn-sm btn-ghost" style=${{color:'var(--danger)',flex:'none'}}
          onClick=${()=>setDelId(a.id)}><${Ic} n="trash"/></button>
      </div>
      <${AccountServers} account=${a} reloadKey=${srvReload}/>
    </div>`)}</div>
  ${form?html`<div class="modal-overlay" onClick=${()=>setForm(null)}>
    <div class="modal" onClick=${e=>e.stopPropagation()}>
      <div class="modal-head"><div><h3>${form.id?'编辑账号':'添加账号'}</h3>
        <p>密码加密落盘，留空表示不修改</p></div>
        <button class="icon-x" onClick=${()=>setForm(null)}><${Ic} n="x"/></button></div>
      <div class="modal-body">
        ${msg?html`<div class="alert alert-danger"><${Ic} n="alert"/><span>${msg}</span></div>`:null}
        ${F('备注名','label','text','例如 account1')}
        ${F('面板用户名 *','username','text','we.solare.cc 登录名')}
        ${F('密码','password','password',form.password_set?'已设置，留空不改':'在这里填写密码','只保存在本机加密存储，永不回显')}
        ${F('面板地址','panel_url')}${F('客户控制台地址','console_url')}${F('备注','note')}
      </div>
      <div class="modal-foot"><button class="btn" onClick=${()=>setForm(null)}>取消</button>
        <button class="btn btn-primary" disabled=${saving} onClick=${save}>${saving?'保存中…':'保存账号'}</button></div>
    </div></div>`:null}
  ${delId?html`<${Confirm} title="删除这个账号？" desc="只删除面板里的记录，不影响 Solare 平台账号本身。"
    confirmText="删除" danger=${true} onCancel=${()=>setDelId(null)}
    onOk=${async()=>{await apiSend('/api/solare-accounts/'+delId,'DELETE');setDelId(null);load();toast('账号已删除');}}/>`:null}
  </div>`;
}

/* 单账号服务器管理：GET servers / POST power / GET console */
function AccountServers({account,reloadKey}){
  const aid=account.id;
  const [st,setSt]=useState({loading:true,data:null,error:''});
  const [confirm,setConfirm]=useState(null); /* {server,signal,label} */
  const [busy,setBusy]=useState('');
  const [consoleDlg,setConsoleDlg]=useState(null); /* {server,loading,output,error,panel_link} */
  const load=useCallback(()=>{setSt(x=>({...x,loading:true,error:''}));
    api('/api/solare-accounts/'+encodeURIComponent(aid)+'/servers')
      .then(d=>setSt({loading:false,data:d,error:''}))
      .catch(e=>{if(e!==0)setSt({loading:false,data:null,error:'服务器列表加载失败，请重试'});});
  },[aid]);
  useEffect(()=>{load();},[load,reloadKey,account.password_source]);
  const d=st.data||{};
  const pending=!!d.pending||account.password_source==='none'
    ||/还没填密码|未填密码|pending/i.test(String(d.error||''));
  const servers=d.servers||[];
  const planText=typeof d.plan==='string'?d.plan
    :(d.plan&&typeof d.plan==='object'
      ?Object.entries(d.plan).filter(([,v])=>v!=null&&v!=='')
        .filter(([,v])=>typeof v!=='object').map(([k,v])=>k+' '+v).join(' · '):'');
  const stateTag=v=>{const x=String(v.state||'').toLowerCase();
    if(v.suspended)return html`<${Tag} kind="red">已暂停<//>`;
    if(x==='running')return html`<${Tag} kind="green">运行中<//>`;
    if(/starting|restarting|installing/.test(x))return html`<${Tag} kind="amber">${v.state}<//>`;
    if(/offline|stopped|stop/.test(x))return html`<${Tag} kind="red">${v.state||'已停止'}<//>`;
    return html`<${Tag} kind="gray">${v.state||'未知'}<//>`;};
  const usage=(label,live,quota,unit)=>{const has=live!=null&&live!=='';
    const p=has&&quota?pct(+live,+quota):0;
    return html`<div class="usage-item">
      <div class="usage-lbl"><span>${label}</span>
        <span class="uv">${has?(+live).toFixed(unit==='%'?1:0)+unit:'—'} / ${quota??'—'}${quota!=null?unit:''}</span></div>
      <div class="usage-track"><span class=${'usage-fill'+(p>=90?' danger':p>=75?' warn':'')}
        style=${{width:p+'%'}}></span></div></div>`;};
  const doPower=async()=>{const {server,signal,label}=confirm;setConfirm(null);
    setBusy(server.identifier+':'+signal);
    try{const r=await apiSend('/api/solare-accounts/'+encodeURIComponent(aid)+'/power','POST',
        {server:server.identifier,signal,confirm:true});
      if(r.ok){toast('已发送'+label+'：'+(server.name||server.identifier));load();
        setTimeout(load,3000);}
      else toast(r.error||(label+'失败'),'danger');
    }catch(e){if(e!==0)toast(label+'请求失败','danger');}
    setBusy('');};
  const openConsole=async v=>{setConsoleDlg({server:v,loading:true,output:'',error:'',panel_link:v.panel_link||''});
    try{const r=await api('/api/solare-accounts/'+encodeURIComponent(aid)
        +'/console?server='+encodeURIComponent(v.identifier||v.id||''));
      setConsoleDlg({server:v,loading:false,output:r.output||'',
        error:r.ok?'':(r.error||'控制台读取失败'),panel_link:r.panel_link||v.panel_link||''});
    }catch(e){if(e!==0)setConsoleDlg({server:v,loading:false,output:'',
      error:'控制台请求失败',panel_link:v.panel_link||''});}};
  const sigBtn=(v,signal,label,icon,cls,disabled)=>html`
    <button class=${'btn btn-sm '+(cls||'')} disabled=${disabled||busy===(v.identifier+':'+signal)}
      onClick=${()=>setConfirm({server:v,signal,label})}>
      <${Ic} n=${icon}/>${busy===(v.identifier+':'+signal)?'发送中…':label}</button>`;
  return html`<div class="srv-section">
    <div class="srv-head"><h4><${Ic} n="server"/>服务器
      ${!st.loading&&!pending&&d.ok?html`<span class="tag">${servers.length} 台</span>`:null}</h4>
      ${planText?html`<span class="srv-plan">${planText}</span>`:null}
      <span class="spacer"></span>
      <button class="btn btn-sm" disabled=${st.loading} onClick=${load}>
        <${Ic} n="refresh" cls=${st.loading?'spin':''}/>刷新</button></div>
    ${pending&&account.password_source==='none'?html`<div class="acc-pending srv-state-note"><b>还没填密码</b>，点上方「编辑」填写后自动接入，
        填好保存这里就会显示服务器和用量。</div>`
    :st.loading&&!st.data?html`<div class="srv-loading"><${Ic} n="refresh" cls="spin"/>
        正在加载服务器…</div>`
    :pending?html`<div class="acc-pending srv-state-note"><b>还没填密码</b>，点上方「编辑」填写后自动接入，
        填好保存这里就会显示服务器和用量。</div>`
    :(st.error||d.ok===false)?html`<div><div class="alert alert-danger srv-state-note">
        <${Ic} n="alert"/><span>${st.error||d.error||'服务器列表读取失败'}</span></div>
        <button class="btn btn-sm" style=${{marginTop:'9px'}} onClick=${load}>
          <${Ic} n="refresh"/>重试</button></div>`
    :servers.length===0?html`<div class="acc-pending srv-state-note">这个账号下暂时没有服务器。</div>`
    :html`<div class="srv-list">${servers.map(v=>{const running=String(v.state||'').toLowerCase()==='running';
      return html`<div class="srv-row" key=${v.identifier||v.id}>
      <div class="srv-top"><div style=${{minWidth:0}}>
          <div class="srv-name">${v.name||v.identifier||v.id}</div>
          <div class="srv-sub">${v.identifier||''}${v.egg?' · '+(typeof v.egg==='object'?(v.egg.name||''):v.egg):''}</div></div>
        <span class="spacer"></span>${stateTag(v)}</div>
      <div class="srv-meta">
        ${v.address?html`<span class="m"><${Ic} n="link"/><span class="mono">${v.address}</span>
          <button class="copy-btn" title="复制地址" onClick=${()=>copyText(v.address)}><${Ic} n="copy"/></button></span>`:null}
        ${v.node?html`<span class="m"><${Ic} n="server"/>节点 ${v.node}</span>`:null}
        <span class="m"><${Ic} n="clock"/>运行 ${fmtUptime(v.uptime)}</span>
      </div>
      <div class="srv-usage">
        ${usage('CPU',v.liveCpu,v.cpu,'%')}
        ${usage('内存',v.liveRam,v.ram,' MB')}
        ${usage('磁盘',v.liveDisk,v.disk,' MB')}
      </div>
      <div class="srv-actions">
        ${sigBtn(v,'start','启动','play','',running||v.suspended)}
        ${sigBtn(v,'restart','重启','refresh','',!running||v.suspended)}
        ${sigBtn(v,'stop','停止','stop','btn-danger-soft',!running||v.suspended)}
        <button class="btn btn-sm" onClick=${()=>openConsole(v)}><${Ic} n="terminal"/>控制台</button>
        ${v.panel_link?html`<a class="btn btn-sm" target="_blank" rel="noopener" href=${v.panel_link}>
          <${Ic} n="external"/>面板</a>`:null}
      </div>
    </div>`;})}</div>`}
    ${confirm?html`<${Confirm}
      title=${'确认'+confirm.label+'这台服务器？'}
      desc=${(confirm.server.name||confirm.server.identifier)
        +(confirm.signal==='stop'?' 将立即停止，正在跑的服务会中断。'
          :confirm.signal==='restart'?' 将重启，服务会短暂中断。':' 将开始启动。')}
      confirmText=${'确认'+confirm.label} danger=${confirm.signal==='stop'}
      onCancel=${()=>setConfirm(null)} onOk=${doPower}/>`:null}
    ${consoleDlg?html`<div class="modal-overlay" onClick=${()=>setConsoleDlg(null)}>
      <div class="modal wide" onClick=${e=>e.stopPropagation()}>
        <div class="modal-head"><div><h3>控制台 · ${consoleDlg.server.name||consoleDlg.server.identifier}</h3>
          <p>${consoleDlg.server.identifier||''}</p></div>
          <button class="icon-x" onClick=${()=>setConsoleDlg(null)}><${Ic} n="x"/></button></div>
        <div class="modal-body">
          ${consoleDlg.loading?html`<div class="srv-loading"><${Ic} n="refresh" cls="spin"/>
              正在读取控制台…</div>`
          :consoleDlg.error?html`<div><div class="alert alert-danger"><${Ic} n="alert"/>
              <span>${consoleDlg.error}</span></div>
              ${consoleDlg.panel_link?html`<a class="btn" target="_blank" rel="noopener"
                href=${consoleDlg.panel_link}><${Ic} n="external"/>打开面板看控制台</a>`:null}</div>`
          :html`<pre class="console-pre">${consoleDlg.output||'(控制台暂无输出)'}</pre>`}
        </div>
        <div class="modal-foot">
          ${consoleDlg.output?html`<button class="btn" onClick=${()=>copyText(consoleDlg.output)}>
            <${Ic} n="copy"/>复制输出</button>`:null}
          <button class="btn" onClick=${()=>openConsole(consoleDlg.server)}>
            <${Ic} n="refresh"/>刷新</button>
          <button class="btn btn-primary" onClick=${()=>setConsoleDlg(null)}>关闭</button>
        </div>
      </div></div>`:null}
  </div>`;
}
/* ---------------- 文件管理（标准文件管理器） ---------------- */
function Files(){
  const [path,setPath]=useState('');const [d,setD]=useState(null);const [err,setErr]=useState('');
  const [view,setView]=useState('list');const [q,setQ]=useState('');
  const [sortKey,setSortKey]=useState('name');const [sortDir,setSortDir]=useState(1);
  const [editor,setEditor]=useState(null);const [confirmDel,setConfirmDel]=useState(null);
  const [nameDlg,setNameDlg]=useState(null);const [uploading,setUploading]=useState(false);
  const fileRef=useRef(null);
  const tg=useTargets();const target=tg.target;
  const load=useCallback((p,tgt)=>{setPath(p);setErr('');
    api('/api/files?path='+encodeURIComponent(p)+'&target='+encodeURIComponent(tgt||'local'))
      .then(setD)
      .catch(e=>{if(e!==0)setErr('加载失败');});},[]);
  useEffect(()=>{load('','local');},[load]);
  const switchTarget=t=>{tg.setTarget(t);setQ('');setEditor(null);setNameDlg(null);
    setConfirmDel(null);setD(null);load('',t);};
  const head=html`<div>
    <${PageHead} title="文件管理" sub=${'当前目标：'+(tg.cur.label||target)
      +' · home 目录内浏览与管理；密钥/配置文件只显示名称，不可读、不可下载、不可删'}
      actions=${html`
        <button class="btn" disabled=${!d||!!err||!!d.error} onClick=${()=>setNameDlg({kind:'newfile',value:''})}><${Ic} n="file"/>新建文件</button>
        <button class="btn" disabled=${!d||!!err||!!d.error} onClick=${()=>setNameDlg({kind:'mkdir',value:''})}><${Ic} n="folder"/>新建文件夹</button>
        <button class="btn btn-primary" disabled=${uploading||!d||!!err||!!d.error} onClick=${()=>fileRef.current&&fileRef.current.click()}>
          <${Ic} n="upload"/>${uploading?'上传中…':'上传文件'}</button>
        <input ref=${fileRef} type="file" multiple style=${{display:'none'}}
          onChange=${e=>{doUpload(e.target.files);e.target.value='';}}/>`}/>
    <${TargetBar} tg=${tg} onChange=${switchTarget}/></div>`;
  if(err)return html`<div>${head}<${ErrBox} msg=${err} retry=${()=>load(path,target)}/></div>`;
  if(!d)return html`<div>${head}<${Loading}/></div>`;
  if(d.error)return html`<div>${head}<${ErrBox} msg=${d.error} retry=${()=>load('',target)}/></div>`;
  let entries=[...(d.entries||[])];
  if(q.trim())entries=entries.filter(e=>e.name.toLowerCase().includes(q.trim().toLowerCase()));
  entries.sort((a,b)=>{if(a.dir!==b.dir)return a.dir?-1:1;
    let r=0;
    if(sortKey==='name')r=a.name.localeCompare(b.name);
    else if(sortKey==='size')r=(a.size||0)-(b.size||0);
    else r=String(a.mtime).localeCompare(String(b.mtime));
    return r*sortDir;});
  const crumbs=(d.path==='.'||!d.path)?[]:d.path.split('/');
  const openEditor=async e=>{const r=await api('/api/files/read?path='+encodeURIComponent(e.path)
      +'&target='+encodeURIComponent(target));
    if(r.error){toast(r.error,'danger');return;}
    setEditor({path:r.path,name:r.name,content:r.content,orig:r.content});};
  const saveEditor=async()=>{const r=await apiSend('/api/files/write','POST',
      {path:editor.path,content:editor.content,target});
    if(r.ok){toast('已保存（原文件备份为 .bak-panel）');setEditor(null);load(path,target);}
    else toast(r.error||'保存失败','danger');};
  const doDelete=async recursive=>{const e=confirmDel;
    const r=await apiSend('/api/files/delete','POST',{path:e.path,recursive:!!recursive,target});
    if(r.ok){toast('已删除 '+e.name);setConfirmDel(null);load(path,target);}
    else if(r.need_recursive){setConfirmDel({...e,needRecursive:true});}
    else toast(r.error||'删除失败','danger');};
  const doName=async()=>{const {kind,value}=nameDlg;
    if(!value.trim()){toast('名称不能为空','warn');return;}
    let r;
    if(kind==='mkdir')r=await apiSend('/api/files/mkdir','POST',{dir:path,name:value.trim(),target});
    else if(kind==='newfile')r=await apiSend('/api/files/write','POST',
      {path:(path?path+'/':'')+value.trim(),content:'',target});
    else r=await apiSend('/api/files/rename','POST',
      {path:nameDlg.target.path,name:value.trim(),target});
    if(r.ok){toast('操作成功');setNameDlg(null);load(path,target);}
    else toast(r.error||'操作失败','danger');};
  const doUpload=async files=>{if(!files||!files.length)return;setUploading(true);
    for(const f of files){
      const fd=new FormData();fd.append('dir',path);fd.append('target',target);fd.append('file',f);
      try{const r=await fetch('/api/files/upload',{method:'POST',body:fd});
        const j=await r.json();
        if(j.ok)toast('已上传 '+j.name);else toast(j.error||'上传失败','danger');
      }catch(e){toast('上传失败','danger');}}
    setUploading(false);load(path,target);};
  const fileIcon=e=>e.secret?'lock':e.dir?'folder':'file';
  const actions=e=>html`<div class="row-actions">
    ${!e.dir&&!e.secret?html`<button class="icon-btn" title="预览 / 编辑" onClick=${()=>openEditor(e)}><${Ic} n="eye"/></button>
      <a class="icon-btn" title="下载" href=${'/api/files/download?path='+encodeURIComponent(e.path)+'&target='+encodeURIComponent(target)}><${Ic} n="download"/></a>`:null}
    ${!e.secret?html`<button class="icon-btn" title="重命名"
        onClick=${()=>setNameDlg({kind:'rename',target:e,value:e.name})}><${Ic} n="edit"/></button>
      <button class="icon-btn danger" title="删除" onClick=${()=>setConfirmDel(e)}><${Ic} n="trash"/></button>`:null}
  </div>`;
  const sortHead=(label,key)=>html`<th style=${{cursor:'pointer',userSelect:'none'}}
    onClick=${()=>{if(sortKey===key)setSortDir(-sortDir);else{setSortKey(key);setSortDir(1);}}}>
    ${label}${sortKey===key?(sortDir>0?' ↑':' ↓'):''}</th>`;
  return html`<div>
  ${head}
  <div class="panel">
    <div class="panel-head" style=${{flexWrap:'wrap',gap:'10px'}}>
      <div class="crumbs">
        <button class=${'crumb-btn'+(crumbs.length?'':' cur')} onClick=${()=>load('',target)}>
          <${Ic} n="home"/>${target==='local'?'home':'根目录'}</button>
        ${crumbs.map((c,i)=>html`<span key=${i} style=${{display:'inline-flex',alignItems:'center'}}>
          <span class="sep">/</span>
          <button class=${'crumb-btn'+(i===crumbs.length-1?' cur':'')}
            onClick=${()=>load(crumbs.slice(0,i+1).join('/'),target)}>${c}</button></span>`)}
      </div>
      <div style=${{display:'flex',gap:'8px',alignItems:'center',flexWrap:'wrap'}}>
        <div class="search-wrap" style=${{minWidth:'150px',maxWidth:'230px'}}><${Ic} n="search"/>
          <input class="input" style=${{height:'30px'}} placeholder="搜索当前目录"
            value=${q} onInput=${e=>setQ(e.target.value)}/></div>
        ${target==='local'?html`<button class="btn btn-sm" onClick=${()=>load('.panel',target)}>.panel</button>`:null}
        <button class="btn btn-sm" onClick=${()=>load(path,target)}><${Ic} n="refresh"/>刷新</button>
        <div class="seg">
          <button class=${view==='list'?'on':''} onClick=${()=>setView('list')} title="列表视图"><${Ic} n="list"/></button>
          <button class=${view==='grid'?'on':''} onClick=${()=>setView('grid')} title="网格视图"><${Ic} n="grid-view"/></button>
        </div>
      </div>
    </div>
    ${entries.length===0?html`<${Empty} icon="folder" title="这里是空的" sub=${q?'没有匹配的文件':'上传文件或新建文件夹开始'}/>`
    :view==='list'?html`<div class="table-wrap"><table class="tbl">
      <thead><tr>${sortHead('名称','name')}${sortHead('大小','size')}${sortHead('修改时间','mtime')}
        <th style=${{textAlign:'right'}}>操作</th></tr></thead>
      <tbody>${entries.map(e=>html`<tr key=${e.path}>
        <td><div style=${{display:'flex',alignItems:'center',gap:'10px'}}>
          <span class=${'file-ico'+(e.secret?' secret':e.dir?' dir':'')}><${Ic} n=${fileIcon(e)}/></span>
          ${e.dir?html`<a href="#" style=${{fontWeight:600}}
              onClick=${ev=>{ev.preventDefault();load(e.path,target);}}>${e.name}</a>`
            :html`<span style=${{fontWeight:550}}>${e.name}</span>`}
          ${e.secret?html`<${Tag} kind="red">受保护<//>`:null}
        </div></td>
        <td class="num">${e.dir?'—':fmtSize(e.size)}</td>
        <td class="num" style=${{color:'var(--text-2)'}}>${e.mtime}</td>
        <td>${actions(e)}</td></tr>`)}</tbody></table></div>`
    :html`<div class="file-grid">${entries.map(e=>html`
      <div class="file-tile" key=${e.path}
        onClick=${()=>{if(e.dir)load(e.path,target);else if(!e.secret)openEditor(e);}}>
        <span class=${'file-ico'+(e.secret?' secret':e.dir?' dir':'')}><${Ic} n=${fileIcon(e)}/></span>
        <div class="fname" title=${e.name}>${e.name}</div>
        <div class="fmeta">${e.secret?'受保护':e.dir?'文件夹':fmtSize(e.size)}</div>
      </div>`)}</div>`}
    <div class="panel-foot"><span>共 ${entries.length} 项 · ~/${d.path==='.'?'':d.path}</span>
      <span>上传/下载上限 50MB · 在线编辑上限 512KB</span></div>
  </div>
  ${editor?html`<div class="modal-overlay" onClick=${()=>setEditor(null)}>
    <div class="modal wide" onClick=${e=>e.stopPropagation()}>
      <div class="modal-head"><div><h3>${editor.name}</h3><p>~/${editor.path} · 保存前自动备份 .bak-panel</p></div>
        <button class="icon-x" onClick=${()=>setEditor(null)}><${Ic} n="x"/></button></div>
      <div class="modal-body">
        <textarea class="code-editor" spellCheck=${false} value=${editor.content}
          onInput=${e=>setEditor({...editor,content:e.target.value})}></textarea></div>
      <div class="modal-foot">
        <span class="muted" style=${{marginRight:'auto'}}>${editor.content.length} 字符${editor.content!==editor.orig?' · 有未保存修改':''}</span>
        <button class="btn" onClick=${()=>setEditor(null)}>关闭</button>
        <button class="btn btn-primary" disabled=${editor.content===editor.orig} onClick=${saveEditor}>保存</button>
      </div></div></div>`:null}
  ${nameDlg?html`<div class="modal-overlay" onClick=${()=>setNameDlg(null)}>
    <div class="modal" style=${{maxWidth:'420px'}} onClick=${e=>e.stopPropagation()}>
      <div class="modal-head"><div><h3>${nameDlg.kind==='mkdir'?'新建文件夹':nameDlg.kind==='newfile'?'新建文件':'重命名'}</h3>
        <p>${nameDlg.kind==='rename'?nameDlg.target.name:'位置：~/'+(path||'')}</p></div>
        <button class="icon-x" onClick=${()=>setNameDlg(null)}><${Ic} n="x"/></button></div>
      <div class="modal-body"><div class="form-group" style=${{margin:0}}><label>名称</label>
        <input autoFocus value=${nameDlg.value} placeholder="输入名称"
          onInput=${e=>setNameDlg({...nameDlg,value:e.target.value})}
          onKeyDown=${e=>{if(e.key==='Enter')doName();}}/></div></div>
      <div class="modal-foot"><button class="btn" onClick=${()=>setNameDlg(null)}>取消</button>
        <button class="btn btn-primary" onClick=${doName}>确定</button></div>
    </div></div>`:null}
  ${confirmDel?html`<${Confirm}
    title=${confirmDel.needRecursive?'文件夹非空，递归删除？':'删除「'+confirmDel.name+'」？'}
    desc=${confirmDel.needRecursive?'将删除该文件夹及其全部内容，此操作不可恢复。':'此操作不可恢复。'}
    confirmText=${confirmDel.needRecursive?'递归删除':'删除'} danger=${true}
    onCancel=${()=>setConfirmDel(null)} onOk=${()=>doDelete(confirmDel.needRecursive)}/>`:null}
  </div>`;
}

/* ---------------- 命令窗口（标准终端，白名单只读） ---------------- */
function Terminal(){
  const [lines,setLines]=useState([{t:'sys',text:'Solare 只读终端 · 白名单命令：ps / df / free / uptime / whoami / date / hostname / ss / ls [路径]'}]);
  const [cmd,setCmd]=useState('');const [hist,setHist]=useState([]);const [hi,setHi]=useState(-1);
  const [busy,setBusy]=useState(false);const outRef=useRef(null);const inRef=useRef(null);
  const tg=useTargets();const target=tg.target;
  const switchTarget=t=>{tg.setTarget(t);
    const info=tg.targets.find(x=>x.id===t)||{label:t};
    setLines([{t:'sys',text:'已切换到目标：'+(info.label||t)
      +(info.note?' · '+info.note:'')+'（只读白名单命令）'}]);
    if(inRef.current)inRef.current.focus();};
  useEffect(()=>{if(outRef.current)outRef.current.scrollTop=outRef.current.scrollHeight;},[lines]);
  const run=async c=>{const v=(c??cmd).trim();if(!v||busy)return;
    if(v==='clear'){setLines([]);setCmd('');return;}
    setHist(h=>[v,...h].slice(0,50));setHi(-1);setCmd('');setBusy(true);
    setLines(l=>[...l,{t:'cmd',text:'$ '+v}]);
    try{const d=await apiSend('/api/terminal','POST',{cmd:v,target});
      setLines(l=>[...l,{t:d.error?'err':'out',text:d.error?('✗ '+d.error):(d.output||'(无输出)')}]);
    }catch(e){if(e!==0)setLines(l=>[...l,{t:'err',text:'✗ 请求失败'}]);}
    setBusy(false);if(inRef.current)inRef.current.focus();};
  const onKey=e=>{
    if(e.key==='Enter')run();
    else if(e.key==='ArrowUp'){e.preventDefault();
      const n=Math.min(hist.length-1,hi+1);if(hist[n]){setHi(n);setCmd(hist[n]);}}
    else if(e.key==='ArrowDown'){e.preventDefault();
      const n=hi-1;setHi(n);setCmd(n>=0?hist[n]:'');}
    else if(e.key==='l'&&e.ctrlKey){e.preventDefault();setLines([]);}};
  return html`<div>
  <${PageHead} title="命令窗口" sub=${'当前目标：'+(tg.cur.label||target)
      +' · 只读白名单终端：无 shell、无管道/重定向，输出脱敏截断；↑↓ 历史，Ctrl+L 清屏'}/>
  <${TargetBar} tg=${tg} onChange=${switchTarget}/>
  <div class="chip-row">${['ps','df','free','uptime','ss','ls','ls .panel','hostname','date'].map(c=>html`
    <button class="cmd-chip" key=${c} onClick=${()=>run(c)}>${c}</button>`)}</div>
  <div class="term-shell">
    <div class="term-bar">
      <span class="tdot" style=${{background:'#e24b4b'}}></span>
      <span class="tdot" style=${{background:'#e69500'}}></span>
      <span class="tdot" style=${{background:'#37cf6c'}}></span>
      <span style=${{marginLeft:'6px'}}>${tg.cur.label||target} · 只读终端</span>
      <span class="spacer"></span>
      <button title="复制全部输出" onClick=${()=>copyText(lines.map(l=>l.text).join('\n'))}><${Ic} n="copy"/></button>
      <button title="清屏" onClick=${()=>setLines([])}><${Ic} n="trash"/></button>
    </div>
    <pre class="term-out" ref=${outRef}>${lines.map((l,i)=>html`
      <div key=${i} class=${l.t==='cmd'?'cmdline':l.t==='err'?'errline':''}>${l.text}</div>`)}</pre>
    <div class="term-input-row"><span class="prompt">$</span>
      <input ref=${inRef} autoFocus placeholder=${busy?'执行中…':'输入命令，例如 ps 或 ls .panel'}
        value=${cmd} disabled=${busy} onInput=${e=>setCmd(e.target.value)} onKeyDown=${onKey}/>
      <button class="btn btn-primary btn-sm" disabled=${busy} onClick=${()=>run()}>
        <${Ic} n="play"/>执行</button>
    </div>
  </div>
  <div class="alert alert-info" style=${{marginTop:'14px'}}><${Ic} n="info"/>
    <span>安全策略：仅白名单只读命令，ls 只能看 home 内非密钥目录；需要完整 shell 请走 SSH / Tailscale。</span></div>
  </div>`;
}
/* ---------------- 日志 ---------------- */
function Logs(){
  const [lv,setLv]=useState('');const [q,setQ]=useState('');const [off,setOff]=useState(0);
  const [d,setD]=useState(null);const [files,setFiles]=useState([]);const [view,setView]=useState(null);
  const load=useCallback((o,l,qq)=>{api('/api/logs?limit=50&offset='+o+'&level='+l+'&q='+encodeURIComponent(qq)).then(setD);},[]);
  useEffect(()=>{load(0,'','');api('/api/logs/files').then(f=>setFiles(f.files||[]));},[load]);
  const goPage=o=>{const n=Math.max(0,o);setOff(n);load(n,lv,q);};
  const lvTag=l=>/ERROR/i.test(l)?'red':/WARN/i.test(l)?'amber':'blue';
  return html`<div>
  <${PageHead} title="日志" sub="巡检日志分页查询 + 日志文件尾部查看"/>
  <div class="toolbar">
    <select class="select" value=${lv} onChange=${e=>setLv(e.target.value)}>
      <option value="">全部级别</option><option>INFO</option><option>WARN</option><option>ERROR</option></select>
    <div class="search-wrap"><${Ic} n="search"/>
      <input class="input" placeholder="搜索关键词" value=${q}
        onInput=${e=>setQ(e.target.value)} onKeyDown=${e=>{if(e.key==='Enter')goPage(0);}}/></div>
    <button class="btn btn-primary" onClick=${()=>goPage(0)}><${Ic} n="search"/>查询</button>
    <span class="spacer"></span><span class="muted">${d?('共 '+d.total+' 条'):'加载中…'}</span>
  </div>
  <div class="panel">
    ${d?(d.rows||[]).length?html`<div class="table-wrap"><table class="tbl">
      <thead><tr><th>时间</th><th>级别</th><th>来源</th><th>内容</th></tr></thead>
      <tbody>${d.rows.map((r,i)=>html`<tr key=${i}>
        <td class="num" style=${{whiteSpace:'nowrap'}}>${r.time}</td>
        <td><${Tag} kind=${lvTag(r.level)}>${r.level}<//></td>
        <td class="num">${r.source}</td><td>${r.message}</td></tr>`)}</tbody></table></div>`
      :html`<${Empty} icon="journal" title="没有匹配的日志" sub="调整级别或关键词再试"/>`
    :html`<div class="panel-body"><div class="skel" style=${{height:'220px'}}></div></div>`}
    <div class="pager"><span>第 ${off+1} – ${Math.min(off+50,d?d.total:0)} 条 / 共 ${d?d.total:0}</span>
      <button class="btn btn-sm" disabled=${off===0} onClick=${()=>goPage(off-50)}>上一页</button>
      <button class="btn btn-sm" disabled=${!d||off+50>=d.total} onClick=${()=>goPage(off+50)}>下一页</button></div>
  </div>
  <div class="section-head"><h2><${Ic} n="journal"/>日志文件<span class="sub">${files.length} 个</span></h2></div>
  <div class="grid grid-cards">${files.map(x=>html`
    <div class="panel" key=${x.path}><div class="panel-body">
      <div style=${{display:'flex',gap:'11px',alignItems:'center'}}>
        <span class="file-ico"><${Ic} n="file"/></span>
        <div style=${{flex:1,minWidth:0}}><div style=${{fontWeight:650}}>${x.name}</div>
        <div class="small num">${fmtSize(x.size)} · ${x.mtime}</div></div>
        <button class="btn btn-sm" onClick=${async()=>{
          const v=await api('/api/logs/file?tail=200&path='+encodeURIComponent(x.path));
          setView({p:x.path,lines:v.lines||[]});}}><${Ic} n="eye"/>看尾部</button>
      </div></div></div>`)}</div>
  ${view?html`<div style=${{marginTop:'16px'}}>
    <div class="section-head"><h2>${view.p}</h2>
      <button class="btn btn-sm" onClick=${()=>copyText(view.lines.join('\n'))}><${Ic} n="copy"/>复制</button></div>
    <div class="term-shell"><pre class="term-out" style=${{maxHeight:'380px'}}>${view.lines.join('\n')}</pre></div>
  </div>`:null}
  </div>`;
}

/* ---------------- 通用卡片组 ---------------- */
const InfoCard=({icon,title,rows,logo})=>html`<div class="panel"><div class="panel-body">
  <div style=${{display:'flex',gap:'11px',alignItems:'center',marginBottom:'10px'}}>
    ${logo?html`<${PlatLogo} name=${logo} size="sm"/>`
      :html`<span class="title-ico"><${Ic} n=${icon||'info'}/></span>`}
    <div style=${{fontWeight:700,fontSize:'13.5px'}}>${title}</div></div>
  ${rows.filter(Boolean).map((r,i)=>html`<div key=${i} class="muted"
    style=${{padding:'3.5px 0',lineHeight:1.6,wordBreak:'break-all'}}>${r}</div>`)}
</div></div>`;

function Gpu(){
  const [kg,setKg]=useState(null);const [cb,setCb]=useState(null);
  const [legacy,setLegacy]=useState(null);const [err,setErr]=useState('');
  const [busy,setBusy]=useState(false);const [out,setOut]=useState('');
  const [confirm,setConfirm]=useState(null);
  const [slug,setSlug]=useState('');const [accel,setAccel]=useState('NvidiaTeslaT4');
  const [code,setCode]=useState('');const [script,setScript]=useState('');
  const [cbName,setCbName]=useState('panel-t4');const [cbGpu,setCbGpu]=useState('T4');
  const [cbSel,setCbSel]=useState('');const [cbCode,setCbCode]=useState('');
  const load=()=>{setErr('');
    api('/api/kaggle/status').then(setKg).catch(e=>{if(e!==0)setErr('Kaggle 加载失败');});
    api('/api/colab/status').then(d=>{setCb(d);
      if(d.sessions&&d.sessions.length&&!cbSel)setCbSel(d.sessions[0].name);})
      .catch(e=>{if(e!==0)setErr('Colab 加载失败');});
    api('/api/gpu').then(setLegacy).catch(()=>{});};
  useEffect(load,[]);
  const act=async()=>{const c=confirm;setConfirm(null);if(!c||busy)return;
    setBusy(true);setOut(c.label+' 执行中…');
    try{const r=await apiSend(c.url,'POST',Object.assign({},c.body,{confirm:true}));
      if(r.error){setOut('错误：'+r.error);toast(r.error,'danger');}
      else{setOut((r.ok===false?'未完成':'完成')+'\n'+(r.output||r.status||'')
        +(r.files?'\n文件：'+r.files.map(f=>f.name+' ('+f.size+' B)').join('，'):'')
        +(r.dest?'\n已下载到 '+r.dest:''));
        toast(c.label+' 已提交');load();}
    }catch(e){if(e!==0)setOut('请求失败，请重试');}
    setBusy(false);};
  const kStatus=async ref=>{if(busy)return;setBusy(true);setOut('查询 '+ref+' 状态…');
    try{const r=await api('/api/kaggle/kernel/status?ref='+encodeURIComponent(ref));
      setOut(r.error?('错误：'+r.error):(ref+'\n'+(r.status||'')));}
    catch(e){if(e!==0)setOut('请求失败，请重试');}
    setBusy(false);};
  const quotaBar=q=>{const p=q.total_h?pct(q.used_h||0,q.total_h):0;
    return html`<div key=${q.resource} style=${{margin:'10px 0'}}>
      <div style=${{display:'flex',justifyContent:'space-between',fontSize:'13px'}}>
        <b>${q.resource}</b><span class="num">已用 ${q.used_h??'-'}h / 共 ${q.total_h??'-'}h
        · 剩 ${q.remaining_h??'-'}h</span></div>
      <span class="res-track" style=${{display:'block',marginTop:'6px'}}>
        <span class="res-fill" style=${{'--w':p+'%'}}></span></span>
      <div class="small muted" style=${{marginTop:'4px'}}>刷新 ${q.refresh_at||'-'}</div>
    </div>`;};
  return html`<div>
  <${PageHead} title="GPU" sub="Kaggle 每周免费额度 + Colab 会话，提交任务前都会确认"
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  ${err?html`<${ErrBox} msg=${err} retry=${load}/>`:null}
  <div class="grid" style=${{gridTemplateColumns:'repeat(auto-fit,minmax(min(420px,100%),1fr))',alignItems:'start'}}>
  <div class="panel"><div class="panel-body">
    <div style=${{display:'flex',alignItems:'center',gap:'10px',marginBottom:'8px'}}>
      <${PlatLogo} name="Kaggle" size="sm"/>
      <div style=${{flex:1}}><div style=${{fontWeight:800,fontSize:'16px'}}>Kaggle</div>
        <div class="small muted">账号 ${kg?kg.account:'…'}${kg&&kg.version?' · '+kg.version:''}</div></div>
      ${kg?(kg.error?html`<${Tag} kind="amber">异常<//>`
        :html`<span class="pill"><span class="pill-dot"></span>已登录</span>`):null}
    </div>
    ${!kg?html`<${Loading}/>`
      :kg.error?html`<div class="alert alert-danger">${kg.error}</div>`
      :html`<div>${(kg.quota||[]).map(quotaBar)}</div>`}
    <div style=${{fontWeight:700,margin:'16px 0 8px'}}>我的 kernels（最近 10）</div>
    ${kg&&(kg.kernels||[]).length?html`<div class="table-wrap"><table class="tbl">
      <thead><tr><th>kernel</th><th>最近运行</th><th>操作</th></tr></thead>
      <tbody>${kg.kernels.map(k=>html`<tr key=${k.ref}>
        <td><div>${k.title||k.ref}</div><div class="small muted num">${k.ref}</div></td>
        <td class="num small">${(k.last_run||'').replace('T',' ').slice(0,19)}</td>
        <td><div style=${{display:'flex',gap:'6px',flexWrap:'wrap'}}>
          <button class="btn btn-sm" disabled=${busy} onClick=${()=>kStatus(k.ref)}>状态</button>
          <button class="btn btn-sm" disabled=${busy}
            onClick=${()=>setConfirm({label:'下载 output',url:'/api/kaggle/kernel/output',
              body:{ref:k.ref},title:'下载 '+k.ref+' 的 output？',
              desc:'下载到容器 ~/kaggle-output/，大文件会占磁盘。'})}>
            <${Ic} n="download"/>output</button>
        </div></td></tr>`)}</tbody></table></div>`
      :html`<div class="muted small">暂无 kernel</div>`}
    <div style=${{fontWeight:700,margin:'18px 0 8px'}}>提交脚本任务</div>
    <div class="toolbar" style=${{display:'flex',gap:'9px',flexWrap:'wrap'}}>
      <input class="input" style=${{flex:'1 1 180px'}} value=${slug}
        placeholder="slug（小写字母/数字/-）" onInput=${e=>setSlug(e.target.value)}/>
      <select class="select" value=${accel} onChange=${e=>setAccel(e.target.value)}>
        <option value="NvidiaTeslaT4">GPU T4x2</option>
        <option value="cpu">CPU</option></select>
      <select class="select" value=${script} onChange=${e=>setScript(e.target.value)}>
        <option value="">粘贴代码（不用容器文件）</option>
        ${((kg&&kg.scripts)||[]).map(s=>html`<option key=${s} value=${s}>~/${s}</option>`)}
      </select>
    </div>
    ${script?null:html`<textarea class="input" rows="6"
      style=${{width:'100%',marginTop:'10px',fontFamily:'monospace'}}
      placeholder="Python 代码，例如 print('hello')"
      value=${code} onInput=${e=>setCode(e.target.value)}></textarea>`}
    <div class="small muted" style=${{marginTop:'8px',lineHeight:1.7}}>
      以私有 script kernel 提交（不联网），GPU 任务消耗每周 30h 额度。
      提交后在上方列表查状态，跑完下载 output。</div>
    <button class="btn btn-primary" style=${{marginTop:'10px'}}
      disabled=${busy||!slug.trim()||(!script&&!code.trim())}
      onClick=${()=>setConfirm({label:'提交 Kaggle kernel',url:'/api/kaggle/push',
        body:{slug:slug.trim(),accelerator:accel,code:script?'':code,
          script_path:script},
        title:'提交 kernel '+slug.trim()+'？',
        desc:(accel==='cpu'?'CPU 任务。':'GPU T4x2 任务，会消耗每周 GPU 额度。')
          +'私有 kernel，不联网。'})}>
      <${Ic} n="play"/>${busy?'执行中…':'提交任务'}</button>
  </div></div>
  <div class="panel"><div class="panel-body">
    <div style=${{display:'flex',alignItems:'center',gap:'10px',marginBottom:'8px'}}>
      <${PlatLogo} name="Colab" size="sm"/>
      <div style=${{flex:1}}><div style=${{fontWeight:800,fontSize:'16px'}}>Google Colab</div>
        <div class="small muted">${cb?(cb.account||'Google 账号'):'…'}</div></div>
      ${cb?(cb.authorized?html`<span class="pill"><span class="pill-dot"></span>已授权</span>`
        :html`<${Tag} kind="amber">未授权<//>`):null}
    </div>
    ${!cb?html`<${Loading}/>`
      :!cb.authorized?html`<div class="alert" style=${{lineHeight:1.8}}>
          还没完成 Google 授权。在容器运行 <b>colab usage</b>，打开提示的链接批准，
          把页面显示的 code 粘贴回去即可。授权后刷新本页，这里会显示用量与会话。
          token 存容器 keyring，面板不回传。</div>`
      :html`<div>
        ${cb.usage?html`<pre class="num" style=${{whiteSpace:'pre-wrap',fontSize:'12px',
          margin:'6px 0',lineHeight:1.7}}>${cb.usage}</pre>`:null}
        <div style=${{fontWeight:700,margin:'14px 0 8px'}}>会话</div>
        ${(cb.sessions||[]).length?cb.sessions.map(s=>html`
          <div key=${s.name} style=${{display:'flex',alignItems:'center',gap:'8px',
            padding:'8px 0',borderTop:'1px solid var(--border)',flexWrap:'wrap'}}>
            <b>${s.name}</b><span class="small muted" style=${{flex:1}}>${s.detail}</span>
            <button class="btn btn-sm" disabled=${busy}
              onClick=${()=>setConfirm({label:'停止 Colab 会话',url:'/api/colab/stop',
                body:{session:s.name},title:'停止会话 '+s.name+'？',
                desc:'停止后运行时释放，未保存的数据会丢失。'})}>
              <${Ic} n="stop"/>停止</button>
          </div>`)
          :html`<div class="muted small">${cb.sessions_text||'暂无活跃会话'}</div>`}
        <div style=${{fontWeight:700,margin:'18px 0 8px'}}>新建会话</div>
        <div class="toolbar" style=${{display:'flex',gap:'9px',flexWrap:'wrap'}}>
          <input class="input" style=${{flex:'1 1 160px'}} value=${cbName}
            placeholder="会话名" onInput=${e=>setCbName(e.target.value)}/>
          <select class="select" value=${cbGpu} onChange=${e=>setCbGpu(e.target.value)}>
            <option value="T4">GPU T4</option><option value="cpu">CPU</option></select>
          <button class="btn btn-primary" disabled=${busy||!cbName.trim()}
            onClick=${()=>setConfirm({label:'新建 Colab 会话',url:'/api/colab/new',
              body:{session:cbName.trim(),gpu:cbGpu},
              title:'新建会话 '+cbName.trim()+'？',
              desc:(cbGpu==='cpu'?'CPU 运行时。':'T4 GPU 运行时，会消耗 compute units。')})}>
            <${Ic} n="plus"/>新建</button>
        </div>
        <div style=${{fontWeight:700,margin:'18px 0 8px'}}>exec 代码小窗</div>
        <div class="toolbar" style=${{display:'flex',gap:'9px',flexWrap:'wrap'}}>
          <select class="select" value=${cbSel} onChange=${e=>setCbSel(e.target.value)}>
            <option value="">选会话</option>
            ${(cb.sessions||[]).map(s=>html`<option key=${s.name} value=${s.name}>${s.name}</option>`)}
          </select>
        </div>
        <textarea class="input" rows="5"
          style=${{width:'100%',marginTop:'10px',fontFamily:'monospace'}}
          placeholder="Python 代码，例如 import torch; print(torch.cuda.is_available())"
          value=${cbCode} onInput=${e=>setCbCode(e.target.value)}></textarea>
        <button class="btn btn-primary" style=${{marginTop:'10px'}}
          disabled=${busy||!cbSel||!cbCode.trim()}
          onClick=${()=>setConfirm({label:'Colab exec',url:'/api/colab/exec',
            body:{session:cbSel,code:cbCode},
            title:'在会话 '+cbSel+' 执行代码？',
            desc:'代码会在 Colab 运行时里直接执行，请确认无误。'})}>
          <${Ic} n="terminal"/>${busy?'执行中…':'执行代码'}</button>
      </div>`}
    ${cb&&cb.error?html`<div class="alert alert-danger" style=${{marginTop:'10px'}}>${cb.error}</div>`:null}
  </div></div>
  </div>
  ${out?html`<div class="panel"><div class="panel-body">
    <div style=${{display:'flex',alignItems:'center',gap:'9px'}}>
      <div style=${{fontWeight:700,flex:1}}>输出</div>
      <button class="btn btn-sm" onClick=${()=>copyText(out)}><${Ic} n="copy"/>复制</button>
    </div>
    <div class="term-shell" style=${{marginTop:'12px'}}>
      <pre class="term-out" style=${{minHeight:'110px',maxHeight:'380px'}}>${out}</pre>
    </div></div></div>`:null}
  ${legacy&&(legacy.nodes||[]).length?html`<div>
    <div class="section-head"><h2><${Ic} n="cpu"/>旧 GPU 节点<span class="sub">${legacy.nodes.length} 个 · 只读</span></h2></div>
    <div class="grid grid-cards">${legacy.nodes.map((n,i)=>html`
      <${InfoCard} key=${i} icon="cpu" title=${n.label} rows=${[
        '平台 '+(n.platform||'-')+' · '+(n.host||'-'),
        'GPU '+((n.gpu||{}).name||'-'),
        '显存 '+((n.gpu||{}).mem_used_mb??'-')+' / '+((n.gpu||{}).mem_total_mb??'-')+' MB',
        '最后在线 '+(n.last_seen||'-')]}/>`)}</div></div>`:null}
  ${confirm?html`<${Confirm} title=${confirm.title} desc=${confirm.desc}
    confirmText="确认" danger=${true}
    onCancel=${()=>setConfirm(null)} onOk=${act}/>`:null}
  </div>`;
}

function Sandbox(){
  const [d,err,load]=useFetch('/api/sandbox');
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  return html`<div>
  <${PageHead} title="Sandbox" sub=${d.note||'服务器 / 账号只读列表'}
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  <div class="grid grid-cards">${(d.servers||[]).map((v,i)=>html`
    <div class="panel" key=${i}><div class="panel-body">
      <div style=${{display:'flex',gap:'11px',alignItems:'center',marginBottom:'10px'}}>
        <span class="title-ico"><${Ic} n="box"/></span>
        <div style=${{fontWeight:700,fontSize:'13.5px'}}>${v.name}
          ${v.local?html` <${Tag} kind="green">本机<//>`:null}
          ${v.watched?html` <${Tag} kind="blue">巡检中<//>`:null}</div></div>
      <${Kv} k="账号" v=${v.account||'-'}/><${Kv} k="软件" v=${v.sw||'-'}/>
      <${Kv} k="节点" v=${v.node||'-'}/><${Kv} k="地址" v=${v.addr||'-'}/>
      <${Kv} k="CPU" v=${(v.cpu??'-')+'%'}/>
      <${Kv} k="内存 / 磁盘" v=${(v.ram??'-')+' MB / '+(v.disk??'-')+' MB'}/>
      <${Kv} k="SSH" v=${v.ssh?(v.ssh.user+'@'+v.ssh.host+':'+v.ssh.port):'无配置'}/>
    </div></div>`)}</div>
  </div>`;
}

function Cloudflare(){
  const [d,err,load]=useFetch('/api/cloudflare');
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  return html`<div>
  <${PageHead} title="Cloudflare" sub=${(d.note||'隧道与路由只读展示')+' · cloudflared 进程 '+d.cloudflared_procs+' 个'}
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  <div class="section-head"><h2><${PlatLogo} name="Cloudflare" size="sm"/>隧道
    <span class="sub">${(d.tunnels||[]).length} 条</span></h2></div>
  <div class="grid grid-cards">${(d.tunnels||[]).map((t,i)=>html`
    <${InfoCard} key=${i} logo="Cloudflare" title=${t.name}
      rows=${['ID '+t.id,'创建 '+t.created,'连接 '+(t.connections||'无')]}/>`)}</div>
  <div class="section-head"><h2><${Ic} n="link"/>面板路由<span class="sub">${(d.panel_routes||[]).length} 条</span></h2></div>
  <div class="panel"><div class="table-wrap"><table class="tbl">
    <thead><tr><th>域名</th><th>隧道</th><th>服务</th><th></th></tr></thead>
    <tbody>${(d.panel_routes||[]).map((r,i)=>html`<tr key=${i}>
      <td class="num" style=${{fontWeight:600}}>${r.hostname}</td><td>${r.tunnel}</td>
      <td class="num">${r.service}</td>
      <td style=${{textAlign:'right'}}><a class="icon-btn" title="打开" target="_blank" rel="noopener"
        href=${'https://'+r.hostname}><${Ic} n="external"/></a></td></tr>`)}</tbody></table></div></div>
  </div>`;
}

function Ops(){
  const [d,setD]=useState(null);const [err,setErr]=useState('');
  const load=useCallback(()=>{Promise.all([api('/api/ops'),api('/api/notify'),api('/api/tools')])
    .then(([o,n,t])=>setD({o,n,t})).catch(e=>{if(e!==0)setErr('加载失败');});},[]);
  useEffect(()=>{load();},[load]);
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  const s=d.o.system||{},n=d.n,t=d.t;
  return html`<div>
  <${PageHead} title="运维" sub="系统状态 · 服务进程 · 通知 · 工具箱"
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  <div class="grid grid-cards">
    <${InfoCard} icon="server" title="本机" rows=${[
      '主机 '+(s.hostname||'-')+' · '+(s.time||'-'),'负载 '+(s.load||[]).join(' / '),
      '容器内存 '+(s.c_mem_cur_mb??'-')+' / '+(s.c_mem_max_mb??'-')+' MB',
      '宿主机内存可用 '+s.mem_avail_mb+' / '+s.mem_total_mb+' MB',
      '磁盘可用 '+s.disk_free_gb+' / '+s.disk_total_gb+' GB']}/>
    <${InfoCard} icon="drive" title="目录占用" rows=${(d.o.dirs||[]).map(x=>x.name+'  '+x.size)}/>
    <${InfoCard} icon="bell" title="通知" rows=${[
      'Gotify '+(n.gotify.enabled?'开':'关')+' · '+(n.gotify.running?'运行中':'未运行')+' '+(n.gotify.url||''),
      'token '+(n.gotify.token_set?'已设置':'未设置')+' · 优先级 '+(n.gotify.priority??'-'),
      'EdgeOne '+(n.edgeone.enabled?'开':'关')+' · 密钥 '+(n.edgeone.secret_set?'已设置':'未设置')]}/>
    <${InfoCard} icon="tools" title="工具箱" rows=${[
      'Supabase '+(t.supabase_url_set?'已设置':'未设置'),
      'MCP 端口 '+(t.mcp.port??'-')+' '+(t.mcp.public_url||'')+' token '+(t.mcp.token_set?'已设置':'未设置'),
      '已接入: '+(t.integrations||[]).join(', '),t.note]}/>
  </div>
  <div class="section-head"><h2><${Ic} n="activity"/>服务<span class="sub">${(d.o.services||[]).length} 个</span></h2></div>
  <div class="grid grid-cards">${(d.o.services||[]).map(x=>html`
    <div class="panel" key=${x.name}><div class="panel-body">
      <div style=${{display:'flex',alignItems:'center',gap:'8px',marginBottom:'8px'}}>
        <span class=${'dot'+(x.running?'':' bad')}></span>
        <span style=${{fontWeight:700,fontSize:'13.5px',flex:1}}>${x.name}</span>
        ${statusTag(x.running?'运行中':'未运行')}</div>
      <div class="muted" style=${{lineHeight:1.7}}>${x.running?(x.procs||[]).map(pr=>
        'PID '+pr.pid+' · 运行 '+(pr.uptime_s/3600).toFixed(1)+' 小时 · CPU '+pr.cpu+'% · 内存 '+pr.mem+'%').join('；'):'进程未运行'}</div>
    </div></div>`)}</div>
  </div>`;
}

function Security(){
  const [d,err,load]=useFetch('/api/security');
  const [oldPw,setOldPw]=useState('');const [newPw,setNewPw]=useState('');const [msg,setMsg]=useState(null);
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  const change=async()=>{if(newPw.length<8){setMsg({ok:false,text:'新密码至少 8 位'});return;}
    const r=await apiSend('/api/security/password','POST',{old:oldPw,new:newPw});
    setMsg({ok:!!r.ok,text:r.ok?r.detail:(r.error||'失败')});
    if(r.ok){setOldPw('');setNewPw('');toast('密码已修改');}};
  return html`<div>
  <${PageHead} title="安全" sub="账号 · OAuth 登录 · 修改密码"/>
  <div class="grid grid-cards">
    <${InfoCard} icon="shield" title="账号" rows=${['用户 '+d.user,
      '密码 '+(d.password_set?'已设置':'未设置'),
      'TOTP '+(d.totp_set?'已设置（旧配置，登录校验未接入）':'未设置'),
      '会话 8 小时 · 失败 5 次锁定 5 分钟']}/>
    ${Object.values(d.oauth||{}).map(o=>html`
      <${InfoCard} key=${o.label} logo=${o.label} title=${o.label+' 登录'} rows=${[
        '状态 '+(o.active?'可用':(o.configured?'已配置但未启用/名单为空':'未配置')),
        '开关 '+(o.enabled?'开':'关')+' · 允许名单 '+o.allowed_count+' 个','回调 '+o.callback]}/>`) }
  </div>
  <div class="section-head"><h2><${Ic} n="lock"/>修改密码</h2></div>
  <div class="panel" style=${{maxWidth:'640px'}}><div class="panel-body">
    ${msg?html`<div class=${'alert '+(msg.ok?'alert-ok':'alert-danger')}>
      <${Ic} n=${msg.ok?'check':'alert'}/><span>${msg.text}</span></div>`:null}
    <div class="form-group"><label>旧密码</label>
      <input type="password" autoComplete="current-password" value=${oldPw}
        onInput=${e=>setOldPw(e.target.value)}/></div>
    <div class="form-group"><label>新密码</label>
      <input type="password" autoComplete="new-password" value=${newPw}
        class=${newPw&&newPw.length<8?'invalid':''}
        onInput=${e=>setNewPw(e.target.value)}/>
      ${newPw&&newPw.length<8?html`<div class="field-err">新密码至少 8 位</div>`
        :html`<div class="form-hint">至少 8 位，修改后旧配置自动备份</div>`}</div>
    <button class="btn btn-primary" onClick=${change}><${Ic} n="shield"/>修改密码</button>
  </div></div>
  </div>`;
}

function Legacy(){
  const [d,err,load]=useFetch('/api/legacy-data');
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  const yn=b=>b?'已设置':'未设置';
  const rows=[
   ['settings','面板配置',['用户 '+d.panel_config.user+' · TOTP '+yn(d.panel_config.totp_set),
     'Google '+(d.panel_config.google_enabled?'开':'关')+' · GitHub '+(d.panel_config.github_enabled?'开':'关')+' · Gitee '+(d.panel_config.gitee_enabled?'开':'关')]],
   ['users','旧面板账号凭据（pterodactyl）',(d.pterodactyl_accounts||[]).map(a=>
     a.ref+'（'+a.username+' @ '+a.host+':'+(a.port??'')+'，密码'+yn(a.password_set)+'）')],
   ['bell','通知',['Gotify '+(d.notify.gotify_enabled?'开':'关')+' '+d.notify.gotify_url+' token '+yn(d.notify.gotify_token_set),
     'EdgeOne 密钥 '+yn(d.notify.edgeone_secret_set)]],
   ['terminal','SSH 主机',(d.ssh_hosts||[]).map(h=>h.id+' '+h.user+'@'+h.host+':'+h.port+' 密码'+yn(h.password_set))],
   ['cpu','GPU',['当前 '+(d.gpu.active||'-')+' · 节点 '+((d.gpu.nodes||[]).join(', ')||'无')]],
   ['tools','工具 / MCP',['Supabase '+yn(d.tools.supabase_url_set),
     'MCP 端口 '+(d.mcp.port??'-')+' '+d.mcp.public_url+' token '+yn(d.mcp.token_set)]],
   ['activity','巡检监控服务器',[(d.watch_servers||[]).join(', ')||'无']],
   ['boxes','总览数据',['账号 '+d.inventory.accounts+' 个 · 服务器 '+d.inventory.servers+' 台（总览页）']],
   ['archive','平台资源库 / 日志',['platforms.json 与 logs.db 已在对应页正常读取']]];
  return html`<div>
  <${PageHead} title="旧数据" sub="旧面板 .panel 数据已适配到新面板，只读展示，密钥只显示是否已设置"/>
  <div class="grid grid-cards">${rows.map(([icon,k,v])=>html`
    <${InfoCard} key=${k} icon=${icon} title=${k} rows=${v.length?v:['无']}/>`)}</div>
  </div>`;
}
/* ---------------- AI Agent ---------------- */
function Agent(){
  const [st,setSt]=useState(null);const [msgs,setMsgs]=useState([]);
  const [input,setInput]=useState('');const [model,setModel]=useState('free-agent');
  const [mode,setMode]=useState('chat');const [busy,setBusy]=useState(false);
  const [termOpen,setTermOpen]=useState(false);
  const [termLog,setTermLog]=useState('$ 隐藏式终端：执行任务的命令日志显示在这里');
  const chatRef=useRef(null);
  useEffect(()=>{api('/api/agent/status').then(d=>{setSt(d);setModel(d.model||'free-agent');
    setMsgs((d.history||[]).map(h=>({role:h.role,content:h.content,model:h.model,mode:h.mode})));})
    .catch(e=>{if(e!==0)setTermLog('$ 状态加载失败');});},[]);
  useEffect(()=>{if(chatRef.current)chatRef.current.scrollTop=chatRef.current.scrollHeight;},[msgs,busy]);
  const send=async()=>{const v=input.trim();if(!v||busy)return;
    setInput('');setBusy(true);
    setMsgs(m=>[...m,{role:'user',content:v,model,mode}]);
    try{const r=await apiSend('/api/agent/chat','POST',{message:v,model,mode});
      setMsgs(m=>[...m,{role:'assistant',content:r.reply||r.error||'(无返回)',model:r.model,mode:r.mode}]);
      if(r.log)setTermLog(t=>t+'\n'+r.log);
      if(mode==='task')setTermOpen(true);
    }catch(e){if(e!==0)setMsgs(m=>[...m,{role:'assistant',content:'请求失败，请重试'}]);}
    setBusy(false);};
  const models=(st&&st.models)||[{id:'free-agent',label:'free-agent（免费网关）'}];
  const cx=(st&&st.clixad)||{},dsh=(st&&st.dsh)||{};
  return html`<div>
  <${PageHead} title="AI Agent" sub="轻量聊天 + 执行任务；与 dsh-edge 共用同一免费网关"/>
  <div class="grid agent-top-grid">
    <${Panel} icon="bot" title="AI Agent" extra=${html`<${Tag} kind="green">免费网关<//>`}>
      <div class="muted" style=${{lineHeight:1.7}}>聊天走自建免费网关（free-agent / free-fast）；
        执行任务走 Clixad CLI headless 只读工具（不会改文件）。Clixad 免费额度只在交互式带广告行
        或网页聊天可用，今日用完时任务模式会提示 Out of credits，可切回免费网关或等次日重置。</div>
      <div class="small num" style=${{marginTop:'9px'}}>Clixad ${cx.version||''} ${cx.whoami||''} ${cx.balance||''}</div>
    <//>
    <${Panel} icon="zap" iconKind="info" title="dsh-edge"
      extra=${dsh.ok?html`<span class="pill"><span class="pill-dot"></span>在线</span>`
        :html`<${Tag} kind="amber">状态未知<//>`}>
      <div class="muted" style=${{lineHeight:1.7}}>${dsh.note||'与面板共用同一免费网关'}。
        两套系统共同使用：面板里轻量聊天/执行任务，dsh-edge 里完整 DeepSeek Harness。</div>
      <a class="btn btn-sm" style=${{marginTop:'12px'}} target="_blank" rel="noopener"
        href="https://dsh.example.com"><${Ic} n="external"/>打开 dsh-edge</a>
    <//>
  </div>
  <div class="panel"><div class="panel-body">
    <div class="toolbar" style=${{marginBottom:'14px'}}>
      <select class="select" value=${model} onChange=${e=>setModel(e.target.value)}>
        ${models.map(m=>html`<option key=${m.id} value=${m.id}>${m.label}</option>`)}</select>
      <div class="seg">
        <button class=${mode==='chat'?'on':''} onClick=${()=>setMode('chat')}>只聊天</button>
        <button class=${mode==='task'?'on':''} onClick=${()=>setMode('task')}>执行任务</button></div>
      <span class="muted">${mode==='task'?'任务模式：Clixad 只读工具执行，日志进下方终端':'聊天模式：免费网关直接回答'}</span>
    </div>
    <div class="chat-box" ref=${chatRef}>
      ${msgs.length===0?html`<${Empty} icon="bot" title="还没有消息" sub="选好模型，输入问题或任务开始"/>`:null}
      ${msgs.map((m,i)=>html`<div key=${i} class=${'chat-msg '+(m.role==='user'?'me':'ai')}>
        <span class="chat-av">${m.role==='user'?'我':'AI'}</span>
        <div class="chat-bubble">
          <div class="chat-meta">${m.role==='user'?'我':'AI'}${m.model?' · '+m.model:''}${m.mode==='task'?' · 任务':''}</div>
          <div class="chat-text">${m.content}</div></div></div>`)}
      ${busy?html`<div class="chat-msg ai"><span class="chat-av">AI</span>
        <div class="chat-bubble"><span class="typing"><i></i><i></i><i></i></span></div></div>`:null}
    </div>
    <div style=${{display:'flex',gap:'9px',marginTop:'14px',alignItems:'flex-end'}}>
      <textarea class="input" rows="2" style=${{flex:1}}
        placeholder=${mode==='task'?'输入要执行的任务，例如：看看当前目录有哪些文件':'输入消息，Enter 发送，Shift+Enter 换行'}
        value=${input} onInput=${e=>setInput(e.target.value)}
        onKeyDown=${e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();}}}></textarea>
      <button class="btn btn-primary" style=${{height:'40px'}} disabled=${busy||!input.trim()} onClick=${send}>
        <${Ic} n="send"/>${busy?'思考中':'发送'}</button>
    </div>
  </div></div>
  <div class=${'term-drawer'+(termOpen?' open':'')}>
    <button class="term-drawer-head" onClick=${()=>setTermOpen(!termOpen)}>
      <${Ic} n="terminal"/><span style=${{flex:1}}>隐藏式终端（命令日志）</span>
      <${Ic} n="chev-r" cls="chev"/></button>
    <div class="term-drawer-body"><div class="term-shell">
      <pre class="term-out" style=${{minHeight:'140px',maxHeight:'340px'}}>${termLog}</pre>
    </div></div>
  </div>
  </div>`;
}

/* ---------------- OpenHands ---------------- */
function OpenHands(){
  const [st,setSt]=useState(null);const [task,setTask]=useState('');
  const [workdir,setWorkdir]=useState('openhands-workspace');
  const [busy,setBusy]=useState(false);const [out,setOut]=useState('');
  const [confirm,setConfirm]=useState(false);
  const load=()=>api('/api/openhands/status').then(d=>{setSt(d);
    if(d.default_workdir)setWorkdir(d.default_workdir);}).catch(()=>{});
  useEffect(load,[]);
  const run=async()=>{setConfirm(false);if(!task.trim()||busy)return;
    setBusy(true);setOut('$ openhands --headless --json（工作目录 ~/'+workdir+'）执行中…');
    try{const r=await apiSend('/api/openhands/run','POST',
      {task:task.trim(),workdir,confirm:true});
      setOut((r.ok?'完成':'未完成')+(r.seconds!=null?' · '+r.seconds+' 秒':'')
        +(r.error?'\n'+r.error:'')+'\n'+(r.output||''));
      load();
    }catch(e){if(e!==0)setOut('请求失败，请重试');}
    setBusy(false);};
  const hist=(st&&st.history)||[];
  return html`<div>
  <${PageHead} title="OpenHands" sub="优先用平台免费沙盒（Cloud），不耗自有免费网关"/>
  <div class="panel" style=${{borderColor:'var(--green,#22a06b)'}}><div class="panel-body">
    <div style=${{display:'flex',alignItems:'center',gap:'12px',flexWrap:'wrap'}}>
      <div style=${{flex:'1 1 320px'}}>
        <div style=${{fontWeight:800,fontSize:'17px'}}>OpenHands Cloud 免费沙盒</div>
        <div class="muted" style=${{lineHeight:1.7,marginTop:'6px'}}>
          GitHub 登录（github-user 已验证），默认模型
          openhands/deepseek-v4.1-flash (free)，余额 $0 也能用平台免费沙盒，
          不消耗自有免费 LLM 网关。不要把网关 key 填进 Cloud，也不要充值。</div>
      </div>
      <a class="btn btn-primary" target="_blank" rel="noopener"
        href="https://app.all-hands.dev">
        <${Ic} n="external"/>打开 OpenHands Cloud</a>
    </div>
  </div></div>
  <div class="small muted" style=${{margin:'14px 2px 8px',fontWeight:700}}>
    次要：本地 CLI（会用自有免费网关，默认不自动运行，手动确认才执行）</div>
  <div class="grid agent-top-grid">
    <${Panel} icon="bot" title="本地 OpenHands CLI（次要）"
      extra=${st&&st.installed?html`<span class="pill"><span class="pill-dot"></span>已安装</span>`
        :html`<${Tag} kind="amber">未安装<//>`}>
      <div class="muted" style=${{lineHeight:1.7}}>${st?st.version||'':'加载中…'}</div>
      <div class="small num" style=${{marginTop:'9px'}}>模型 ${st?st.model:''} · ${st?st.base_url:''}
        · 网关 key ${st?(st.key_set?'已设置':'未设置'):''}</div>
    <//>
    <${Panel} icon="alert" iconKind="warn" title="执行前注意">
      <div class="muted" style=${{lineHeight:1.7}}>headless 模式会自动批准智能体的操作，
        可能创建、修改或删除工作目录里的文件。默认用专用目录 openhands-workspace，
        重要目录请先备份。单次最长运行 600 秒。</div>
    <//>
  </div>
  <div class="panel"><div class="panel-body">
    <div class="toolbar" style=${{marginBottom:'14px'}}>
      <label class="small">工作目录</label>
      <select class="select" value=${workdir} onChange=${e=>setWorkdir(e.target.value)}>
        ${((st&&st.workdirs)||['openhands-workspace']).map(d=>
          html`<option key=${d} value=${d}>~/${d}</option>`)}</select>
      <span class="muted">只限 home 内目录</span>
    </div>
    <textarea class="input" rows="3" style=${{width:'100%'}}
      placeholder="本地 CLI 任务（会用自有网关）：例如在当前目录创建 hello.txt"
      value=${task} onInput=${e=>setTask(e.target.value)}></textarea>
    <div style=${{display:'flex',gap:'9px',marginTop:'12px'}}>
      <button class="btn btn-primary" disabled=${busy||!task.trim()}
        onClick=${()=>setConfirm(true)}>
        <${Ic} n="play"/>${busy?'执行中…':'执行任务'}</button>
      ${out?html`<button class="btn" onClick=${()=>copyText(out)}>
        <${Ic} n="copy"/>复制输出</button>`:null}
    </div>
    ${out?html`<div class="term-shell" style=${{marginTop:'14px'}}>
      <pre class="term-out" style=${{minHeight:'160px',maxHeight:'420px'}}>${out}</pre>
    </div>`:null}
  </div></div>
  ${hist.length?html`<div class="panel"><div class="panel-body">
    <div style=${{fontWeight:700,marginBottom:'10px'}}>最近执行</div>
    ${hist.slice().reverse().map((h,i)=>html`<div key=${i} class="small"
      style=${{padding:'7px 0',borderTop:i?'1px solid var(--border)':'none'}}>
      <${Tag} kind=${h.ok?'green':'amber'}>${h.ok?'完成':'未完成'}<//>
      <span class="num"> ${new Date((h.ts||0)*1000).toLocaleString()} · ~/${h.workdir}
        ${h.seconds!=null?' · '+h.seconds+' 秒':''}</span>
      <div style=${{marginTop:'3px'}}>${h.task}</div></div>`)}
  </div></div>`:null}
  ${confirm?html`<${Confirm} title="确认执行 OpenHands 任务？"
    desc=${'智能体将在 ~/'+workdir+' 里自动批准并执行，可能修改文件。确认任务无误再执行。'}
    confirmText="确认执行" danger=${true}
    onCancel=${()=>setConfirm(false)} onOk=${run}/>`:null}
  </div>`;
}


/* ---------------- Instabox ---------------- */
function Instabox(){
  const [st,setSt]=useState(null);const [err,setErr]=useState('');
  const [sel,setSel]=useState('github:box-c627cc');const [cmd,setCmd]=useState('whoami');
  const [busy,setBusy]=useState(false);const [out,setOut]=useState('');
  const [confirm,setConfirm]=useState(null);
  const load=()=>{setErr('');api('/api/instabox/status').then(setSt)
    .catch(e=>{if(e!==0)setErr('加载失败，请刷新重试');});};
  useEffect(load,[]);
  const accounts=(st&&st.accounts)||[];
  const options=[];accounts.forEach(a=>(a.boxes||[]).forEach(b=>
    options.push({v:a.id+':'+b.name,label:a.provider+' · '+b.name+'（'+b.state+'）'})));
  const power=async()=>{const c=confirm;setConfirm(null);if(!c||busy)return;
    setBusy(true);
    try{const r=await apiSend('/api/instabox/power','POST',
      {account:c.account,box:c.box,action:c.action,confirm:true});
      if(r.ok){toast(c.box+' 已'+(c.action==='resume'?'恢复':'暂停'));load();}
      else toast(r.error||'操作失败','danger');
    }catch(e){if(e!==0)toast('请求失败','danger');}
    setBusy(false);};
  const exec=async()=>{if(busy||!cmd.trim())return;
    const i=sel.indexOf(':');const account=sel.slice(0,i),box=sel.slice(i+1);
    setBusy(true);setOut('$ '+cmd+'  执行中…');
    try{const r=await apiSend('/api/instabox/exec','POST',
      {account,box,cmd:cmd.trim()});
      setOut(r.error?('错误：'+r.error):
        ('$ '+r.cmd+'\n'+(r.output||'')+'\n[退出码 '+r.rc+']'));
    }catch(e){if(e!==0)setOut('请求失败，请重试');}
    setBusy(false);};
  return html`<div>
  <${PageHead} title="Instabox" sub="两个账号的云沙盒：Google 与 GitHub 各自独立"
    extra=${html`<button class="btn btn-sm" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  ${err?html`<${ErrBox} msg=${err} retry=${load}/>`:null}
  ${!st&&!err?html`<${Loading}/>`:null}
  <div class="grid" style=${{gridTemplateColumns:'repeat(auto-fit,minmax(min(340px,100%),1fr))'}}>
  ${accounts.map(a=>html`<div class="panel" key=${a.id}><div class="panel-body">
    <div style=${{display:'flex',alignItems:'center',gap:'10px',marginBottom:'10px'}}>
      <img src=${'/static/icons/'+a.id+'.svg'} alt=${a.provider}
        style=${{width:'26px',height:'26px'}}/>
      <div style=${{flex:1}}><div style=${{fontWeight:700}}>${a.provider} 账号</div>
        <div class="small muted">${a.login}</div></div>
      ${a.key_set?html`<${Tag} kind="green">key 已设置<//>`
        :html`<${Tag} kind="amber">key 未设置<//>`}
    </div>
    ${a.error?html`<div class="alert alert-danger">${a.error}</div>`:null}
    ${(a.boxes||[]).length===0&&!a.error?html`<div class="muted">没有 box</div>`:null}
    ${(a.boxes||[]).map(b=>html`<div key=${b.id||b.name}
      style=${{borderTop:'1px solid var(--border)',padding:'10px 0'}}>
      <div style=${{display:'flex',alignItems:'center',gap:'8px',flexWrap:'wrap'}}>
        <b>${b.name}</b>
        ${b.state==='running'?html`<span class="pill"><span class="pill-dot"></span>running</span>`
          :html`<${Tag} kind="amber">${b.state||'未知'}<//>`}
        <span style=${{flex:1}}></span>
        ${b.state==='suspended'?html`<button class="btn btn-sm" disabled=${busy}
          onClick=${()=>setConfirm({account:a.id,box:b.name,action:'resume'})}>
          <${Ic} n="play"/>恢复</button>`:null}
        ${b.state==='running'?html`<button class="btn btn-sm" disabled=${busy}
          onClick=${()=>setConfirm({account:a.id,box:b.name,action:'suspend'})}>
          <${Ic} n="stop"/>暂停</button>`:null}
      </div>
      <div class="small muted" style=${{marginTop:'6px',lineHeight:1.7}}>
        ${b.vcpus||'-'} vCPU · ${b.mem_mib?Math.round(b.mem_mib/1024)+' GB 内存':'-'}
        · 磁盘 ${b.disk_gib||'-'} GB${b.root_disk_gib?' + 系统 '+b.root_disk_gib+' GB':''}
        ${b.template?' · 模板 '+b.template:''}</div>
    </div>`)}
  </div></div>`)}
  </div>
  <div class="panel"><div class="panel-body">
    <div style=${{fontWeight:700,marginBottom:'6px'}}>exec 命令小窗</div>
    <div class="small muted" style=${{marginBottom:'12px'}}>
      只读白名单（同命令窗口）：ps / df / free / uptime / whoami / date /
      hostname / ss / ls [home 内路径]，无管道/重定向。box 未运行时会报错，
      先点上方「恢复」。终端与文件管理下拉里也能选这两个 box
      （文件页仅浏览列表）。</div>
    <div class="toolbar" style=${{display:'flex',gap:'9px',flexWrap:'wrap'}}>
      <select class="select" value=${sel} onChange=${e=>setSel(e.target.value)}>
        ${options.map(o=>html`<option key=${o.v} value=${o.v}>${o.label}</option>`)}
      </select>
      <input class="input" style=${{flex:'1 1 220px'}} value=${cmd}
        placeholder="例如 whoami / ls / df"
        onInput=${e=>setCmd(e.target.value)}
        onKeyDown=${e=>{if(e.key==='Enter')exec();}}/>
      <button class="btn btn-primary" disabled=${busy||!cmd.trim()} onClick=${exec}>
        <${Ic} n="terminal"/>${busy?'执行中…':'执行'}</button>
      ${out?html`<button class="btn" onClick=${()=>copyText(out)}>
        <${Ic} n="copy"/>复制输出</button>`:null}
    </div>
    ${out?html`<div class="term-shell" style=${{marginTop:'14px'}}>
      <pre class="term-out" style=${{minHeight:'120px',maxHeight:'360px'}}>${out}</pre>
    </div>`:null}
  </div></div>
  ${confirm?html`<${Confirm}
    title=${(confirm.action==='resume'?'恢复':'暂停')+' box '+confirm.box+'？'}
    desc=${confirm.action==='resume'
      ?'恢复后 box 继续运行（进程保留），免费额度计时重新开始。'
      :'暂停后进程保留但不运行，下次恢复继续。'}
    confirmText=${confirm.action==='resume'?'确认恢复':'确认暂停'}
    danger=${confirm.action==='suspend'}
    onCancel=${()=>setConfirm(null)} onOk=${power}/>`:null}
  </div>`;
}

/* ---------------- Tailscale ---------------- */
function fmtSeen(s){if(!s)return '-';
  const t=new Date(s);if(isNaN(t))return s;
  const diff=(Date.now()-t.getTime())/1000;
  const when=t.toLocaleString('zh-CN',{hour12:false});
  if(diff<3600)return Math.max(1,Math.round(diff/60))+' 分钟前';
  if(diff<86400)return (diff/3600).toFixed(1)+' 小时前';
  return Math.round(diff/86400)+' 天前 · '+when;}
function Tailscale(){
  const [d,err,load]=useFetch('/api/tailscale/status');
  const [pinging,setPinging]=useState('');const [results,setResults]=useState({});
  const [q,setQ]=useState('');const [onlyOn,setOnlyOn]=useState(false);
  const ping=async ip=>{if(pinging)return;setPinging(ip);
    try{const r=await apiSend('/api/tailscale/ping','POST',{ip});
      setResults(m=>({...m,[ip]:r}));}
    catch(e){if(e!==0)setResults(m=>({...m,[ip]:{ok:false,output:'请求失败，请重试'}}));}
    setPinging('');};
  if(err)return html`<${ErrBox} msg=${err} retry=${load}/>`; if(!d)return html`<${Loading}/>`;
  if(d.ok===false)return html`<div>
    <${PageHead} title="Tailscale" sub="节点状态只读展示"/>
    <div class="panel"><div class="panel-body">
      <div style=${{display:'flex',gap:'12px',alignItems:'center',marginBottom:'14px'}}>
        <${PlatLogo} name="Tailscale" size="lg"/>
        <div><div style=${{fontWeight:700,fontSize:'15px'}}>Tailscale</div>
        <div class="small">读取失败</div></div></div>
      <div class="alert alert-warn"><${Ic} n="alert"/><span>${d.error||'读取失败'}</span></div>
      <button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>
    </div></div></div>`;
  const s=d.self||{};
  let nodes=(d.nodes||[]).filter(n=>(!onlyOn||n.online)
    &&(!q.trim()||JSON.stringify(n).toLowerCase().includes(q.trim().toLowerCase())));
  return html`<div>
  <${PageHead} title="Tailscale" sub="全部节点在线状态，只读展示不改配置；ping 只能测列表里的节点"
    actions=${html`<button class="btn" onClick=${load}><${Ic} n="refresh"/>刷新</button>`}/>
  <div class="grid grid-3" style=${{marginBottom:'16px'}}>
    <div class="panel"><div class="panel-body">
      <div style=${{display:'flex',gap:'12px',alignItems:'center',marginBottom:'12px'}}>
        <${PlatLogo} name="Tailscale" size="lg"/>
        <div style=${{flex:1,minWidth:0}}>
          <div style=${{fontWeight:750,fontSize:'16px'}}>${s.name||'-'}</div>
          <div class="small">本机节点</div></div>
        ${s.online?html`<span class="pill"><span class="pill-dot"></span>在线</span>`
          :html`<${Tag} kind="amber">离线<//>`}</div>
      <${Kv} k="Tailscale IP" v=${s.ip||'-'}/><${Kv} k="域名" v=${s.dns||'-'}/>
      <${Kv} k="系统" v=${s.os||'-'}/><${Kv} k="状态" v=${d.backend_state||'-'}/>
      <${Kv} k="版本" v=${d.version||'-'}/>
    </div></div>
    <${Panel} icon="activity" title="节点统计">
      <div class="big-stat"><b>${d.online}</b><small>/ ${d.total} 在线</small>
        <span class="ratio">${pct(d.online,d.total)}%</span></div>
      <div class="res-list"><div class="res-row"><span class="res-name">在线</span>
        <span class="res-track"><span class="res-fill" style=${{'--w':pct(d.online,d.total)+'%'}}></span></span>
        <span class="res-val">${d.online}/${d.total}</span></div></div>
      <div class="muted" style=${{marginTop:'11px'}}>离线 ${(d.total||0)-(d.online||0)} 台。</div>
      ${(d.health||[]).length?html`<div class="alert alert-warn" style=${{margin:'12px 0 0'}}>
        <${Ic} n="alert"/><span>${d.health.join('；')}</span></div>`:null}
    <//>
  </div>
  <div class="panel">
    <div class="panel-head" style=${{flexWrap:'wrap',gap:'10px'}}>
      <div class="panel-title"><span class="title-ico"><${Ic} n="link"/></span>全部节点
        <span class="tag">${nodes.length}</span></div>
      <div style=${{display:'flex',gap:'8px',alignItems:'center'}}>
        <div class="search-wrap" style=${{minWidth:'150px',maxWidth:'220px'}}><${Ic} n="search"/>
          <input class="input" style=${{height:'30px'}} placeholder="搜索节点 / IP"
            value=${q} onInput=${e=>setQ(e.target.value)}/></div>
        <div class="seg"><button class=${!onlyOn?'on':''} onClick=${()=>setOnlyOn(false)}>全部</button>
          <button class=${onlyOn?'on':''} onClick=${()=>setOnlyOn(true)}>仅在线</button></div>
      </div></div>
    ${nodes.length?html`<div class="table-wrap"><table class="tbl">
      <thead><tr><th>状态</th><th>名称</th><th>IP</th><th>系统</th><th>最后在线</th>
        <th style=${{textAlign:'right'}}>操作</th></tr></thead>
      <tbody>${nodes.map(n=>html`<tr key=${n.ip||n.name}>
        <td><span class=${'dot'+(n.online?'':' bad')}></span>${n.online?'在线':'离线'}</td>
        <td><b>${n.name||'-'}</b>${n.self?html` <${Tag} kind="green">本机<//>`:null}
          ${n.exit_node?html` <${Tag} kind="blue">出口节点<//>`:null}
          <div class="small num">${n.dns||''}</div></td>
        <td class="num">${n.ip||'-'}</td><td>${n.os||'-'}</td>
        <td>${n.online?'现在':fmtSeen(n.last_seen)}</td>
        <td style=${{textAlign:'right'}}><button class="btn btn-sm"
          disabled=${pinging===n.ip||!n.ip} onClick=${()=>ping(n.ip)}>
          ${pinging===n.ip?'ping 中…':'ping'}</button></td></tr>
        ${results[n.ip]?html`<tr key=${n.ip+'-r'}><td colspan="6">
          <pre class="num" style=${{margin:0,fontSize:'11.5px',whiteSpace:'pre-wrap',wordBreak:'break-all',
            color:results[n.ip].ok?'var(--brand-ink)':'var(--danger)'}}>
            ${(results[n.ip].ok?'通：':'不通：')+(results[n.ip].output||results[n.ip].error||'无结果')}</pre>
        </td></tr>`:null}`)}
      </tbody></table></div>`
    :html`<${Empty} icon="link" title="没有匹配的节点"/>`}
  </div>
  </div>`;
}


/* ---------------- MCP ---------------- */
const MCP_DANGER=/power|delete|write|move|restart|action|exec|send/i;
function mcpSchema(tool){
  let sc=tool&&tool.inputSchema;
  if(typeof sc==='string'){try{sc=JSON.parse(sc);}catch(e){sc=null;}}
  return (sc&&typeof sc==='object')?sc:{type:'object',properties:{}};
}
function mcpDefaults(tool){
  const props=mcpSchema(tool).properties||{};const out={};
  Object.entries(props).forEach(([k,v])=>{
    if(v&&v.default!==undefined)out[k]=typeof v.default==='object'
      ?JSON.stringify(v.default,null,2):v.default;
    else if(v&&v.type==='boolean')out[k]=false;
    else out[k]='';});
  return out;
}
function Mcp(){
  const [status,setStatus]=useState(null);const [tools,setTools]=useState(null);
  const [err,setErr]=useState('');const [loading,setLoading]=useState(true);
  const [q,setQ]=useState('');const [sel,setSel]=useState('');
  const [args,setArgs]=useState({});const [result,setResult]=useState(null);
  const [callErr,setCallErr]=useState('');const [calling,setCalling]=useState(false);
  const [confirmCall,setConfirmCall]=useState(false);
  const load=useCallback(()=>{setLoading(true);setErr('');
    Promise.allSettled([api('/api/mcp/status'),api('/api/mcp/tools')]).then(([a,b])=>{
      if(a.status==='fulfilled')setStatus(a.value);
      if(b.status==='fulfilled'){const list=(b.value&&b.value.tools)||[];
        setTools(list);
        setSel(cur=>{const keep=list.find(t=>t.name===cur);
          const first=keep||list[0];
          if(first&&first.name!==cur)setArgs(mcpDefaults(first));
          return first?first.name:'';});
        if(b.value&&b.value.ok===false)setErr(b.value.error||'工具清单读取失败');}
      else setErr('MCP 接口加载失败，请重试');
      setLoading(false);});
  },[]);
  useEffect(()=>{load();},[load]);
  const tool=(tools||[]).find(t=>t.name===sel)||null;
  const schema=tool?mcpSchema(tool):{properties:{}};
  const props=Object.entries(schema.properties||{});
  const required=new Set(schema.required||[]);
  const danger=!!tool&&MCP_DANGER.test(tool.name);
  const pick=name=>{setSel(name);setResult(null);setCallErr('');
    const t=(tools||[]).find(x=>x.name===name);setArgs(t?mcpDefaults(t):{});};
  const buildArgs=()=>{const out={};
    for(const [k,v] of props){const raw=args[k];const type=(v&&v.type)||'string';
      const empty=raw===''||raw==null;
      if(empty){if(required.has(k))throw new Error('参数 '+k+' 必填');continue;}
      if(type==='number'||type==='integer'){const n=Number(raw);
        if(isNaN(n))throw new Error('参数 '+k+' 必须是数字');
        out[k]=type==='integer'?Math.trunc(n):n;}
      else if(type==='boolean')out[k]=!!raw;
      else if(type==='string')out[k]=String(raw);
      else{try{out[k]=JSON.parse(raw);}
        catch(e){throw new Error('参数 '+k+' 不是合法 JSON');}}}
    return out;};
  const doCall=async()=>{setConfirmCall(false);if(!tool||calling)return;
    let built;try{built=buildArgs();}
    catch(e){setCallErr(e.message);toast(e.message,'warn');return;}
    setCalling(true);setCallErr('');setResult(null);
    try{const r=await apiSend('/api/mcp/call','POST',
        {tool:tool.name,args:built,confirm:danger});
      setResult(r);
      if(r&&r.ok===false)setCallErr(r.error||'调用失败');
      else toast('调用完成：'+tool.name);
    }catch(e){if(e!==0)setCallErr('调用请求失败，请重试');}
    setCalling(false);};
  const filtered=(tools||[]).filter(t=>!q.trim()
    ||(t.name+' '+(t.description||'')).toLowerCase().includes(q.trim().toLowerCase()));
  const healthText=status?(typeof status.health==='string'?status.health
    :status.health?JSON.stringify(status.health,null,2):''):'';
  return html`<div>
  <${PageHead} title="MCP" sub="MCP 服务状态 · 工具清单 · 调用测试（危险工具需确认）"
    actions=${html`<button class="btn" disabled=${loading} onClick=${load}>
      <${Ic} n="refresh" cls=${loading?'spin':''}/>刷新</button>`}/>
  ${loading&&!status&&!tools?html`<${Loading}/>`
  :html`<div class="mcp-layout">
    <div>
      <${Panel} icon="plug" title="服务状态"
        extra=${status?(status.ok?html`<span class="pill"><span class="pill-dot"></span>正常</span>`
          :html`<${Tag} kind="red">异常<//>`)
          :html`<${Tag} kind="amber">未知<//>`}>
        ${status?html`<div class="mcp-status-rows">
          <${Kv} k="状态" v=${status.ok?'ok':'异常'}/>
          <div class="kv"><span class="k">地址</span><span class="v">${status.url||'-'}
            ${status.url?html` <button class="copy-btn" title="复制地址"
              onClick=${()=>copyText(status.url)}><${Ic} n="copy"/></button>`:null}</span></div>
          <${Kv} k="本地地址" v=${status.local||'-'}/>
          ${status.error?html`<div class="alert alert-danger" style=${{margin:'11px 0 0'}}>
            <${Ic} n="alert"/><span>${status.error}</span></div>`:null}
          ${healthText?html`<div class="mcp-health">${healthText}</div>`:null}
        </div>`
        :html`<div class="alert alert-warn" style=${{margin:0}}><${Ic} n="alert"/>
            <span>状态读取失败，点右上刷新重试。</span></div>`}
      <//>
      <div class="section-head"><h2><${Ic} n="tools"/>工具清单
        <span class="sub">${tools?tools.length+' 个':'加载中'}</span></h2></div>
      <div class="toolbar">
        <div class="search-wrap"><${Ic} n="search"/>
          <input class="input" placeholder="搜索工具名 / 描述" value=${q}
            onInput=${e=>setQ(e.target.value)}/></div>
        <span class="muted">显示 ${filtered.length} 个</span>
      </div>
      ${err?html`<div class="alert alert-danger"><${Ic} n="alert"/><span>${err}</span></div>`:null}
      ${tools&&filtered.length===0?html`<div class="panel"><${Empty} icon="plug"
          title=${tools.length?'没有匹配的工具':'暂无工具'}
          sub=${tools.length?'换个关键词试试':'MCP 服务还没有返回工具清单'}/></div>`
      :html`<div class="mcp-tool-list">${filtered.map(t=>{
          const ps=Object.entries(mcpSchema(t).properties||{});
          const req=new Set(mcpSchema(t).required||[]);
          return html`<button type="button" key=${t.name}
            class=${'mcp-tool'+(t.name===sel?' sel':'')} onClick=${()=>pick(t.name)}>
            <span class="mcp-tool-name">${t.name}
              ${MCP_DANGER.test(t.name)?html`<${Tag} kind="amber">危险 · 需确认<//>`:null}</span>
            ${t.description?html`<span class="mcp-tool-desc" style=${{display:'block'}}>${t.description}</span>`:null}
            ${ps.length?html`<span class="param-chips">${ps.map(([k,v])=>html`
              <span class=${'param-chip'+(req.has(k)?' req':'')} key=${k}>
                ${k}:${(v&&v.type)||'any'}${req.has(k)?' *':''}</span>`)}</span>`
            :html`<span class="param-chips"><span class="param-chip">无参数</span></span>`}
          </button>`;})}</div>`}
    </div>
    <div>
      <${Panel} icon="play" iconKind="info" title="调用测试">
        ${!tool?html`<${Empty} icon="plug" title="先选一个工具" sub="从左侧清单点选，或在下面下拉里选"/>`
        :html`<div>
          <div class="form-group"><label>工具</label>
            <select class="select" style=${{width:'100%',height:'38px'}} value=${sel}
              onChange=${e=>pick(e.target.value)}>
              ${(tools||[]).map(t=>html`<option key=${t.name} value=${t.name}>${t.name}</option>`)}
            </select>
            ${tool.description?html`<div class="form-hint">${tool.description}</div>`:null}</div>
          ${danger?html`<div class="alert alert-warn"><${Ic} n="alert"/>
            <span>这是危险工具（名称含 power/delete/write/move/restart/action/exec/send），
              执行前会弹窗确认。</span></div>`:null}
          ${props.length?html`<div class="schema-wrap"><table class="schema-tbl">
            <thead><tr><th>参数</th><th>类型</th><th>必填</th><th>说明</th></tr></thead>
            <tbody>${props.map(([k,v])=>html`<tr key=${k}>
              <td class="mono">${k}</td><td class="mono">${(v&&v.type)||'any'}</td>
              <td>${required.has(k)?'是':'否'}</td>
              <td>${(v&&v.description)||'-'}</td></tr>`)}</tbody></table></div>`
          :html`<div class="muted" style=${{marginBottom:'12px'}}>这个工具没有参数，直接执行即可。</div>`}
          ${props.map(([k,v])=>{const type=(v&&v.type)||'string';
            const set=val=>setArgs(a=>({...a,[k]:val}));
            if(type==='boolean')return html`<div class="form-group" key=${k}>
              <label class="check-row"><input type="checkbox" checked=${!!args[k]}
                onChange=${e=>set(e.target.checked)}/>
                ${k}${required.has(k)?html` <span class="req-mark">*</span>`:null}
                <span class="small">${(v&&v.description)||''}</span></label></div>`;
            if(v&&Array.isArray(v.enum))return html`<div class="form-group" key=${k}>
              <label>${k}${required.has(k)?html` <span class="req-mark">*</span>`:null}</label>
              <select value=${args[k]??''} onChange=${e=>set(e.target.value)}>
                <option value="">请选择</option>
                ${v.enum.map(x=>html`<option key=${String(x)} value=${String(x)}>${String(x)}</option>`)}
              </select></div>`;
            if(type==='string'||type==='number'||type==='integer')
              return html`<div class="form-group" key=${k}>
                <label>${k}${required.has(k)?html` <span class="req-mark">*</span>`:null}
                  <span class="small"> ${type}</span></label>
                <input type=${type==='string'?'text':'number'}
                  step=${type==='integer'?'1':'any'}
                  placeholder=${(v&&v.description)||('输入 '+k)}
                  value=${args[k]??''} onInput=${e=>set(e.target.value)}/></div>`;
            return html`<div class="form-group" key=${k}>
              <label>${k}${required.has(k)?html` <span class="req-mark">*</span>`:null}
                <span class="small"> ${type} · JSON</span></label>
              <textarea rows="4" spellCheck=${false}
                placeholder=${type==='array'?'例如 [1, 2, 3]':'例如 {"key": "value"}'}
                value=${args[k]??''} onInput=${e=>set(e.target.value)}></textarea>
              <div class="form-hint">复杂类型请填 JSON，执行前会校验。</div></div>`;})}
          ${callErr?html`<div class="alert alert-danger"><${Ic} n="alert"/>
            <span>${callErr}</span></div>`:null}
          <button class=${'btn '+(danger?'btn-danger':'btn-primary')}
            style=${{width:'100%',minHeight:'42px'}} disabled=${calling}
            onClick=${()=>danger?setConfirmCall(true):doCall()}>
            <${Ic} n="play"/>${calling?'执行中…':danger?'执行（需确认）':'执行'}</button>
          ${result!=null?html`<div class="mcp-result">
            <div class="srv-head"><h4><${Ic} n="check"/>调用结果</h4><span class="spacer"></span>
              <button class="btn btn-sm" onClick=${()=>copyText(JSON.stringify(result,null,2))}>
                <${Ic} n="copy"/>复制 JSON</button></div>
            <pre class="json-pre">${JSON.stringify(result,null,2)}</pre></div>`:null}
        </div>`}
      <//>
    </div>
  </div>`}
  ${confirmCall&&tool?html`<${Confirm} title="确认执行危险工具？"
    desc=${tool.name+' 可能改动或删除数据，确认参数无误再执行。'}
    confirmText="确认执行" danger=${true}
    onCancel=${()=>setConfirmCall(false)} onOk=${doCall}/>`:null}
  </div>`;
}
/* ---------------- 应用外壳 ---------------- */
const NAV=[
 ['工作台',[['overview','home','总览'],['agent','bot','AI Agent'],['openhands','zap','OpenHands'],['instabox','box','Instabox'],['tailscale','link','Tailscale'],
   ['accounts','users','Solare 账号'],['platforms','boxes','平台资源库']]],
 ['资源与管理',[['files','folder','文件管理'],['terminal','terminal','命令窗口'],['logs','journal','日志'],
   ['gpu','cpu','GPU'],['sandbox','box','Sandbox'],['cloudflare','cloud','Cloudflare']]],
 ['系统',[['ops','tools','运维'],['mcp','plug','MCP'],['security','shield','安全'],['legacy','archive','旧数据']]],
];
const TITLES={};NAV.forEach(([g,items])=>items.forEach(([k,i,n])=>TITLES[k]=n));
function App(){
  const [cur,setCur]=useState('overview');const [mobile,setMobile]=useState(false);
  const [who,setWho]=useState('');
  const [collapsed,setCollapsed]=useState(()=>{try{return localStorage.getItem('solare-collapsed')==='1';}catch(e){return false;}});
  const [theme,setTheme]=useState(document.documentElement.dataset.theme||'light');
  const [menuOpen,setMenuOpen]=useState(false);
  const go=k=>{setCur(k);setMobile(false);setMenuOpen(false);window.scrollTo({top:0,behavior:'smooth'});};
  const toggleTheme=()=>{const t=theme==='dark'?'light':'dark';setTheme(t);
    document.documentElement.dataset.theme=t;try{localStorage.setItem('solare-theme',t);}catch(e){}};
  const toggleCollapse=()=>{const v=!collapsed;setCollapsed(v);
    try{localStorage.setItem('solare-collapsed',v?'1':'0');}catch(e){}};
  const logout=async()=>{await fetch('/api/logout',{method:'POST'});location.href='/login';};
  useEffect(()=>{const m=document.querySelector('meta[name="viewport"]');
    if(m&&!/viewport-fit/.test(m.content))m.content=m.content+',viewport-fit=cover';
    api('/api/me').then(d=>{if(d.user)setWho(d.user);}).catch(()=>{});},[]);
  useEffect(()=>{const h=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){
      e.preventDefault();go('platforms');}};
    window.addEventListener('keydown',h);return ()=>window.removeEventListener('keydown',h);},[]);
  const pages={overview:html`<${Overview} go=${go} setWho=${setWho}/>`,agent:html`<${Agent}/>`,
    openhands:html`<${OpenHands}/>`,instabox:html`<${Instabox}/>`,
    tailscale:html`<${Tailscale}/>`,accounts:html`<${Accounts}/>`,platforms:html`<${Platforms}/>`,
    files:html`<${Files}/>`,terminal:html`<${Terminal}/>`,logs:html`<${Logs}/>`,gpu:html`<${Gpu}/>`,
    sandbox:html`<${Sandbox}/>`,cloudflare:html`<${Cloudflare}/>`,ops:html`<${Ops}/>`,
    mcp:html`<${Mcp}/>`,security:html`<${Security}/>`,legacy:html`<${Legacy}/>`};
  return html`<div class=${'app'+(collapsed?' collapsed':'')+(mobile?' mobile-open':'')}>
    <aside class="sidebar">
      <div class="brand"><div class="brand-mark">S</div>
        <div class="brand-txt"><div class="brand-name">Solare 面板</div>
          <div class="brand-sub">私有控制台 · 授权访问</div></div>
        <button class="side-collapse" title="折叠侧边栏" onClick=${toggleCollapse}><${Ic} n="chev-l"/></button>
      </div>
      <button class="side-search" onClick=${()=>go('platforms')}>
        <${Ic} n="search"/><span>快速跳转</span><kbd>Ctrl K</kbd></button>
      <nav class="side-nav">${NAV.map(([g,items])=>html`<div key=${g}>
        <div class="nav-group">${g}</div>
        ${items.map(([k,i,n])=>html`<a key=${k} href="#" title=${n}
          class=${'nav-item'+(k===cur?' active':'')}
          onClick=${e=>{e.preventDefault();go(k);}}>
          <${Ic} n=${i}/><span class="nav-txt">${n}</span></a>`)}
      </div>`)}</nav>
      <div class="side-foot"><span class="side-avatar">${String(who||'A').charAt(0).toUpperCase()}</span>
        <div class="side-foot-txt"><div class="side-foot-name">${who||'管理员'}</div>
          <div class="side-foot-ver">Solare Panel v4</div></div></div>
    </aside>
    <div class="side-scrim" onClick=${()=>setMobile(false)}></div>
    <div class="main">
      <header class="topbar">
        <div class="tb-left">
          <button class="tb-btn mobile-toggle" onClick=${()=>setMobile(!mobile)}><${Ic} n="menu"/></button>
          <div class="crumb"><span class="hide-crumb">Solare</span><span class="sep hide-crumb">/</span>
            <span class="cur">${TITLES[cur]||'总览'}</span></div>
          <span class="pill hide-sm"><span class="pill-dot"></span>在线</span>
        </div>
        <div class="tb-right">
          <button class="tb-search" onClick=${()=>go('platforms')}>
            <${Ic} n="search"/><span>搜索平台资源</span><kbd>Ctrl K</kbd></button>
          <button class="tb-btn" title="切换深浅主题" onClick=${toggleTheme}>
            <${Ic} n=${theme==='dark'?'sun':'moon'}/></button>
          <div class="tb-sep"></div>
          <div class="pop-wrap">
            <button class="user-chip" onClick=${()=>setMenuOpen(!menuOpen)}>
              <span class="avatar">${String(who||'A').charAt(0).toUpperCase()}</span>
              <span class="uname">${who||'管理员'}</span></button>
            ${menuOpen?html`<div class="pop" style=${{width:'210px'}}>
              <button class="menu-item" onClick=${()=>go('accounts')}><${Ic} n="users"/>管理 Solare 账号</button>
              <button class="menu-item" onClick=${()=>go('security')}><${Ic} n="shield"/>安全设置</button>
              <button class="menu-item danger" onClick=${logout}><${Ic} n="logout"/>退出登录</button>
            </div>`:null}
          </div>
        </div>
      </header>
      <main class="content"><div class="page-anim" key=${cur}>${pages[cur]}</div></main>
    </div>
    <${ToastStack}/>
  </div>`;
}
ReactDOM.createRoot(document.getElementById('root')).render(html`<${App}/>`);
