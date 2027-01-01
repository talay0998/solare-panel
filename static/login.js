/* Solare 面板登录页 v4：React 18 + Design Token（深浅主题）+ 响应式适配 */
const {useState, useEffect} = React;
const html = htm.bind(React.createElement);
const LOGO = {github:'/static/icons/github.svg', gitee:'/static/icons/gitee.svg', google:'/static/icons/google.svg'};
function Login(){
  const [u,setU]=useState('');const [p,setP]=useState('');
  const [err,setErr]=useState('');const [busy,setBusy]=useState(false);const [oauth,setOauth]=useState([]);
  const [theme,setTheme]=useState(document.documentElement.dataset.theme||'light');
  useEffect(()=>{
    /* 让安全区 env() 生效（刘海屏），外壳 HTML 不改、这里补 viewport-fit */
    const m=document.querySelector('meta[name="viewport"]');
    if(m&&!/viewport-fit/.test(m.content))m.content=m.content+',viewport-fit=cover';
    fetch('/api/oauth/status').then(r=>r.json()).then(d=>{
      setOauth(Object.entries(d.providers||{}));}).catch(()=>{});},[]);
  const toggleTheme=()=>{const t=theme==='dark'?'light':'dark';setTheme(t);
    document.documentElement.dataset.theme=t;try{localStorage.setItem('solare-theme',t);}catch(e){}};
  const login=async e=>{if(e)e.preventDefault();if(busy)return;
    if(!u.trim()||!p){setErr('请输入用户名和密码');return;}
    setBusy(true);setErr('');
    try{const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({user:u.trim(),password:p})});
      const d=await r.json();
      if(r.ok){location.href='/';return;}
      setErr(d.error||'登录失败');
    }catch(e){setErr('网络错误，请重试');}
    setBusy(false);};
  const active=oauth.filter(([k,v])=>v.active);
  return html`<div class="login-wrap">
    <button type="button" class="tb-btn login-theme-btn" title="切换深浅主题"
      aria-label="切换深浅主题" onClick=${toggleTheme}>
      <svg class="ic" viewBox="0 0 24 24">${theme==='dark'
        ? html`<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>`
        : html`<path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z"/>`}</svg>
    </button>
    <form class="login-card" onSubmit=${login} noValidate>
      <div class="login-brand">
        <div class="brand-mark">S</div>
        <h1>Solare 面板</h1>
        <p>私有控制台 · 仅授权账号</p>
      </div>
      ${err?html`<div class="alert alert-danger" role="alert">
        <svg class="ic" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.01"/></svg>
        <span>${err}</span></div>`:null}
      <div class="form-group"><label htmlFor="login-user">用户名</label>
        <input id="login-user" name="username" autoComplete="username" autoCapitalize="none"
          autoCorrect="off" spellCheck=${false} placeholder="输入用户名" value=${u}
          onInput=${e=>setU(e.target.value)}/></div>
      <div class="form-group"><label htmlFor="login-pass">密码</label>
        <input id="login-pass" name="password" type="password" autoComplete="current-password"
          placeholder="输入密码" value=${p}
          onInput=${e=>setP(e.target.value)}/></div>
      <button type="submit" class="btn btn-primary login-submit"
        disabled=${busy}>${busy?'登录中…':'登 录'}</button>
      ${active.length?html`<div>
        <div class="divider">或使用以下方式登录</div>
        <div class="oauth-row">${active.map(([k,v])=>html`
          <a key=${k} href=${'/auth/'+k} class="oauth-btn" title=${v.label}>
            ${LOGO[k]?html`<img src=${LOGO[k]} alt=""/>` : null}
            <span class="oauth-label">${v.label}</span></a>`)}</div>
      </div>`:null}
      <div class="small" style=${{textAlign:'center',marginTop:'20px'}}>Solare Panel v4 · 会话 8 小时有效</div>
    </form>
  </div>`;
}
ReactDOM.createRoot(document.getElementById('root')).render(html`<${Login}/>`);
