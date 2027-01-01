#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solare 面板 v3 —— FastAPI + React 18 + Bootstrap 5 + Tailwind CSS（本地托管、htm 免构建）。
登录 / 总览 / Solare 多账号 / 平台资源库 / 日志 / 服务状态 / 旧数据适配。
配置沿用 ~/.panel/config.json（user/password/session_key），与旧面板兼容。
默认监听 8080（隧道 panel.example.com 指向此端口，旧 NiceGUI 面板已停用）。
多账号存 ~/.panel/solare_accounts.json（600，密码加密落盘、接口永不回传明文）。
"""
import sys, os, json, time, hmac, hashlib, sqlite3, subprocess, base64, secrets, re, asyncio

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
# 部署在 ~/panel_v3/ 时，.panel 在 home 下；本地开发时可用环境变量覆盖
PANEL_DIR = os.environ.get("PANEL_DATA_DIR") or (
    os.path.join(HOME, ".panel") if os.path.isdir(os.path.join(HOME, ".panel"))
    else os.path.join(BASE_DIR, ".panel"))
CONF_PATH = os.path.join(PANEL_DIR, "config.json")
PLATFORMS_PATH = os.path.join(PANEL_DIR, "platforms.json")
LOGS_DB = os.path.join(PANEL_DIR, "logs.db")
DATA_PATH = os.path.join(BASE_DIR, "panel_v3_data.json")
ACCOUNTS_PATH = os.path.join(PANEL_DIR, "solare_accounts.json")
PTERO_PATH = os.path.join(PANEL_DIR, "pterodactyl.json")
PORT = int(os.environ.get("PANEL_V3_PORT", "8080"))
SESSION_TTL = 8 * 3600
COOKIE = "solare_v3_session"

for p in (os.path.join(HOME, "pylib"), HOME):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("TZ", "CST-8")
try:
    time.tzset()
except Exception:
    pass

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Solare 面板 v3", docs_url=None, redoc_url=None, openapi_url=None)
STATIC_DIR = os.path.join(BASE_DIR, "static")
if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# ---------------------------------------------------------------- config/auth
def load_conf():
    with open(CONF_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def check_password(conf, pw):
    """兼容旧面板：优先明文 password 比对；为空时用 pass_hash+pass_salt (pbkdf2)。"""
    plain = conf.get("password") or ""
    if plain:
        return hmac.compare_digest(pw, plain)
    salt, want = conf.get("pass_salt") or "", conf.get("pass_hash") or ""
    if salt and want:
        got = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120000).hex()
        return hmac.compare_digest(got, want)
    return False

def _sign(payload: str, key: str) -> str:
    return hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()

def make_session(user: str) -> str:
    conf = load_conf()
    payload = base64.urlsafe_b64encode(json.dumps(
        {"user": user, "exp": int(time.time()) + SESSION_TTL}).encode()).decode().rstrip("=")
    return payload + "." + _sign(payload, str(conf.get("session_key", "")))

def session_user(request: Request):
    raw = request.cookies.get(COOKIE, "")
    if "." not in raw:
        return None
    payload, sig = raw.rsplit(".", 1)
    try:
        conf = load_conf()
        if not hmac.compare_digest(_sign(payload, str(conf.get("session_key", ""))), sig):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if float(data.get("exp", 0)) <= time.time():
            return None
        return data.get("user")
    except Exception:
        return None

def require(request: Request):
    u = session_user(request)
    if not u:
        return None, JSONResponse({"error": "unauthorized"}, status_code=401)
    return u, None

_fails = {}  # ip -> [count, locked_until]

# ---------------------------------------------------------------- Solare 多账号
# 密码加密：HMAC-SHA256 密钥流 XOR + HMAC 标签，密钥由 config session_key 派生。
# 接口只回 password_set 布尔，永不回传明文/密文。旧 pterodactyl.json 里已有的
# 凭据只在服务端引用（legacy_ref），不复制到新文件。
def _acct_key() -> bytes:
    conf = load_conf()
    return hashlib.sha256(("solare-accounts:" + str(conf.get("session_key", ""))).encode()).digest()

def encrypt_pw(pw: str) -> str:
    if not pw:
        return ""
    key, nonce = _acct_key(), secrets.token_bytes(16)
    data, stream, i = pw.encode(), b"", 0
    while len(stream) < len(data):
        stream += hmac.new(key, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
        i += 1
    cipher = bytes(a ^ b for a, b in zip(data, stream))
    tag = hmac.new(key, b"tag" + nonce + cipher, hashlib.sha256).digest()[:16]
    return base64.urlsafe_b64encode(nonce + cipher + tag).decode()

def decrypt_pw(enc: str) -> str:
    if not enc:
        return ""
    try:
        raw = base64.urlsafe_b64decode(enc.encode())
        nonce, cipher, tag = raw[:16], raw[16:-16], raw[-16:]
        key = _acct_key()
        want = hmac.new(key, b"tag" + nonce + cipher, hashlib.sha256).digest()[:16]
        if not hmac.compare_digest(tag, want):
            return ""
        stream, i = b"", 0
        while len(stream) < len(cipher):
            stream += hmac.new(key, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
            i += 1
        return bytes(a ^ b for a, b in zip(cipher, stream)).decode()
    except Exception:
        return ""

DEFAULT_ACCOUNTS = [
    {"label": "account1（正在用）", "username": "account1", "legacy_ref": "account1",
     "note": "deepseek-harness 容器"},
    {"label": "account2", "username": "account2", "legacy_ref": "account2",
     "note": "opencode 容器"},
    {"label": "account3", "username": "account3", "legacy_ref": "", "note": ""},
    {"label": "account4", "username": "account4", "legacy_ref": "account4",
     "note": "tidal-current（本容器）"},
]

def _legacy_ptero():
    try:
        with open(PTERO_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def load_accounts():
    try:
        with open(ACCOUNTS_PATH, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, list):
            return d
    except Exception:
        pass
    accts = []
    for a in DEFAULT_ACCOUNTS:
        accts.append({"id": secrets.token_hex(6), "label": a["label"],
                      "username": a["username"], "legacy_ref": a["legacy_ref"],
                      "panel_url": "https://we.solare.cc",
                      "console_url": "https://me.solare.cc",
                      "note": a["note"], "password_enc": ""})
    save_accounts(accts)
    return accts

def save_accounts(accts):
    os.makedirs(PANEL_DIR, exist_ok=True)
    tmp = ACCOUNTS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(accts, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, ACCOUNTS_PATH)
    try:
        os.chmod(ACCOUNTS_PATH, 0o600)
    except Exception:
        pass

def account_password(a) -> str:
    pw = decrypt_pw(a.get("password_enc", ""))
    if pw:
        return pw
    ref = a.get("legacy_ref") or ""
    if ref:
        return str((_legacy_ptero().get(ref) or {}).get("password") or "")
    return ""

def public_account(a):
    legacy = _legacy_ptero().get(a.get("legacy_ref") or "") or {}
    has_manual = bool(a.get("password_enc"))
    has_legacy = bool(legacy.get("password"))
    return {"id": a.get("id"), "label": a.get("label", ""), "username": a.get("username", ""),
            "panel_url": a.get("panel_url", "https://we.solare.cc"),
            "console_url": a.get("console_url", "https://me.solare.cc"),
            "note": a.get("note", ""), "legacy_ref": a.get("legacy_ref", ""),
            "password_set": has_manual or has_legacy,
            "password_source": "manual" if has_manual else ("legacy" if has_legacy else "none")}

def clean_account(body, old=None):
    a = dict(old or {})
    a["label"] = str(body.get("label", a.get("label", ""))).strip()[:60]
    a["username"] = str(body.get("username", a.get("username", ""))).strip()[:80]
    for k, default in (("panel_url", "https://we.solare.cc"),
                       ("console_url", "https://me.solare.cc")):
        v = str(body.get(k, a.get(k, default))).strip()[:200].rstrip("/")
        a[k] = v if re.match(r"^https?://", v) else default
    a["note"] = str(body.get("note", a.get("note", ""))).strip()[:200]
    if "password" in body and str(body.get("password") or ""):
        a["password_enc"] = encrypt_pw(str(body["password"]))
    a.setdefault("password_enc", "")
    a.setdefault("legacy_ref", "")
    return a

def test_account_connection(a):
    """只读验证凭据：Pterodactyl 面板登录（we.solare.cc）或控制台 API（me.solare.cc，邮箱登录）。"""
    pw = account_password(a)
    if not pw:
        return {"ok": False, "error": "还没填密码，请先编辑这个账号填写密码"}
    import http.cookiejar, ssl, urllib.request, urllib.error, urllib.parse
    user = a.get("username", "")
    try:
        cj = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ssl.create_default_context()),
            urllib.request.HTTPCookieProcessor(cj))
        op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Accept", "application/json")]
        if "@" in user:  # 客户控制台 me.solare.cc API（同 tools.py 方式）
            base = (a.get("console_url") or "https://me.solare.cc").rstrip("/")
            with op.open(base + "/api/session", timeout=20) as r:
                csrf = (json.loads(r.read().decode("utf-8", "replace")) or {}).get("csrf") or ""
            req = urllib.request.Request(
                base + "/api/auth/login",
                data=json.dumps({"login": user, "password": pw}).encode(),
                headers={"Content-Type": "application/json", "X-CSRF-Token": csrf,
                         "Origin": base, "Referer": base + "/"}, method="POST")
            with op.open(req, timeout=20) as r:
                body = r.read().decode("utf-8", "replace")
            ok = '"user"' in body
            return {"ok": ok, "detail": "控制台登录成功" if ok else "控制台返回异常"}
        base = (a.get("panel_url") or "https://we.solare.cc").rstrip("/")
        try:
            op.open(base + "/sanctum/csrf-cookie", timeout=20).read()
        except Exception:
            pass
        xsrf = ""
        for c in cj:
            if c.name == "XSRF-TOKEN":
                xsrf = urllib.parse.unquote(c.value)
        req = urllib.request.Request(
            base + "/auth/login",
            data=json.dumps({"user": user, "password": pw}).encode(),
            headers={"Content-Type": "application/json", "X-XSRF-TOKEN": xsrf,
                     "Origin": base, "Referer": base + "/auth/login"}, method="POST")
        try:
            with op.open(req, timeout=20) as r:
                status, body = r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read().decode("utf-8", "replace")
        if status == 200 and ("complete" in body or "data" in body or body.strip() in ("", "{}")):
            return {"ok": True, "detail": "面板登录成功"}
        if status in (401, 422):
            return {"ok": False, "error": "用户名或密码不对（面板拒绝）"}
        return {"ok": False, "error": f"面板返回 HTTP {status}，无法确认"}
    except Exception as e:
        return {"ok": False, "error": f"连接失败: {type(e).__name__}"}

# ---------------------------------------------------------------- data helpers
def load_inventory():
    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"accounts": [], "servers": {}}

def system_info():
    info = {"hostname": os.uname().nodename, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        info["load"] = [round(x, 2) for x in os.getloadavg()]
    except Exception:
        pass
    try:
        with open("/proc/uptime") as f:
            info["uptime_s"] = int(float(f.read().split()[0]))
    except Exception:
        pass
    try:
        mem = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                mem[k.strip()] = int(v.strip().split()[0])  # kB
        info["mem_total_mb"] = mem.get("MemTotal", 0) // 1024
        info["mem_avail_mb"] = mem.get("MemAvailable", 0) // 1024
    except Exception:
        pass
    # 容器配额视角（cgroup v2）：内存上限/当前、CPU 配额核数
    try:
        def _cg(name):
            with open("/sys/fs/cgroup/" + name) as f:
                return f.read().strip()
        mx = _cg("memory.max"); cur = _cg("memory.current")
        if mx.isdigit():
            info["c_mem_max_mb"] = int(mx) // 1048576
        if cur.isdigit():
            info["c_mem_cur_mb"] = int(cur) // 1048576
        parts = _cg("cpu.max").split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            info["c_cpu_cores"] = round(int(parts[0]) / int(parts[1]), 2)
    except Exception:
        pass
    try:
        st = os.statvfs(HOME)
        info["disk_total_gb"] = round(st.f_blocks * st.f_frsize / 1e9, 2)
        info["disk_free_gb"] = round(st.f_bavail * st.f_frsize / 1e9, 2)
    except Exception:
        pass
    return info

SERVICE_PATTERNS = [
    ("新面板 panel_v3", "panel_v3.py"),
    ("MCP 服务", "panel_mcp.py"), ("巡检 solare_watch", "solare_watch.py"),
    ("SSH 服务", "ssh_server.py"), ("cloudflared 隧道", "cloudflared"),
    ("tailscaled", "tailscaled"), ("Caddy", "caddy"), ("Gotify", "gotify"),
]

def services_status():
    try:
        out = subprocess.run(["ps", "-eo", "pid,etimes,%cpu,%mem,args"],
                             capture_output=True, text=True, timeout=10).stdout
    except Exception as e:
        return {"error": str(e), "services": []}
    lines = [l for l in out.splitlines()[1:] if l.strip()]
    services = []
    for name, pat in SERVICE_PATTERNS:
        hits = []
        for l in lines:
            parts = l.split(None, 4)
            if len(parts) == 5 and pat in parts[4] and "ps -eo" not in parts[4]:
                hits.append({"pid": int(parts[0]), "uptime_s": int(parts[1]),
                             "cpu": parts[2], "mem": parts[3],
                             "cmd": parts[4][:160]})
        services.append({"name": name, "pattern": pat, "running": bool(hits), "procs": hits[:3]})
    return {"services": services}

# ---------------------------------------------------------------- API
@app.post("/api/login")
async def api_login(request: Request):
    ip = request.client.host if request.client else "?"
    now = time.time()
    rec = _fails.setdefault(ip, [0, 0])
    if now < rec[1]:
        return JSONResponse({"error": f"尝试过于频繁，请 {int(rec[1]-now)} 秒后再试"}, status_code=429)
    try:
        body = await request.json()
    except Exception:
        body = {}
    u = str(body.get("user", "")).strip()
    p = str(body.get("password", ""))
    conf = load_conf()
    if not (hmac.compare_digest(u, str(conf.get("user", ""))) and check_password(conf, p)):
        rec[0] += 1
        if rec[0] >= 5:
            rec[0] = 0
            rec[1] = now + 300
        return JSONResponse({"error": "用户名或密码错误"}, status_code=401)
    rec[0] = 0
    resp = JSONResponse({"ok": True, "user": u})
    resp.set_cookie(COOKIE, make_session(u), max_age=SESSION_TTL,
                    httponly=True, samesite="lax", path="/")
    return resp

@app.post("/api/logout")
async def api_logout():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE, path="/")
    return resp

@app.get("/api/me")
async def api_me(request: Request):
    u, err = require(request)
    return err or {"user": u}

def platforms_summary():
    try:
        with open(PLATFORMS_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {"total": 0, "available": 0, "categories": [], "updated": ""}
    items = data.get("platforms") or data.get("items") or []
    cats = {}
    available = 0
    for p in items:
        c = p.get("category") or "其他"
        st = str(p.get("status") or "")
        ok = any(k in st for k in ("可用", "正常", "active", "ok", "OK"))
        if ok:
            available += 1
        row = cats.setdefault(c, {"name": c, "total": 0, "available": 0})
        row["total"] += 1
        row["available"] += 1 if ok else 0
    return {"total": len(items), "available": available,
            "categories": sorted(cats.values(), key=lambda x: -x["total"]),
            "updated": data.get("updated", "")}

@app.get("/api/overview")
async def api_overview(request: Request):
    u, err = require(request)
    if err:
        return err
    inv = load_inventory()
    inv_by_id = {a.get("id"): a for a in inv.get("accounts", [])}
    accounts = []
    for a in load_accounts():
        pub = public_account(a)
        extra = inv_by_id.get(pub.get("username")) or inv_by_id.get(pub.get("label")) or {}
        pub.update({"plan": extra.get("plan", ""), "color": extra.get("color", "#22c55e"),
                    "quota": extra.get("quota", {}), "email": extra.get("email", "")})
        accounts.append(pub)
    if not accounts:
        accounts = inv.get("accounts", [])
    return {"user": u, "system": system_info(), "accounts": accounts,
            "servers": inv.get("servers", {}), "platforms": platforms_summary(),
            "services": services_status().get("services", [])}

@app.get("/api/platforms")
async def api_platforms(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        with open(PLATFORMS_PATH, encoding="utf-8") as f:
            return JSONResponse(json.load(f))
    except Exception as e:
        return JSONResponse({"error": f"平台数据读取失败: {e}"}, status_code=500)

@app.get("/api/logs")
async def api_logs(request: Request, limit: int = 100, offset: int = 0, level: str = "", q: str = ""):
    u, err = require(request)
    if err:
        return err
    limit = max(1, min(limit, 500))
    offset = max(0, offset)
    try:
        db = sqlite3.connect(f"file:{LOGS_DB}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        cols = [r[1] for r in db.execute("PRAGMA table_info(logs)")]
        msg_col = "message" if "message" in cols else ("msg" if "msg" in cols else cols[-1])
        where, args = [], []
        if level:
            where.append("level=?"); args.append(level)
        if q:
            where.append(f"({msg_col} LIKE ? OR source LIKE ?)")
            args += [f"%{q}%", f"%{q}%"]
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = db.execute(f"SELECT count(*) FROM logs{w}", args).fetchone()[0]
        rows = db.execute(
            f"SELECT id,ts,level,source,{msg_col} AS message FROM logs{w} "
            "ORDER BY id DESC LIMIT ? OFFSET ?", args + [limit, offset]).fetchall()
        db.close()
        return {"total": total, "limit": limit, "offset": offset, "rows": [
            {"id": r["id"], "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["ts"])),
             "level": r["level"], "source": r["source"],
             "message": str(r["message"])[:2000]} for r in rows]}
    except Exception as e:
        return JSONResponse({"error": f"日志读取失败: {e}"}, status_code=500)

@app.get("/api/logs/files")
async def api_log_files(request: Request):
    u, err = require(request)
    if err:
        return err
    files = []
    for d in (os.path.join(PANEL_DIR, "logs"), PANEL_DIR):
        try:
            for name in sorted(os.listdir(d)):
                if name.endswith(".log"):
                    p = os.path.join(d, name)
                    files.append({"name": name, "path": p,
                                  "size": os.path.getsize(p),
                                  "mtime": time.strftime("%Y-%m-%d %H:%M:%S",
                                                         time.localtime(os.path.getmtime(p)))})
        except Exception:
            pass
    return {"files": files}

@app.get("/api/logs/file")
async def api_log_file(request: Request, path: str = "", tail: int = 200):
    u, err = require(request)
    if err:
        return err
    real = os.path.realpath(path)
    if not (real.startswith(os.path.realpath(PANEL_DIR) + os.sep) and real.endswith(".log")):
        return JSONResponse({"error": "路径不允许"}, status_code=403)
    tail = max(1, min(tail, 1000))
    try:
        size = os.path.getsize(real)
        with open(real, "rb") as f:
            f.seek(max(0, size - 512 * 1024))
            text = f.read().decode("utf-8", "replace")
        lines = text.splitlines()[-tail:]
        return {"path": real, "size": size, "lines": [l[:2000] for l in lines]}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/api/services")
async def api_services(request: Request):
    u, err = require(request)
    return err or services_status()

@app.get("/api/solare-accounts")
async def api_accounts(request: Request):
    u, err = require(request)
    if err:
        return err
    return {"accounts": [public_account(a) for a in load_accounts()]}

@app.post("/api/solare-accounts")
async def api_account_add(request: Request):
    u, err = require(request)
    if err:
        return err
    body = await request.json()
    a = clean_account(body)
    if not a["label"] or not a["username"]:
        return JSONResponse({"error": "备注名和用户名不能为空"}, status_code=400)
    a["id"] = secrets.token_hex(6)
    accts = load_accounts()
    accts.append(a)
    save_accounts(accts)
    return {"ok": True, "account": public_account(a)}

@app.put("/api/solare-accounts/{aid}")
async def api_account_edit(aid: str, request: Request):
    u, err = require(request)
    if err:
        return err
    body = await request.json()
    accts = load_accounts()
    for i, old in enumerate(accts):
        if old.get("id") == aid:
            a = clean_account(body, old)
            a["id"] = aid
            accts[i] = a
            save_accounts(accts)
            return {"ok": True, "account": public_account(a)}
    return JSONResponse({"error": "账号不存在"}, status_code=404)

@app.delete("/api/solare-accounts/{aid}")
async def api_account_delete(aid: str, request: Request):
    u, err = require(request)
    if err:
        return err
    accts = [a for a in load_accounts() if a.get("id") != aid]
    save_accounts(accts)
    return {"ok": True}

@app.post("/api/solare-accounts/{aid}/test")
async def api_account_test(aid: str, request: Request):
    u, err = require(request)
    if err:
        return err
    for a in load_accounts():
        if a.get("id") == aid:
            import asyncio
            return await asyncio.to_thread(test_account_connection, a)
    return JSONResponse({"error": "账号不存在"}, status_code=404)

def _mask_json(name):
    try:
        with open(os.path.join(PANEL_DIR, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

@app.get("/api/legacy-data")
async def api_legacy_data(request: Request):
    """旧 .panel 数据只读适配：只回非密钥字段，密钥只回是否已设置。"""
    u, err = require(request)
    if err:
        return err
    conf = {}
    try:
        conf = load_conf()
    except Exception:
        pass
    notify = _mask_json("notify.json") or {}
    gotify = notify.get("gotify") or {}
    edgeone = notify.get("edgeone") or {}
    ssh_hosts = _mask_json("ssh_hosts.json") or {}
    gpu = _mask_json("gpu.json") or {}
    gpu_jobs = _mask_json("gpu_jobs.json") or {}
    tools = _mask_json("tools.json") or {}
    mcp = _mask_json("mcp.json") or {}
    watch = _mask_json("solare_watch_state.json") or {}
    ptero = _legacy_ptero()
    inv = load_inventory()
    return {
        "panel_config": {
            "user": conf.get("user", ""), "totp_set": bool(conf.get("totp_secret")),
            "google_enabled": bool(conf.get("google_enabled")),
            "github_enabled": bool(conf.get("github_enabled")),
            "gitee_enabled": bool(conf.get("gitee_enabled")),
            "tunnel_url": conf.get("tunnel_url", "")},
        "pterodactyl_accounts": [
            {"ref": k, "username": v.get("username", ""), "host": v.get("host", ""),
             "port": v.get("port"), "panel_url": v.get("panel_url", ""),
             "password_set": bool(v.get("password"))}
            for k, v in ptero.items() if isinstance(v, dict)],
        "notify": {
            "gotify_enabled": bool(gotify.get("enabled")), "gotify_url": gotify.get("url", ""),
            "gotify_token_set": bool(gotify.get("token")),
            "edgeone_zone_set": bool(edgeone.get("zone_id")),
            "edgeone_secret_set": bool(edgeone.get("secret_key"))},
        "ssh_hosts": [
            {"id": k, "host": v.get("host", ""), "port": v.get("port"),
             "user": v.get("user", ""), "password_set": bool(v.get("password"))}
            for k, v in ssh_hosts.items() if isinstance(v, dict)],
        "gpu": {"active": gpu.get("active", ""),
                "nodes": list((gpu.get("nodes") or {}).keys()),
                "job_nodes": list((gpu_jobs.get("nodes") or {}).keys())},
        "tools": {"supabase_url_set": bool(tools.get("supabase_url"))},
        "mcp": {"port": mcp.get("port"), "path": mcp.get("path", ""),
                "public_url": mcp.get("public_url", ""), "token_set": bool(mcp.get("token"))},
        "watch_servers": list(watch.keys()) if isinstance(watch, dict) else [],
        "inventory": {"accounts": len(inv.get("accounts", [])),
                      "servers": len(inv.get("servers", {}))},
    }

@app.get("/health")
async def health():
    return {"ok": True, "panel": "v3", "port": PORT}


# ---------------------------------------------------------------- 旧系统模块适配
# 文件 / 终端(白名单) / 通知 / 工具箱 / GPU / Sandbox / Cloudflare / 运维 / 安全 / OAuth
# 全部只读或安全操作；密钥文件只显示名字，不给内容/下载；接口脱敏。
import shlex, urllib.parse, urllib.request, urllib.error
from fastapi.responses import FileResponse

PANEL_PUBLIC_URL = os.environ.get("PANEL_PUBLIC_URL", "https://panel.example.com").rstrip("/")
SECRET_NAME_RE = re.compile(
    r"(^\.env($|\.)|config\.json$|credentials|secret|token|\.pem$|\.key$|id_rsa|id_ed25519|"
    r"authorized_keys|cert\.pem$|passw|INITIAL_PASSWORD|\.p12$|\.pfx$)", re.I)
SECRET_DIRS = {".ssh", ".cloudflared", ".ts", ".gnupg", ".aws"}

def _is_secret_path(real):
    parts = os.path.relpath(real, HOME).split(os.sep)
    if any(p in SECRET_DIRS for p in parts):
        return True
    return bool(SECRET_NAME_RE.search(os.path.basename(real)))

def _safe_home_path(path):
    p = (path or "").strip()
    if p.startswith("~"):
        p = HOME + p[1:]
    real = os.path.realpath(p if os.path.isabs(p) else os.path.join(HOME, p))
    home = os.path.realpath(HOME)
    if real != home and not real.startswith(home + os.sep):
        return None
    return real


# ---------------------------------------------------------------- 目标机（targets）
# 终端/文件可切换目标：local = 本机 tidal-current（默认，行为与旧版完全一致）；
# 其余为远程目标，默认 disabled 并给出明确原因（SSH 未授权/需额外认证等实测结论）。
# 用户以后在 ~/.panel/targets.json（600）填 {目标id: {host, port, user, key_path}}
# 即可启用对应目标走 paramiko SSH/SFTP；也支持 password_enc（用账号页同一套
# encrypt_pw/decrypt_pw 机制加密落盘、运行时解密）。明文 password 字段不支持，
# 填了也不会启用。enabled 动态判断：配置齐全且 key 文件存在（或 password_enc
# 能解密）才 enabled。绝不把任何私钥复制进容器，key_path 指向容器内已有文件。
import posixpath
TARGETS_PATH = os.path.join(PANEL_DIR, "targets.json")
FIXED_TARGETS = [
    {"id": "local", "label": "本机 tidal-current", "kind": "local",
     "reason": "", "note": "当前容器（account4 账号），终端/文件直接操作本机"},
    {"id": "solare-deepseek-harness", "label": "Solare deepseek-harness", "kind": "ssh",
     "reason": "未在 targets.json 配置",
     "note": "account1 容器：me.solare.cc 管理 API 无 files/console 接口（404），"
             "Pterodactyl 面板与节点 SFTP 凭据均认证失败，Tailscale 节点 solare-dsh "
             "（100.x.x.x）无 SSH 端口。需用户在该容器把面板公钥追加到 "
             "~/.ssh/authorized_keys 并启动 SSH 服务，再在 targets.json 配置启用"},
    {"id": "solare-opencode", "label": "Solare opencode", "kind": "ssh",
     "reason": "未在 targets.json 配置",
     "note": "account2 容器：SSH 服务在 185.x.x.x:25814（Tailscale "
             "100.x.x.x:2222 同），但面板钥匙未授权；管理 API 无文件接口无法代加。"
             "需用户在该容器把面板公钥追加到 ~/.ssh/authorized_keys，"
             "再在 targets.json 填 host/port/user/key_path 启用"},
    {"id": "solare-account3", "label": "Solare account3", "kind": "ssh",
     "reason": "未在 targets.json 配置",
     "note": "account3 账号密码还没填（账号页编辑填写），且 SSH 不可达；配好后在 targets.json 填 key_path 启用"},
    {"id": "shanghai", "label": "上海服务器", "kind": "ssh",
     "reason": "Tailscale SSH 需额外认证",
     "note": "经 Tailscale 可达，但 Tailscale SSH 要求额外 check 认证，面板无法代办；改用普通 SSH key 后在 targets.json 配置启用"},
    {"id": "hongkong", "label": "香港服务器", "kind": "ssh",
     "reason": "Tailscale SSH 需额外认证",
     "note": "经 Tailscale 可达，但 Tailscale SSH 要求额外 check 认证，面板无法代办；改用普通 SSH key 后在 targets.json 配置启用"},
    {"id": "instabox-google-solare", "label": "Instabox solare（Google）", "kind": "instabox",
     "account": "google", "box": "solare", "reason": "instabox key 未设置",
     "note": "Google 账号 user@example.com 的 box（suspended）；终端/文件列表经 instabox exec 通道，文件写操作请用终端"},
    {"id": "instabox-github-box-c627cc", "label": "Instabox box-c627cc（GitHub）", "kind": "instabox",
     "account": "github", "box": "box-c627cc", "reason": "instabox key 未设置",
     "note": "GitHub 账号 github-user 的 box（running）；终端/文件列表经 instabox exec 通道，文件写操作请用终端"},
    {"id": "windows", "label": "Windows 电脑", "kind": "ssh",
     "reason": "钥匙不在容器需配置",
     "note": "Windows 私钥只在 Muse 本机，不复制进容器；如需启用，请在容器内生成专用 key 并授权到 Windows，再在 targets.json 填 key_path"},
]

def _load_targets_conf():
    try:
        with open(TARGETS_PATH, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return {}
    if isinstance(d, dict) and isinstance(d.get("targets"), dict):
        d = d["targets"]
    if not isinstance(d, dict):
        return {}
    return {str(k): v for k, v in d.items() if isinstance(v, dict)}

def _target_config(tid, conf):
    """把 targets.json 里一条配置规范化。返回 (cfg, problem)：
    cfg 非 None 表示可启用（host/user 齐全且 key 文件存在或 password_enc 可解密）；
    problem 为不能启用的原因（配置缺失时为空串，由调用方用固定原因）。
    cfg 含解密后的 password（仅服务端内存，绝不回传前端）。"""
    raw = conf.get(tid)
    if not isinstance(raw, dict):
        return None, ""
    host = str(raw.get("host") or "").strip()
    user = str(raw.get("user") or "").strip()
    try:
        port = int(raw.get("port") or 22)
    except Exception:
        port = 22
    key_path = str(raw.get("key_path") or "").strip()
    if key_path:
        key_path = os.path.expanduser(key_path)
        if not os.path.isabs(key_path):
            key_path = os.path.join(HOME, key_path)
    password = decrypt_pw(str(raw.get("password_enc") or "")) if raw.get("password_enc") else ""
    if not host or not user:
        return None, "targets.json 配置不完整（需 host 和 user）"
    proxy_command = str(raw.get("proxy_command") or "").strip()
    if key_path and os.path.isfile(key_path):
        return {"host": host, "port": port, "user": user,
                "key_path": key_path, "password": "",
                "proxy_command": proxy_command}, ""
    if password:
        return {"host": host, "port": port, "user": user,
                "key_path": "", "password": password,
                "proxy_command": proxy_command}, ""
    if raw.get("password"):
        return None, "targets.json 不支持明文 password，请改用 key_path 或 password_enc"
    if key_path:
        return None, f"targets.json 已配置但 key 文件不存在：{key_path}"
    return None, "targets.json 已配置但缺少 key_path（或 password_enc）"

def list_targets():
    conf = _load_targets_conf()
    out, seen = [], set()
    for t in FIXED_TARGETS:
        seen.add(t["id"])
        item = {"id": t["id"], "label": t["label"], "kind": t["kind"],
                "enabled": False, "reason": t["reason"], "note": t["note"]}
        if t["id"] == "local":
            item["enabled"], item["reason"] = True, ""
        elif t["kind"] == "instabox":
            if _ib_key_set(t.get("account", "")):
                item["enabled"], item["reason"] = True, ""
            item["account"] = t.get("account", "")
            item["box"] = t.get("box", "")
        else:
            cfg, problem = _target_config(t["id"], conf)
            if cfg:
                item["enabled"], item["reason"] = True, ""
                auth = "key" if cfg["key_path"] else "password_enc"
                item["note"] = (f"已通过 targets.json 配置 SSH："
                                f"{cfg['user']}@{cfg['host']}:{cfg['port']}（{auth} 认证）")
            elif problem:
                item["reason"] = problem
        out.append(item)
    # targets.json 里自加的目标（固定清单之外）也列出，配齐才 enabled
    for tid, raw in conf.items():
        if tid in seen or tid == "local":
            continue
        cfg, problem = _target_config(tid, conf)
        out.append({"id": tid, "label": str(raw.get("label") or tid)[:60], "kind": "ssh",
                    "enabled": bool(cfg),
                    "reason": "" if cfg else (problem or "targets.json 配置不完整"),
                    "note": (f"已通过 targets.json 配置 SSH：{cfg['user']}@{cfg['host']}:{cfg['port']}"
                             if cfg else "在 targets.json 填 host/port/user/key_path 后启用")})
    return out

@app.get("/api/targets")
async def api_targets(request: Request):
    u, err = require(request)
    if err:
        return err
    return {"targets": list_targets()}

def _resolve_target(target):
    """返回 (tid, cfg, error_response)。local 时 cfg=None；enabled 远程 cfg 为连接配置；
    disabled/未知目标返回 400 {error: 原因}。"""
    tid = str(target or "local").strip() or "local"
    if tid == "local":
        return tid, None, None
    for item in list_targets():
        if item["id"] == tid:
            if not item["enabled"]:
                return tid, None, JSONResponse(
                    {"error": item["reason"] or "该目标未启用", "target": tid,
                     "enabled": False}, status_code=400)
            if item.get("kind") == "instabox":
                return tid, {"instabox": item.get("account", ""),
                             "box": item.get("box", "")}, None
            cfg, _ = _target_config(tid, _load_targets_conf())
            if not cfg:
                return tid, None, JSONResponse(
                    {"error": "该目标配置已失效，请检查 targets.json", "target": tid,
                     "enabled": False}, status_code=400)
            return tid, cfg, None
    return tid, None, JSONResponse({"error": f"未知目标：{tid}", "target": tid},
                                   status_code=400)

# ---- 远程 SSH/SFTP（paramiko，在容器 ~/pylib，已加 sys.path）----
# 路径一律相对远程 home，防穿越；密钥文件保护规则与本机一致
# （SECRET_NAME_RE / SECRET_DIRS，只显示名字，禁止读/写/删/下载）。
class _OpErr(Exception):
    def __init__(self, status, msg, extra=None):
        super().__init__(msg)
        self.status, self.msg, self.extra = status, msg, extra or {}

def _remote_rel(path):
    """规范化为相对远程 home 的 posix 路径；穿越/绝对路径返回 None。'' 表示 home。"""
    p = str(path or "").strip()
    if "\x00" in p:
        return None
    if p in ("", ".", "~"):
        return ""
    if p.startswith("~/"):
        p = p[2:]
    elif p.startswith("~") or p.startswith("/"):
        return None
    norm = posixpath.normpath(p)
    if norm == ".":
        return ""
    if norm == ".." or norm.startswith("../") or "/../" in ("/" + norm + "/"):
        return None
    return norm

def _is_secret_rel(rel):
    if not rel:
        return False
    parts = rel.split("/")
    if any(p in SECRET_DIRS for p in parts):
        return True
    return bool(SECRET_NAME_RE.search(parts[-1]))

def _remote_abs(home, rel):
    base = (home or "/").rstrip("/")
    return base + ("/" + rel if rel else "") or "/"

def _connect_remote(cfg):
    import paramiko
    client = paramiko.SSHClient()
    try:
        client.load_host_keys(os.path.join(HOME, ".ssh", "known_hosts"))
    except Exception:
        pass
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kwargs = {"hostname": cfg["host"], "port": cfg["port"], "username": cfg["user"],
              "timeout": 15, "banner_timeout": 15, "auth_timeout": 15,
              "allow_agent": False, "look_for_keys": False}
    if cfg.get("key_path"):
        kwargs["key_filename"] = cfg["key_path"]
    elif cfg.get("password"):
        kwargs["password"] = cfg["password"]
    if cfg.get("proxy_command"):
        # 如经 Tailscale userspace: ~/bin/tailscale --socket=~/.ts/tailscaled.sock nc %h %p
        cmd = cfg["proxy_command"].replace("%h", cfg["host"]).replace("%p", str(cfg["port"]))
        cmd = cmd.replace("~/", HOME.rstrip("/") + "/")
        kwargs["sock"] = paramiko.ProxyCommand(cmd)
    client.connect(**kwargs)
    sftp = client.open_sftp()
    try:
        sftp.get_channel().settimeout(60)
    except Exception:
        pass
    home = sftp.normalize(".")
    return client, sftp, home

def _remote_run(cfg, fn):
    """连接远程目标执行 fn(sftp, home)，统一错误形状；fn 可返回 dict/JSONResponse/FileResponse。"""
    if cfg and cfg.get("instabox"):
        return JSONResponse({"error": "Instabox 目标文件页仅支持浏览列表，写/下载请用命令窗口或 Instabox 页 exec"}, status_code=400)
    client = sftp = None
    try:
        client, sftp, home = _connect_remote(cfg)
        return fn(sftp, home)
    except _OpErr as e:
        body = {"error": e.msg}
        body.update(e.extra)
        return JSONResponse(body, status_code=e.status)
    except Exception as e:
        return JSONResponse({"error": f"远程操作失败：{type(e).__name__}: {e}"[:300]},
                            status_code=502)
    finally:
        for c in (sftp, client):
            try:
                c and c.close()
            except Exception:
                pass

def _remote_stat(sftp, abspath):
    try:
        return sftp.stat(abspath)
    except Exception:
        return None

def _remote_list(cfg, tid, path):
    rel = _remote_rel(path)
    if rel is None:
        return JSONResponse({"error": "路径不允许（只能浏览远程 home 内相对路径）"},
                            status_code=403)
    def fn(sftp, home):
        import stat as _stat
        target = _remote_abs(home, rel)
        st = _remote_stat(sftp, target)
        if st is None:
            raise _OpErr(404, "目录不存在")
        if not _stat.S_ISDIR(st.st_mode or 0):
            raise _OpErr(400, "不是目录")
        entries = []
        for a in sftp.listdir_attr(target):
            name = a.filename
            child = (rel + "/" + name) if rel else name
            is_dir = _stat.S_ISDIR(a.st_mode or 0)
            entries.append({
                "name": name, "dir": is_dir, "path": child,
                "size": None if is_dir else a.st_size,
                "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(a.st_mtime))
                         if a.st_mtime else "",
                "secret": _is_secret_rel(child)})
        entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
        parent = (posixpath.dirname(rel) or ".") if rel else None
        return {"target": tid, "path": rel or ".", "parent": parent,
                "entries": entries[:500]}
    return _remote_run(cfg, fn)

def _remote_download(cfg, tid, path):
    rel = _remote_rel(path)
    if rel is None or not rel:
        return JSONResponse({"error": "路径不允许"}, status_code=403)
    if _is_secret_rel(rel):
        return JSONResponse({"error": "密钥/配置文件不允许下载"}, status_code=403)
    def fn(sftp, home):
        import stat as _stat, tempfile
        from starlette.background import BackgroundTask
        target = _remote_abs(home, rel)
        st = _remote_stat(sftp, target)
        if st is None or _stat.S_ISDIR(st.st_mode or 0):
            raise _OpErr(404, "文件不存在")
        if (st.st_size or 0) > 50 * 1024 * 1024:
            raise _OpErr(413, "文件超过 50MB，不通过面板下载")
        fd, tmp = tempfile.mkstemp(prefix="panel-dl-", dir="/tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                sftp.getfo(target, f)
        except Exception:
            try:
                os.unlink(tmp)
            except Exception:
                pass
            raise
        return FileResponse(tmp, filename=posixpath.basename(rel),
                            background=BackgroundTask(os.unlink, tmp))
    return _remote_run(cfg, fn)

def _remote_read(cfg, tid, path):
    rel = _remote_rel(path)
    if rel is None or not rel:
        return JSONResponse({"error": "路径不允许（只能在远程 home 内）"}, status_code=403)
    if _is_secret_rel(rel):
        return JSONResponse({"error": "密钥/配置文件受保护，不允许此操作"}, status_code=403)
    def fn(sftp, home):
        import stat as _stat
        target = _remote_abs(home, rel)
        st = _remote_stat(sftp, target)
        if st is None or _stat.S_ISDIR(st.st_mode or 0):
            raise _OpErr(404, "文件不存在")
        size = st.st_size or 0
        if size > 512 * 1024:
            raise _OpErr(413, "文件超过 512KB，不在线预览，请下载")
        with sftp.open(target, "rb") as f:
            raw = f.read()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise _OpErr(415, "二进制文件，不支持文本预览")
        return {"target": tid, "path": rel, "name": posixpath.basename(rel),
                "size": size, "content": text}
    return _remote_run(cfg, fn)

def _remote_write_bytes(sftp, home, rel, data, backup=False):
    import stat as _stat
    target = _remote_abs(home, rel)
    parent = _remote_abs(home, posixpath.dirname(rel))
    pst = _remote_stat(sftp, parent)
    if pst is None or not _stat.S_ISDIR(pst.st_mode or 0):
        raise _OpErr(400, "父目录不存在")
    st = _remote_stat(sftp, target)
    if st is not None and _stat.S_ISDIR(st.st_mode or 0):
        raise _OpErr(400, "目标是目录")
    if backup and st is not None and (st.st_size or 0) <= 2 * 1024 * 1024:
        try:
            with sftp.open(target, "rb") as f:
                old = f.read()
            with sftp.open(target + ".bak-panel", "wb") as f:
                f.write(old)
        except Exception:
            pass
    tmp = target + ".uploading-panel"
    with sftp.open(tmp, "wb") as f:
        f.write(data)
    if st is not None:
        sftp.remove(target)
    sftp.rename(tmp, target)
    return len(data)

def _remote_write(cfg, tid, path, content):
    rel = _remote_rel(path)
    if rel is None or not rel:
        return JSONResponse({"error": "路径不允许（只能在远程 home 内）"}, status_code=403)
    if _is_secret_rel(rel):
        return JSONResponse({"error": "密钥/配置文件受保护，不允许此操作"}, status_code=403)
    if not isinstance(content, str):
        return JSONResponse({"error": "内容不能为空"}, status_code=400)
    data = content.encode("utf-8")
    if len(data) > 512 * 1024:
        return JSONResponse({"error": "内容超过 512KB"}, status_code=413)
    def fn(sftp, home):
        size = _remote_write_bytes(sftp, home, rel, data, backup=True)
        return {"ok": True, "target": tid, "path": rel, "size": size}
    return _remote_run(cfg, fn)

def _remote_upload(cfg, tid, dir_path, name, data):
    rel_dir = _remote_rel(dir_path or ".")
    if rel_dir is None:
        return JSONResponse({"error": "路径不允许（只能在远程 home 内）"}, status_code=403)
    if _is_secret_rel(rel_dir):
        return JSONResponse({"error": "密钥/配置文件受保护，不允许此操作"}, status_code=403)
    rel = (rel_dir + "/" + name) if rel_dir else name
    if _is_secret_rel(rel):
        return JSONResponse({"error": "密钥/配置文件受保护"}, status_code=403)
    def fn(sftp, home):
        import stat as _stat
        dst_dir = _remote_abs(home, rel_dir)
        st = _remote_stat(sftp, dst_dir)
        if st is None or not _stat.S_ISDIR(st.st_mode or 0):
            raise _OpErr(400, "目标目录不存在")
        size = _remote_write_bytes(sftp, home, rel, data)
        return {"ok": True, "target": tid, "name": name, "size": size, "path": rel}
    return _remote_run(cfg, fn)

def _remote_mkdir(cfg, tid, dir_path, name):
    rel_dir = _remote_rel(dir_path or ".")
    if rel_dir is None or _is_secret_rel(rel_dir):
        return JSONResponse({"error": "路径不允许或受保护"}, status_code=403)
    rel = (rel_dir + "/" + name) if rel_dir else name
    def fn(sftp, home):
        import stat as _stat
        parent = _remote_abs(home, rel_dir)
        st = _remote_stat(sftp, parent)
        if st is None or not _stat.S_ISDIR(st.st_mode or 0):
            raise _OpErr(400, "父目录不存在")
        if _remote_stat(sftp, _remote_abs(home, rel)) is not None:
            raise _OpErr(409, "已存在同名文件/文件夹")
        sftp.mkdir(_remote_abs(home, rel))
        return {"ok": True, "target": tid, "path": rel}
    return _remote_run(cfg, fn)

def _remote_rename(cfg, tid, path, name):
    rel = _remote_rel(path)
    if rel is None or not rel:
        return JSONResponse({"error": "路径不允许（不能重命名远程 home）"}, status_code=403)
    if _is_secret_rel(rel):
        return JSONResponse({"error": "密钥/配置文件受保护，不允许此操作"}, status_code=403)
    dest_rel = (posixpath.dirname(rel) + "/" + name) if posixpath.dirname(rel) else name
    if _is_secret_rel(dest_rel):
        return JSONResponse({"error": "目标名称受保护"}, status_code=403)
    def fn(sftp, home):
        if _remote_stat(sftp, _remote_abs(home, rel)) is None:
            raise _OpErr(404, "文件不存在")
        if _remote_stat(sftp, _remote_abs(home, dest_rel)) is not None:
            raise _OpErr(409, "已存在同名文件/文件夹")
        sftp.rename(_remote_abs(home, rel), _remote_abs(home, dest_rel))
        return {"ok": True, "target": tid, "path": dest_rel}
    return _remote_run(cfg, fn)

def _remote_delete(cfg, tid, path, recursive):
    rel = _remote_rel(path)
    if rel is None or not rel:
        return JSONResponse({"error": "路径不允许（不能删除远程 home）"}, status_code=403)
    if _is_secret_rel(rel):
        return JSONResponse({"error": "密钥/配置文件受保护，不允许此操作"}, status_code=403)
    def fn(sftp, home):
        import stat as _stat
        target = _remote_abs(home, rel)
        st = _remote_stat(sftp, target)
        if st is None:
            raise _OpErr(404, "文件不存在")
        if not _stat.S_ISDIR(st.st_mode or 0):
            sftp.remove(target)
            return {"ok": True, "target": tid}
        # 目录：先全量扫描，含密钥文件则拒绝整目录删除（与本机一致）
        dirs, files = [], []
        stack = [rel]
        while stack:
            cur = stack.pop()
            dirs.append(cur)
            for a in sftp.listdir_attr(_remote_abs(home, cur)):
                child = cur + "/" + a.filename
                if _is_secret_rel(child):
                    raise _OpErr(403, "文件夹内含受保护的密钥/配置文件，拒绝递归删除")
                if _stat.S_ISDIR(a.st_mode or 0):
                    stack.append(child)
                else:
                    files.append(child)
        if (files or len(dirs) > 1) and not recursive:
            raise _OpErr(409, "文件夹非空，需确认递归删除", {"need_recursive": True})
        for f in files:
            sftp.remove(_remote_abs(home, f))
        for d in sorted(dirs, key=lambda x: x.count("/"), reverse=True):
            sftp.rmdir(_remote_abs(home, d))
        return {"ok": True, "target": tid}
    return _remote_run(cfg, fn)

def _remote_terminal(cfg, tid, cmdline):
    """远程只读白名单终端：命令映射同本机，ls 路径限制远程 home 相对路径、密钥目录拒绝。"""
    cmdline = str(cmdline or "").strip()
    if not cmdline or len(cmdline) > 200 or re.search(r"[;&|<>`$\\\n\r]", cmdline):
        return JSONResponse({"error": "命令不允许（白名单只读命令，无管道/重定向）"},
                            status_code=403)
    try:
        parts = shlex.split(cmdline)
    except Exception:
        return JSONResponse({"error": "命令解析失败"}, status_code=400)
    name = parts[0] if parts else ""
    if name not in TERM_COMMANDS:
        return JSONResponse(
            {"error": f"不在白名单内。可用: {', '.join(sorted(TERM_COMMANDS))}（ls 可带远程 home 内相对路径）"},
            status_code=403)
    ls_rel = None
    if name == "ls":
        ls_rel = _remote_rel(parts[1] if len(parts) > 1 else "")
        if ls_rel is None:
            return JSONResponse({"error": "ls 路径只能在远程 home 内（相对路径）"},
                                status_code=403)
        if any(p in SECRET_DIRS for p in ls_rel.split("/") if p):
            return JSONResponse({"error": "密钥目录不允许列出"}, status_code=403)
    elif len(parts) > 1:
        return JSONResponse({"error": "该命令不接受参数"}, status_code=403)
    client = sftp = None
    try:
        client, sftp, home = _connect_remote(cfg)
        argv = ["ls", "-la", _remote_abs(home, ls_rel)] if name == "ls" \
            else list(TERM_COMMANDS[name])
        _in, out, err = client.exec_command(shlex.join(argv), timeout=15)
        out_text = out.read().decode("utf-8", "replace")
        err_text = err.read().decode("utf-8", "replace")
        rc = out.channel.recv_exit_status()
        text = out_text + (("\n" + err_text) if err_text else "")
        text = re.sub(r"(--token\s+)\S+", r"\1***", text)
        text = re.sub(r"(Bearer\s+)[A-Za-z0-9._\-]{8,}", r"\1***", text)
        return {"cmd": cmdline, "target": tid, "rc": rc, "output": text[:20000]}
    except Exception as e:
        return JSONResponse({"error": f"远程命令失败：{type(e).__name__}: {e}"[:300]},
                            status_code=502)
    finally:
        for c in (sftp, client):
            try:
                c and c.close()
            except Exception:
                pass

@app.get("/api/files")
async def api_files(request: Request, path: str = "", target: str = "local"):
    u, err = require(request)
    if err:
        return err
    tid, cfg, terr = _resolve_target(target)
    if terr:
        return terr
    if cfg and cfg.get("instabox"):
        return await asyncio.to_thread(_ib_list, cfg, tid, path)
    if cfg:
        return await asyncio.to_thread(_remote_list, cfg, tid, path)
    real = _safe_home_path(path)
    if not real:
        return JSONResponse({"error": "路径不允许（只能浏览 home 目录内）"}, status_code=403)
    if not os.path.isdir(real):
        return JSONResponse({"error": "不是目录"}, status_code=400)
    entries = []
    try:
        names = sorted(os.listdir(real), key=lambda n: (not os.path.isdir(os.path.join(real, n)), n.lower()))
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    for name in names[:500]:
        p = os.path.join(real, name)
        try:
            st = os.lstat(p)
            is_dir = os.path.isdir(p)
            entries.append({
                "name": name, "dir": is_dir,
                "path": os.path.relpath(p, HOME),
                "size": None if is_dir else st.st_size,
                "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
                "secret": _is_secret_path(os.path.realpath(p)),
            })
        except Exception:
            entries.append({"name": name, "dir": False, "path": os.path.relpath(p, HOME),
                            "size": None, "mtime": "", "secret": True})
    parent = os.path.relpath(os.path.dirname(real), HOME) if real != os.path.realpath(HOME) else None
    return {"path": os.path.relpath(real, HOME), "parent": parent, "entries": entries}

@app.get("/api/files/download")
async def api_file_download(request: Request, path: str = "", target: str = "local"):
    u, err = require(request)
    if err:
        return err
    tid, cfg, terr = _resolve_target(target)
    if terr:
        return terr
    if cfg and cfg.get("instabox"):
        return JSONResponse({"error": "Instabox 目标文件页仅支持浏览列表，写/下载请用命令窗口或 Instabox 页 exec"}, status_code=400)
    if cfg:
        return await asyncio.to_thread(_remote_download, cfg, tid, path)
    real = _safe_home_path(path)
    if not real:
        return JSONResponse({"error": "路径不允许"}, status_code=403)
    if _is_secret_path(real):
        return JSONResponse({"error": "密钥/配置文件不允许下载"}, status_code=403)
    if not os.path.isfile(real):
        return JSONResponse({"error": "文件不存在"}, status_code=404)
    if os.path.getsize(real) > 50 * 1024 * 1024:
        return JSONResponse({"error": "文件超过 50MB，不通过面板下载"}, status_code=413)
    return FileResponse(real, filename=os.path.basename(real))


# ---- 文件管理写操作（标准文件管理器）：严格白名单 + 密钥保护 ----
from fastapi import UploadFile, File, Form
import shutil

def _file_guard(path, write=False):
    """返回 (real, error_response)。密钥文件/目录禁止读/写/删/下载。"""
    real = _safe_home_path(path)
    if not real:
        return None, JSONResponse({"error": "路径不允许（只能在 home 目录内）"}, status_code=403)
    if _is_secret_path(real):
        return None, JSONResponse({"error": "密钥/配置文件受保护，不允许此操作"}, status_code=403)
    return real, None

def _valid_name(name):
    name = str(name or "").strip()
    if not name or name in (".", "..") or "/" in name or "\\" in name or "\x00" in name or len(name) > 200:
        return None
    if SECRET_NAME_RE.search(name):
        return None
    return name

@app.get("/api/files/read")
async def api_file_read(request: Request, path: str = "", target: str = "local"):
    u, err = require(request)
    if err:
        return err
    tid, cfg, terr = _resolve_target(target)
    if terr:
        return terr
    if cfg and cfg.get("instabox"):
        return JSONResponse({"error": "Instabox 目标文件页仅支持浏览列表，写/下载请用命令窗口或 Instabox 页 exec"}, status_code=400)
    if cfg:
        return await asyncio.to_thread(_remote_read, cfg, tid, path)
    real, err = _file_guard(path)
    if err:
        return err
    if not os.path.isfile(real):
        return JSONResponse({"error": "文件不存在"}, status_code=404)
    size = os.path.getsize(real)
    if size > 512 * 1024:
        return JSONResponse({"error": "文件超过 512KB，不在线预览，请下载"}, status_code=413)
    try:
        with open(real, "rb") as f:
            raw = f.read()
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return JSONResponse({"error": "二进制文件，不支持文本预览"}, status_code=415)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return {"path": os.path.relpath(real, HOME), "name": os.path.basename(real),
            "size": size, "content": text}

@app.post("/api/files/write")
async def api_file_write(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    tid, cfg, terr = _resolve_target(body.get("target", "local"))
    if terr:
        return terr
    if cfg and cfg.get("instabox"):
        return JSONResponse({"error": "Instabox 目标文件页仅支持浏览列表，写/下载请用命令窗口或 Instabox 页 exec"}, status_code=400)
    if cfg:
        return await asyncio.to_thread(_remote_write, cfg, tid,
                                       str(body.get("path", "")), body.get("content"))
    real, err = _file_guard(str(body.get("path", "")), write=True)
    if err:
        return err
    content = body.get("content")
    if not isinstance(content, str):
        return JSONResponse({"error": "内容不能为空"}, status_code=400)
    if len(content.encode("utf-8")) > 512 * 1024:
        return JSONResponse({"error": "内容超过 512KB"}, status_code=413)
    if os.path.isdir(real):
        return JSONResponse({"error": "目标是目录"}, status_code=400)
    if not os.path.isdir(os.path.dirname(real)):
        return JSONResponse({"error": "父目录不存在"}, status_code=400)
    try:
        if os.path.isfile(real):
            shutil.copy2(real, real + ".bak-panel")
        with open(real, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return {"ok": True, "path": os.path.relpath(real, HOME), "size": os.path.getsize(real)}

@app.post("/api/files/upload")
async def api_file_upload(request: Request, dir: str = Form(""), target: str = Form("local"), file: UploadFile = File(None)):
    u, err = require(request)
    if err:
        return err
    tid, cfg, terr = _resolve_target(target)
    if terr:
        return terr
    if cfg:
        if file is None:
            return JSONResponse({"error": "未选择文件"}, status_code=400)
        name = _valid_name(os.path.basename(file.filename or ""))
        if not name:
            return JSONResponse({"error": "文件名不允许"}, status_code=400)
        data = b""
        while True:
            chunk = await file.read(1024 * 256)
            if not chunk:
                break
            data += chunk
            if len(data) > 50 * 1024 * 1024:
                return JSONResponse({"error": "文件超过 50MB"}, status_code=413)
        return await asyncio.to_thread(_remote_upload, cfg, tid, dir or ".", name, data)
    if file is None:
        return JSONResponse({"error": "未选择文件"}, status_code=400)
    real_dir, err = _file_guard(dir or ".", write=True)
    if err:
        return err
    if not os.path.isdir(real_dir):
        return JSONResponse({"error": "目标目录不存在"}, status_code=400)
    name = _valid_name(os.path.basename(file.filename or ""))
    if not name:
        return JSONResponse({"error": "文件名不允许"}, status_code=400)
    dest = os.path.join(real_dir, name)
    if _is_secret_path(dest):
        return JSONResponse({"error": "密钥/配置文件受保护"}, status_code=403)
    total = 0
    tmp = dest + ".uploading-panel"
    try:
        with open(tmp, "wb") as f:
            while True:
                chunk = await file.read(1024 * 256)
                if not chunk:
                    break
                total += len(chunk)
                if total > 50 * 1024 * 1024:
                    f.close(); os.unlink(tmp)
                    return JSONResponse({"error": "文件超过 50MB"}, status_code=413)
                f.write(chunk)
        os.replace(tmp, dest)
    except Exception as e:
        try:
            os.unlink(tmp)
        except Exception:
            pass
        return JSONResponse({"error": str(e)}, status_code=500)
    return {"ok": True, "name": name, "size": total,
            "path": os.path.relpath(dest, HOME)}

@app.post("/api/files/mkdir")
async def api_file_mkdir(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    tid, cfg, terr = _resolve_target(body.get("target", "local"))
    if terr:
        return terr
    if cfg:
        name = _valid_name(body.get("name"))
        if not name:
            return JSONResponse({"error": "文件夹名不允许"}, status_code=400)
        return await asyncio.to_thread(_remote_mkdir, cfg, tid,
                                       str(body.get("dir", "") or "."), name)
    parent, err = _file_guard(str(body.get("dir", "") or "."), write=True)
    if err:
        return err
    name = _valid_name(body.get("name"))
    if not name:
        return JSONResponse({"error": "文件夹名不允许"}, status_code=400)
    dest = os.path.join(parent, name)
    if os.path.exists(dest):
        return JSONResponse({"error": "已存在同名文件/文件夹"}, status_code=409)
    try:
        os.mkdir(dest)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return {"ok": True, "path": os.path.relpath(dest, HOME)}

@app.post("/api/files/rename")
async def api_file_rename(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    tid, cfg, terr = _resolve_target(body.get("target", "local"))
    if terr:
        return terr
    if cfg:
        name = _valid_name(body.get("name"))
        if not name:
            return JSONResponse({"error": "新名称不允许"}, status_code=400)
        return await asyncio.to_thread(_remote_rename, cfg, tid,
                                       str(body.get("path", "")), name)
    real, err = _file_guard(str(body.get("path", "")), write=True)
    if err:
        return err
    if real == os.path.realpath(HOME):
        return JSONResponse({"error": "不能重命名 home 目录"}, status_code=403)
    if not os.path.exists(real):
        return JSONResponse({"error": "文件不存在"}, status_code=404)
    name = _valid_name(body.get("name"))
    if not name:
        return JSONResponse({"error": "新名称不允许"}, status_code=400)
    dest = os.path.join(os.path.dirname(real), name)
    if _is_secret_path(dest):
        return JSONResponse({"error": "目标名称受保护"}, status_code=403)
    if os.path.exists(dest):
        return JSONResponse({"error": "已存在同名文件/文件夹"}, status_code=409)
    try:
        os.rename(real, dest)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return {"ok": True, "path": os.path.relpath(dest, HOME)}

@app.post("/api/files/delete")
async def api_file_delete(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    tid, cfg, terr = _resolve_target(body.get("target", "local"))
    if terr:
        return terr
    if cfg and cfg.get("instabox"):
        return JSONResponse({"error": "Instabox 目标文件页仅支持浏览列表，写/下载请用命令窗口或 Instabox 页 exec"}, status_code=400)
    if cfg:
        return await asyncio.to_thread(_remote_delete, cfg, tid,
                                       str(body.get("path", "")),
                                       bool(body.get("recursive")))
    real, err = _file_guard(str(body.get("path", "")), write=True)
    if err:
        return err
    if real == os.path.realpath(HOME):
        return JSONResponse({"error": "不能删除 home 目录"}, status_code=403)
    if not os.path.lexists(real):
        return JSONResponse({"error": "文件不存在"}, status_code=404)
    recursive = bool(body.get("recursive"))
    try:
        if os.path.isdir(real) and not os.path.islink(real):
            if os.listdir(real) and not recursive:
                return JSONResponse({"error": "文件夹非空，需确认递归删除", "need_recursive": True},
                                    status_code=409)
            # 递归删除前检查目录内是否有密钥文件，有则拒绝整目录删除
            for root, dirs, files in os.walk(real):
                for n in dirs + files:
                    if _is_secret_path(os.path.join(root, n)):
                        return JSONResponse({"error": "文件夹内含受保护的密钥/配置文件，拒绝递归删除"},
                                            status_code=403)
            shutil.rmtree(real)
        else:
            os.unlink(real)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return {"ok": True}

TERM_COMMANDS = {
    "ps": ["ps", "-eo", "pid,etimes,%cpu,%mem,args"],
    "df": ["df", "-h"], "free": ["free", "-m"], "uptime": ["uptime"],
    "whoami": ["whoami"], "date": ["date"], "hostname": ["hostname"],
    "ss": ["ss", "-tlnp"], "ls": None,  # ls 单独处理路径
}

@app.post("/api/terminal")
async def api_terminal(request: Request):
    """只读命令白名单终端：无 shell、无管道/重定向，输出截断。"""
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    tid, cfg, terr = _resolve_target(body.get("target", "local"))
    if terr:
        return terr
    if cfg and cfg.get("instabox"):
        return await asyncio.to_thread(_ib_terminal, cfg, tid,
                                       str(body.get("cmd", "")))
    if cfg:
        return await asyncio.to_thread(_remote_terminal, cfg, tid,
                                       str(body.get("cmd", "")))
    cmdline = str(body.get("cmd", "")).strip()
    if not cmdline or len(cmdline) > 200 or re.search(r"[;&|<>`$\\\n\r]", cmdline):
        return JSONResponse({"error": "命令不允许（白名单只读命令，无管道/重定向）"}, status_code=403)
    try:
        parts = shlex.split(cmdline)
    except Exception:
        return JSONResponse({"error": "命令解析失败"}, status_code=400)
    name = parts[0] if parts else ""
    if name not in TERM_COMMANDS:
        return JSONResponse({"error": f"不在白名单内。可用: {', '.join(sorted(TERM_COMMANDS))}（ls 可带 home 内路径）"},
                            status_code=403)
    if name == "ls":
        target = _safe_home_path(parts[1] if len(parts) > 1 else "")
        if not target:
            return JSONResponse({"error": "ls 路径只能在 home 内"}, status_code=403)
        if any(p in SECRET_DIRS for p in os.path.relpath(target, HOME).split(os.sep)):
            return JSONResponse({"error": "密钥目录不允许列出"}, status_code=403)
        argv = ["ls", "-la", target]
    else:
        if len(parts) > 1:
            return JSONResponse({"error": "该命令不接受参数"}, status_code=403)
        argv = TERM_COMMANDS[name]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=15, cwd=HOME)
        out = (r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")
        # 脱敏：cloudflared token 等长串
        out = re.sub(r"(--token\s+)\S+", r"\1***", out)
        return {"cmd": cmdline, "rc": r.returncode, "output": out[:20000]}
    except subprocess.TimeoutExpired:
        return JSONResponse({"error": "命令超时（15 秒）"}, status_code=504)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)

def _fmt_ts(v):
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(float(v))) if v else ""
    except Exception:
        return ""

@app.get("/api/notify")
async def api_notify(request: Request):
    u, err = require(request)
    if err:
        return err
    notify = _mask_json("notify.json") or {}
    g = notify.get("gotify") or {}
    e = notify.get("edgeone") or {}
    svc = services_status()["services"]
    gotify_running = any(s["running"] for s in svc if s["pattern"] == "gotify")
    return {"gotify": {"enabled": bool(g.get("enabled")), "url": g.get("url", ""),
                       "local_url": g.get("local_url", ""), "priority": g.get("priority"),
                       "token_set": bool(g.get("token")),
                       "client_token_set": bool(g.get("client_token")),
                       "running": gotify_running},
            "edgeone": {"enabled": bool(e.get("enabled")), "zone_set": bool(e.get("zone_id")),
                        "secret_set": bool(e.get("secret_key")), "note": e.get("note", "")}}

@app.get("/api/tools")
async def api_tools(request: Request):
    u, err = require(request)
    if err:
        return err
    tools = _mask_json("tools.json") or {}
    mcp = _mask_json("mcp.json") or {}
    # tools.py 里已接入的外部服务（只列名称，状态需各自凭据，未逐一探测）
    known = ["Supabase", "Reducto", "Wasmer", "FreeTTS", "Render", "Upstash", "CockroachDB",
             "Turso", "n8n", "Freestyle", "Instabox", "Lightning", "Modal", "Daytona",
             "PandaStack", "Simular", "Cloady", "Solare"]
    return {"supabase_url_set": bool(tools.get("supabase_url")),
            "mcp": {"port": mcp.get("port"), "path": mcp.get("path", ""),
                    "public_url": mcp.get("public_url", ""), "token_set": bool(mcp.get("token"))},
            "integrations": known,
            "note": "旧 tools.py 已接入的服务清单（只读）；各服务实时状态沿用旧配置凭据，未在此逐一探测。"}

@app.get("/api/gpu")
async def api_gpu(request: Request):
    u, err = require(request)
    if err:
        return err
    gpu = _mask_json("gpu.json") or {}
    jobs = _mask_json("gpu_jobs.json") or {}
    nodes = []
    for nid, n in (gpu.get("nodes") or {}).items():
        if not isinstance(n, dict):
            continue
        g = n.get("gpu") or {}
        nodes.append({"id": nid, "label": n.get("label", nid), "platform": n.get("platform", ""),
                      "host": n.get("host", ""), "url": n.get("url", ""),
                      "last_seen": _fmt_ts(n.get("last_seen")),
                      "worker_version": n.get("worker_version", ""),
                      "tunnel_error": str(n.get("tunnel_error") or "")[:200],
                      "jobs_running": n.get("jobs_running"),
                      "gpu": {k: g.get(k) for k in ("name", "mem_total_mb", "mem_used_mb",
                              "mem_free_mb", "util", "temp", "power_w", "driver")}})
    job_list = []
    for nid, js in (jobs.get("nodes") or {}).items():
        if isinstance(js, dict):
            for jid, j in js.items():
                if isinstance(j, dict):
                    job_list.append({"node": nid, "id": j.get("id", jid), "name": j.get("name", ""),
                                     "status": j.get("status", ""), "rc": j.get("rc"),
                                     "started": _fmt_ts(j.get("started")),
                                     "ended": _fmt_ts(j.get("ended")),
                                     "log_tail": str(j.get("log_tail") or "")[-500:]})
    job_list.sort(key=lambda x: x["started"], reverse=True)
    return {"active": gpu.get("active", ""), "nodes": nodes, "jobs": job_list[:50]}

@app.get("/api/sandbox")
async def api_sandbox(request: Request):
    u, err = require(request)
    if err:
        return err
    inv = load_inventory()
    watch = _mask_json("solare_watch_state.json") or {}
    ssh_hosts = _mask_json("ssh_hosts.json") or {}
    servers = []
    for sid, v in (inv.get("servers") or {}).items():
        if isinstance(v, dict):
            servers.append({"id": sid, "name": v.get("name", ""), "account": v.get("account", ""),
                            "sw": v.get("sw", ""), "node": v.get("node", ""),
                            "addr": v.get("addr", ""), "local": bool(v.get("local")),
                            "cpu": v.get("cpu"), "ram": v.get("ram"), "disk": v.get("disk"),
                            "watched": sid in watch,
                            "ssh": ({"host": ssh_hosts[sid].get("host", ""),
                                     "port": ssh_hosts[sid].get("port"),
                                     "user": ssh_hosts[sid].get("user", "")}
                                    if isinstance(ssh_hosts.get(sid), dict) else None)})
    return {"servers": servers,
            "accounts": [{"id": a.get("id"), "email": a.get("email", ""),
                          "plan": a.get("plan", "")} for a in inv.get("accounts", [])
                         if isinstance(a, dict)],
            "note": "Sandbox/容器只读列表（旧总览+巡检+SSH 配置适配）；启停等操作请在 Solare 账号页打开对应面板。"}

@app.get("/api/cloudflare")
async def api_cloudflare(request: Request):
    u, err = require(request)
    if err:
        return err
    tunnels = []
    exe = os.path.join(HOME, "bin", "cloudflared")
    if os.path.isfile(exe):
        try:
            r = subprocess.run([exe, "tunnel", "list"], capture_output=True, text=True, timeout=20)
            for line in r.stdout.splitlines():
                m = re.match(r"^([0-9a-f-]{36})\s+(\S+)\s+(\S+)\s*(.*)$", line.strip())
                if m:
                    tunnels.append({"id": m.group(1), "name": m.group(2),
                                    "created": m.group(3), "connections": m.group(4).strip()})
        except Exception:
            pass
    routes = []
    yml = os.path.join(HOME, ".cloudflared", "panel-v3.yml")
    try:
        with open(yml, encoding="utf-8") as f:
            for line in f:
                m = re.search(r"hostname:\s*(\S+)", line)
                if m:
                    routes.append({"hostname": m.group(1), "tunnel": "solare-panel-local",
                                   "service": "http://localhost:8080"})
    except Exception:
        pass
    svc = services_status()["services"]
    cf_procs = [p for s in svc if s["pattern"] == "cloudflared" for p in s["procs"]]
    return {"tunnels": tunnels, "panel_routes": routes,
            "cloudflared_procs": len(cf_procs),
            "note": "只读展示；旧隧道 solare-panel 的其他域名（gotify/mcp/opencode 等）仍由旧隧道+美国机器副本服务，未改动。"}

@app.get("/api/ops")
async def api_ops(request: Request):
    u, err = require(request)
    if err:
        return err
    dirs = []
    for name in ("panel_v3", "panel_ui", "pylib", "bin", ".panel", "archive", "repo-solare", "from-103"):
        p = os.path.join(HOME, name)
        if os.path.isdir(p):
            try:
                r = subprocess.run(["du", "-sh", p], capture_output=True, text=True, timeout=20)
                dirs.append({"name": name, "size": r.stdout.split()[0] if r.stdout else "?"})
            except Exception:
                dirs.append({"name": name, "size": "?"})
    return {"system": system_info(), "services": services_status()["services"], "dirs": dirs}

def _oauth_settings(conf, provider):
    cid = str(conf.get(f"{provider}_client_id") or "").strip()
    sec = str(conf.get(f"{provider}_client_secret") or "").strip()
    raw = str(conf.get(f"{provider}_allowed") or "").replace(";", ",").replace("\n", ",")
    allowed = [x.strip().lower().lstrip("@") for x in raw.split(",") if x.strip()]
    enabled = bool(conf.get(f"{provider}_enabled", True))
    return {"client_id": cid, "client_secret": sec, "allowed": allowed, "enabled": enabled,
            "configured": bool(cid and sec), "active": bool(cid and sec and enabled and allowed)}

OAUTH_PROVIDERS = {
    "google": {"label": "Google", "auth": "https://accounts.google.com/o/oauth2/v2/auth",
               "token": "https://oauth2.googleapis.com/token", "scope": "openid email profile"},
    "github": {"label": "GitHub", "auth": "https://github.com/login/oauth/authorize",
               "token": "https://github.com/login/oauth/access_token", "scope": "read:user user:email"},
    "gitee": {"label": "Gitee", "auth": "https://gitee.com/oauth/authorize",
              "token": "https://gitee.com/oauth/token", "scope": "user_info"},
}

@app.get("/api/oauth/status")
async def api_oauth_status():
    try:
        conf = load_conf()
    except Exception:
        conf = {}
    return {"providers": {p: {"label": v["label"],
                              "active": _oauth_settings(conf, p)["active"],
                              "configured": _oauth_settings(conf, p)["configured"],
                              "enabled": _oauth_settings(conf, p)["enabled"]}
                          for p, v in OAUTH_PROVIDERS.items()}}

def _oauth_state(provider):
    conf = load_conf()
    payload = base64.urlsafe_b64encode(json.dumps(
        {"p": provider, "exp": int(time.time()) + 600,
         "n": secrets.token_hex(8)}).encode()).decode().rstrip("=")
    return payload + "." + _sign(payload, str(conf.get("session_key", "")))

def _oauth_state_ok(provider, state):
    if not state or "." not in state:
        return False
    payload, sig = state.rsplit(".", 1)
    try:
        conf = load_conf()
        if not hmac.compare_digest(_sign(payload, str(conf.get("session_key", ""))), sig):
            return False
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return data.get("p") == provider and float(data.get("exp", 0)) > time.time()
    except Exception:
        return False

def _http_json(url, data=None, headers=None, timeout=25):
    req = urllib.request.Request(url, data=data, headers=headers or {},
                                 method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")
        except Exception:
            return e.code, {}
    except Exception:
        return 0, {}

def _oauth_identity(provider, code):
    """返回 (identities 集合, 显示名)；失败返回 (None, 错误信息)。不记录 token。"""
    conf = load_conf()
    s = _oauth_settings(conf, provider)
    redirect = f"{PANEL_PUBLIC_URL}/auth/{provider}/callback"
    form = {"code": code, "client_id": s["client_id"],
            "client_secret": s["client_secret"], "redirect_uri": redirect}
    if provider in ("google", "gitee"):
        form["grant_type"] = "authorization_code"
    status, j = _http_json(OAUTH_PROVIDERS[provider]["token"],
                           data=urllib.parse.urlencode(form).encode(),
                           headers={"Accept": "application/json",
                                    "Content-Type": "application/x-www-form-urlencoded",
                                    "User-Agent": "solare-panel"})
    if provider == "google":
        idt = j.get("id_token") if isinstance(j, dict) else None
        if status != 200 or not idt:
            return None, "Google 换取令牌失败"
        vs, vj = _http_json("https://oauth2.googleapis.com/tokeninfo?id_token=" +
                            urllib.parse.quote(idt))
        if vs != 200 or str(vj.get("aud")) != s["client_id"]:
            return None, "Google id_token 校验失败"
        if str(vj.get("email_verified")).lower() not in ("true", "1"):
            return None, "Google 邮箱未验证"
        email = str(vj.get("email") or "").lower()
        return {email}, vj.get("name") or email
    tok = j.get("access_token") if isinstance(j, dict) else None
    if status != 200 or not tok:
        return None, f"{OAUTH_PROVIDERS[provider]['label']} 换取令牌失败"
    if provider == "github":
        hs = {"Accept": "application/vnd.github+json", "Authorization": "Bearer " + tok,
              "User-Agent": "solare-panel", "X-GitHub-Api-Version": "2022-11-28"}
        us, uj = _http_json("https://api.github.com/user", headers=hs)
        if us != 200 or not uj.get("login"):
            return None, "读取 GitHub 用户信息失败"
        ids = {str(uj["login"]).lower()}
        es, ej = _http_json("https://api.github.com/user/emails", headers=hs)
        if es == 200 and isinstance(ej, list):
            for e in ej:
                if isinstance(e, dict) and e.get("verified") and e.get("email"):
                    ids.add(str(e["email"]).lower())
        return ids, uj.get("name") or uj["login"]
    us, uj = _http_json("https://gitee.com/api/v5/user?access_token=" + urllib.parse.quote(tok),
                        headers={"Accept": "application/json", "User-Agent": "solare-panel"})
    if us != 200 or not uj.get("login"):
        return None, "读取 Gitee 用户信息失败"
    ids = {str(uj["login"]).lower()}
    if uj.get("email"):
        ids.add(str(uj["email"]).lower())
    return ids, uj.get("name") or uj["login"]

@app.get("/auth/{provider}")
async def oauth_start(provider: str):
    if provider not in OAUTH_PROVIDERS:
        return JSONResponse({"error": "unknown provider"}, status_code=404)
    conf = load_conf()
    s = _oauth_settings(conf, provider)
    if not s["active"]:
        return HTMLResponse(_auth_msg("该登录方式未配置或未启用，请用密码登录。"), status_code=400)
    q = {"client_id": s["client_id"],
         "redirect_uri": f"{PANEL_PUBLIC_URL}/auth/{provider}/callback",
         "response_type": "code", "scope": OAUTH_PROVIDERS[provider]["scope"],
         "state": _oauth_state(provider)}
    if provider == "google":
        q.update({"prompt": "select_account", "access_type": "online"})
    if provider == "github":
        q["allow_signup"] = "false"
    return RedirectResponse(OAUTH_PROVIDERS[provider]["auth"] + "?" + urllib.parse.urlencode(q),
                            status_code=302)

def _auth_msg(text):
    import html as _h
    return ("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>Solare 面板</title></head>"
            "<body style='background:radial-gradient(900px 600px at 50% -10%,#16301f 0%,#0b1220 55%);color:#e5edf7;font-family:system-ui;"
            "display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0'>"
            f"<div style='text-align:center;padding:24px'><p>{_h.escape(text)}</p>"
            "<a href='/login' style='color:#22c55e'>返回登录</a></div></body></html>")

@app.get("/auth/{provider}/callback")
async def oauth_callback(provider: str, code: str = "", state: str = "", error: str = ""):
    if provider not in OAUTH_PROVIDERS:
        return JSONResponse({"error": "unknown provider"}, status_code=404)
    if error or not code:
        return HTMLResponse(_auth_msg("授权已取消或失败，请重新登录。"), status_code=400)
    if not _oauth_state_ok(provider, state):
        return HTMLResponse(_auth_msg("登录状态已过期，请重新登录。"), status_code=400)
    conf = load_conf()
    s = _oauth_settings(conf, provider)
    if not s["active"]:
        return HTMLResponse(_auth_msg("该登录方式未启用。"), status_code=400)
    import asyncio
    ids, info = await asyncio.to_thread(_oauth_identity, provider, code)
    if not ids:
        return HTMLResponse(_auth_msg(str(info)), status_code=401)
    if not (ids & set(s["allowed"])):
        return HTMLResponse(_auth_msg("这个账号不在允许名单内。"), status_code=403)
    resp = RedirectResponse("/", status_code=302)
    resp.set_cookie(COOKIE, make_session(str(conf.get("user", ""))),
                    max_age=SESSION_TTL, httponly=True, samesite="lax", path="/")
    return resp

@app.get("/api/security")
async def api_security(request: Request):
    u, err = require(request)
    if err:
        return err
    conf = load_conf()
    return {"user": conf.get("user", ""), "totp_set": bool(conf.get("totp_secret")),
            "password_set": bool(conf.get("password") or conf.get("pass_hash")),
            "oauth": {p: {"label": v["label"], "enabled": _oauth_settings(conf, p)["enabled"],
                          "configured": _oauth_settings(conf, p)["configured"],
                          "active": _oauth_settings(conf, p)["active"],
                          "allowed_count": len(_oauth_settings(conf, p)["allowed"]),
                          "callback": f"{PANEL_PUBLIC_URL}/auth/{p}/callback"}
                      for p, v in OAUTH_PROVIDERS.items()}}

@app.post("/api/security/password")
async def api_change_password(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    old, new = str(body.get("old", "")), str(body.get("new", ""))
    if len(new) < 8:
        return JSONResponse({"error": "新密码至少 8 位"}, status_code=400)
    conf = load_conf()
    if not check_password(conf, old):
        return JSONResponse({"error": "旧密码不对"}, status_code=401)
    backup = CONF_PATH + ".bak-pwchange-" + time.strftime("%Y%m%d%H%M%S")
    with open(CONF_PATH, "rb") as fsrc, open(backup, "wb") as fdst:
        fdst.write(fsrc.read())
    os.chmod(backup, 0o600)
    salt = secrets.token_bytes(16)
    conf["pass_salt"] = salt.hex()
    conf["pass_hash"] = hashlib.pbkdf2_hmac("sha256", new.encode(), salt, 120000).hex()
    conf["password"] = ""
    tmp = CONF_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(conf, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CONF_PATH)
    return {"ok": True, "detail": "密码已更新（旧配置已备份）"}


# ---------------------------------------------------------------- AI Agent
# 轻量 AI Agent 工具：聊天走自建免费网关 llm.example.com（free-agent/free-fast，
# key 在 ~/.panel/llm-gateway.key，600，运行时读取）；执行任务走 Clixad CLI
# headless 只读模式（clixad -p）。Clixad 免费额度只在交互式带广告行/网页聊天
# 可用，无广告行时报 Out of credits，界面如实提示。与 dsh-edge 共享同一网关。
AGENT_CONF_PATH = os.path.join(PANEL_DIR, "agent_config.json")
AGENT_HIST_PATH = os.path.join(PANEL_DIR, "agent_history.json")
LLM_KEY_PATH = os.path.join(PANEL_DIR, "llm-gateway.key")
LLM_BASE = os.environ.get("PANEL_LLM_BASE", "https://llm.example.com/v1")
CLIXAD_BIN = os.path.join(HOME, ".npm-global", "bin", "clixad")
AGENT_MODELS = [
    {"id": "free-agent", "label": "free-agent（免费网关）", "source": "gateway", "free": True},
    {"id": "free-fast", "label": "free-fast（免费网关·快）", "source": "gateway", "free": True},
    {"id": "gemini-2.5-flash-lite", "label": "gemini-2.5-flash-lite（Clixad 默认）", "source": "clixad", "free": False},
    {"id": "claude-haiku-5.5", "label": "claude-haiku-5.5（Clixad·免费额度）", "source": "clixad", "free": True},
    {"id": "deepseek-v4.1-flash", "label": "deepseek-v4.1-flash（Clixad·免费额度）", "source": "clixad", "free": True},
    {"id": "gpt-5-nano", "label": "gpt-5-nano（Clixad·需积分）", "source": "clixad", "free": False},
    {"id": "glm-5.3-flash", "label": "glm-5.3-flash（Clixad·需积分）", "source": "clixad", "free": False},
    {"id": "gemini-3.5-flash-lite", "label": "gemini-3.5-flash-lite（Clixad·免费额度）", "source": "clixad", "free": True},
]
_agent_lock = __import__("threading").Lock()

def _agent_conf():
    try:
        with open(AGENT_CONF_PATH, encoding="utf-8") as f:
            c = json.load(f)
    except Exception:
        c = {}
    if c.get("model") not in {m["id"] for m in AGENT_MODELS}:
        c["model"] = "free-agent"
    return c

def _agent_save_conf(c):
    os.makedirs(PANEL_DIR, exist_ok=True)
    tmp = AGENT_CONF_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, AGENT_CONF_PATH)

def _agent_history():
    try:
        with open(AGENT_HIST_PATH, encoding="utf-8") as f:
            h = json.load(f)
        return h if isinstance(h, list) else []
    except Exception:
        return []

def _agent_hist_add(item):
    h = _agent_history()
    h.append(item)
    h = h[-100:]
    tmp = AGENT_HIST_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False)
    os.chmod(tmp, 0o600)
    os.replace(tmp, AGENT_HIST_PATH)

def _redact(text):
    text = re.sub(r"(--token\s+)\S+", r"\1***", str(text or ""))
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._\-]{8,}", r"\1***", text)
    text = re.sub(r"\b(sk-[A-Za-z0-9]{8,})\b", "***", text)
    return text

def _run_clixad(args, timeout=30):
    env = dict(os.environ)
    env["CLIXAD_LOCAL_URL"] = LLM_BASE
    env["PATH"] = os.path.join(HOME, ".npm-global", "bin") + ":" + env.get("PATH", "")
    r = subprocess.run([CLIXAD_BIN] + args, capture_output=True, text=True,
                       timeout=timeout, cwd=HOME, env=env)
    return r.returncode, _redact((r.stdout or "") + (("\n" + r.stderr) if r.stderr else ""))

@app.get("/api/agent/status")
async def api_agent_status(request: Request):
    u, err = require(request)
    if err:
        return err
    conf = _agent_conf()
    st = {"models": AGENT_MODELS, "model": conf["model"],
          "gateway": {"base": LLM_BASE, "key_set": os.path.isfile(LLM_KEY_PATH)},
          "clixad": {"installed": os.path.isfile(CLIXAD_BIN)},
          "history": _agent_history()[-30:],
          "dsh": {"url": "https://dsh.example.com", "ok": False, "status": None,
                  "note": "与面板共用同一免费网关 llm.example.com（free-agent/free-fast）与 freegw 车道"}}
    # dsh-edge 健康检查：只看状态码，不带任何凭据；302 跳登录视为正常
    try:
        import urllib.request as _ur
        class _NoRedirect(_ur.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        opener = _ur.build_opener(_NoRedirect)
        req = _ur.Request("https://dsh.example.com/", headers={"User-Agent": "Mozilla/5.0"})
        try:
            with opener.open(req, timeout=10) as resp:
                st["dsh"]["status"] = resp.status
        except Exception as e:
            st["dsh"]["status"] = getattr(e, "code", None)
        st["dsh"]["ok"] = st["dsh"]["status"] in (200, 302, 401, 403)
    except Exception:
        pass
    if st["clixad"]["installed"]:
        try:
            _, ver = _run_clixad(["--version"], timeout=15)
            st["clixad"]["version"] = ver.strip().splitlines()[0][:60] if ver.strip() else ""
            _, who = _run_clixad(["whoami"], timeout=20)
            lines = [x.strip() for x in who.splitlines() if x.strip()]
            st["clixad"]["whoami"] = lines[0][:160] if lines else ""
            st["clixad"]["balance"] = lines[1][:160] if len(lines) > 1 else ""
        except Exception as e:
            st["clixad"]["error"] = str(e)[:200]
    return st

@app.post("/api/agent/chat")
async def api_agent_chat(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    message = str(body.get("message", "")).strip()
    mode = body.get("mode") if body.get("mode") in ("chat", "task") else "chat"
    model = str(body.get("model", "")).strip()
    if model not in {m["id"] for m in AGENT_MODELS}:
        model = _agent_conf()["model"]
    if not message or len(message) > 8000:
        return JSONResponse({"error": "消息为空或过长（上限 8000 字）"}, status_code=400)
    conf = _agent_conf()
    if conf.get("model") != model:
        conf["model"] = model
        _agent_save_conf(conf)
    src = next(m["source"] for m in AGENT_MODELS if m["id"] == model)
    log = [f"$ mode={mode} model={model}"]
    reply, ok = "", False
    if mode == "task" or src == "clixad":
        # 执行任务 / Clixad 模型：headless 只读工具
        if not os.path.isfile(CLIXAD_BIN):
            return JSONResponse({"error": "Clixad CLI 未安装"}, status_code=500)
        # 切 Clixad 默认模型（仅选了 Clixad 模型时；失败不阻断，输出进日志）
        if src == "clixad":
            try:
                rc, out = _run_clixad(["model", model], timeout=20)
                log.append(f"$ clixad model {model}\n{out.strip()[:500]}")
            except Exception as e:
                log.append(f"$ clixad model {model} 失败: {e}")
        else:
            log.append("$ 任务模式使用 Clixad 当前默认模型")
        try:
            with _agent_lock:
                rc, out = _run_clixad(["-p", message], timeout=300)
            log.append(f"$ clixad -p <task> (rc={rc})\n{out[:12000]}")
            reply = out.strip()
            ok = rc == 0 and bool(reply)
            if "Out of credits" in out or "out of credits" in out.lower():
                reply = ("Clixad 免费额度今日已用完或无广告行不可用（Out of credits）。\n"
                         "免费额度只在交互式终端带广告行或网页聊天 app.clixad.io 可用，"
                         "或等次日 00:00 UTC 重置；也可以切回 free-agent 免费网关聊天。\n\n" + out.strip()[:2000])
                ok = False
        except subprocess.TimeoutExpired:
            reply, ok = "执行超时（300 秒）", False
            log.append("$ clixad -p 超时")
    else:
        # 聊天：自建免费网关 OpenAI 兼容接口
        if not os.path.isfile(LLM_KEY_PATH):
            return JSONResponse({"error": "免费网关 key 未配置（~/.panel/llm-gateway.key）"}, status_code=500)
        try:
            with open(LLM_KEY_PATH, encoding="utf-8") as f:
                key = f.read().strip()
            hist = [{"role": x["role"], "content": x["content"]}
                    for x in _agent_history()[-10:] if x.get("mode") == "chat"]
            payload = {"model": model,
                       "messages": [{"role": "system",
                                     "content": "你是 Solare 面板里的轻量 AI 助手，回答简洁清楚。"}]
                       + hist + [{"role": "user", "content": message}],
                       "max_tokens": 2000}
            import urllib.request as _ur, urllib.error as _ue
            req = _ur.Request(LLM_BASE.rstrip("/") + "/chat/completions",
                              data=json.dumps(payload).encode(),
                              headers={"Content-Type": "application/json",
                                       "Authorization": "Bearer " + key,
                                       "User-Agent": "Mozilla/5.0"})
            log.append(f"$ POST {LLM_BASE}/chat/completions model={model}")
            with _ur.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read())
            reply = (data["choices"][0]["message"]["content"] or "").strip()
            ok = bool(reply)
            log.append(f"$ 网关返回 model={data.get('model', model)} chars={len(reply)}")
        except Exception as e:
            detail = ""
            try:
                detail = e.read().decode(errors="replace")[:500]
            except Exception:
                pass
            reply = _redact(f"免费网关请求失败：{e} {detail}").strip()
            log.append("$ " + reply[:500])
    item = {"ts": int(time.time()), "mode": mode, "model": model,
            "role": "user", "content": message}
    _agent_hist_add(item)
    _agent_hist_add({"ts": int(time.time()), "mode": mode, "model": model,
                     "role": "assistant", "content": reply[:8000]})
    return {"ok": ok, "reply": reply, "model": model, "mode": mode,
            "log": "\n".join(log)[:16000]}



# ---------------------------------------------------------------- Instabox
# 两账号（Google/GitHub 为两个独立 instabox 账号）key 存
# ~/.panel/instabox-{google,github}.key（600），运行时读文件注入
# INSTABOX_API_KEY 调用 CLI（~/bin/instabox），绝不回传/打印 key。
# exec 与终端共用只读白名单；电源只做 resume/suspend（确认后），不做删除。
IB_BIN = os.path.join(HOME, "bin", "instabox")
IB_ACCOUNTS = {
    "google": {"provider": "Google", "login": "user@example.com",
               "key_path": os.path.join(PANEL_DIR, "instabox-google.key")},
    "github": {"provider": "GitHub", "login": "github-user",
               "key_path": os.path.join(PANEL_DIR, "instabox-github.key")},
}

def _ib_key(account):
    info = IB_ACCOUNTS.get(str(account or ""))
    if not info:
        return ""
    try:
        with open(info["key_path"], encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""

def _ib_key_set(account):
    return bool(_ib_key(account))

def _ib_run(account, args, timeout=60):
    """返回 (rc, stdout, stderr)。key 只进子进程 env，输出脱敏。"""
    key = _ib_key(account)
    if not key:
        return None, "", "instabox key 未设置"
    if not os.path.isfile(IB_BIN):
        return None, "", "容器里没有 instabox CLI（~/bin/instabox）"
    env = dict(os.environ, INSTABOX_API_KEY=key)
    try:
        r = subprocess.run([IB_BIN] + list(args), capture_output=True,
                           text=True, timeout=timeout, cwd=HOME, env=env)
    except subprocess.TimeoutExpired:
        return None, "", f"instabox 命令超时（{timeout} 秒）"
    except Exception as e:
        return None, "", _redact(f"运行 instabox 失败：{e}")[:300]
    out = _redact(r.stdout or "").replace(key, "***")
    err = _redact(r.stderr or "").replace(key, "***")
    return r.returncode, out, err

def _ib_boxes(account):
    rc, out, err = _ib_run(account, ["ls", "--json"], timeout=45)
    if rc is None:
        return None, err
    if rc != 0:
        return None, (err or out).strip()[:500] or f"instabox ls 退出码 {rc}"
    try:
        d = json.loads(out)
    except Exception:
        return None, "instabox ls 返回的不是有效 JSON"
    items = d if isinstance(d, list) else (
        d.get("machines") or d.get("sandboxes") or d.get("items") or [])
    boxes = []
    for b in items:
        if not isinstance(b, dict):
            continue
        spec = b.get("spec") or {}
        storage = b.get("storage") or {}
        boxes.append({
            "id": b.get("id") or "", "name": b.get("name") or "",
            "state": b.get("state") or "", "desired_state": b.get("desiredState") or "",
            "vcpus": spec.get("vcpus"), "mem_mib": spec.get("memMiB"),
            "disk_gib": storage.get("sizeGiB") or spec.get("persistentDiskGiB"),
            "root_disk_gib": spec.get("rootDiskGiB"),
            "template": (b.get("template") or {}).get("id") or "",
        })
    return boxes, ""

def _ib_status_sync():
    accounts = []
    for aid, info in IB_ACCOUNTS.items():
        boxes, err = _ib_boxes(aid)
        accounts.append({
            "id": aid, "provider": info["provider"], "login": info["login"],
            "key_set": _ib_key_set(aid), "boxes": boxes or [],
            "error": err or "",
        })
    return {"ok": os.path.isfile(IB_BIN), "installed": os.path.isfile(IB_BIN),
            "accounts": accounts,
            "note": "exec 与命令窗口共用只读白名单；电源仅 resume/suspend，不提供删除。"}

@app.get("/api/instabox/status")
async def api_instabox_status(request: Request):
    u, err = require(request)
    if err:
        return err
    return await asyncio.to_thread(_ib_status_sync)

def _ib_check_box(account, box):
    boxes, err = _ib_boxes(account)
    if boxes is None:
        return None, err
    for b in boxes:
        if box in (b["name"], b["id"]):
            return b, ""
    return None, f"该账号下没有 box：{box}"

@app.post("/api/instabox/power")
async def api_instabox_power(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    account = str((body or {}).get("account") or "").strip()
    box = str((body or {}).get("box") or "").strip()
    action = str((body or {}).get("action") or "").strip()
    if account not in IB_ACCOUNTS:
        return JSONResponse({"error": "未知 instabox 账号"}, status_code=400)
    if action not in ("resume", "suspend"):
        return JSONResponse({"error": "只支持 resume / suspend"}, status_code=400)
    if not (body or {}).get("confirm"):
        return JSONResponse({"error": "电源操作需确认（confirm:true）"},
                            status_code=400)
    def run():
        found, e = _ib_check_box(account, box)
        if not found:
            return JSONResponse({"error": e}, status_code=400)
        rc, out, err2 = _ib_run(account, [action, found["name"]], timeout=120)
        if rc is None:
            return JSONResponse({"error": err2}, status_code=502)
        if rc != 0:
            return JSONResponse(
                {"error": (err2 or out).strip()[:500] or f"退出码 {rc}"},
                status_code=502)
        return {"ok": True, "account": account, "box": found["name"],
                "action": action, "output": (out or err2).strip()[:2000]}
    return await asyncio.to_thread(run)

def _ib_terminal(cfg, tid, cmdline):
    """instabox exec 只读白名单终端（同 TERM_COMMANDS，ls 限 home 相对路径）。"""
    account, box = cfg.get("instabox", ""), cfg.get("box", "")
    cmdline = str(cmdline or "").strip()
    if not cmdline or len(cmdline) > 200 or re.search(r"[;&|<>`$\\\n\r]", cmdline):
        return JSONResponse({"error": "命令不允许（白名单只读命令，无管道/重定向）"},
                            status_code=403)
    try:
        parts = shlex.split(cmdline)
    except Exception:
        return JSONResponse({"error": "命令解析失败"}, status_code=400)
    name = parts[0] if parts else ""
    if name not in TERM_COMMANDS:
        return JSONResponse(
            {"error": f"不在白名单内。可用: {', '.join(sorted(TERM_COMMANDS))}（ls 可带 home 内相对路径）"},
            status_code=403)
    if name == "ls":
        rel = _remote_rel(parts[1] if len(parts) > 1 else "")
        if rel is None:
            return JSONResponse({"error": "ls 路径只能在 home 内（相对路径）"},
                                status_code=403)
        if any(p in SECRET_DIRS for p in rel.split("/") if p):
            return JSONResponse({"error": "密钥目录不允许列出"}, status_code=403)
        argv = ["ls", "-la", ("~/" + rel) if rel else "~"]
        # ~ 需 shell 展开：用 bash -lc 单字符串（路径已校验无特殊字符集外内容）
        if not re.fullmatch(r"[A-Za-z0-9._/-]*", rel):
            return JSONResponse({"error": "ls 路径含不允许的字符"}, status_code=403)
        shell = "ls -la " + (("~/" + rel) if rel else "~")
        args = ["exec", box, "--timeout", "20", "--json", "--", shell]
    else:
        if len(parts) > 1:
            return JSONResponse({"error": "该命令不接受参数"}, status_code=403)
        args = ["exec", box, "--timeout", "20", "--json", "--"] + list(TERM_COMMANDS[name])
    rc, out, err = _ib_run(account, args, timeout=60)
    if rc is None:
        return JSONResponse({"error": err}, status_code=502)
    text, exit_code = out, rc
    try:
        d = json.loads(out)
        if isinstance(d, dict) and "stdout" in d:
            text = (d.get("stdout") or "") + (
                ("\n" + d["stderr"]) if d.get("stderr") else "")
            exit_code = d.get("exitCode", rc)
    except Exception:
        text = out + (("\n" + err) if err else "")
    text = re.sub(r"(--token\s+)\S+", r"\1***", text)
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._\-]{8,}", r"\1***", text)
    return {"cmd": cmdline, "target": tid, "rc": exit_code,
            "output": text[:20000]}

def _ib_list(cfg, tid, path):
    """文件页浏览：exec python 列 home 相对目录，密钥文件只显示名字。"""
    rel = _remote_rel(path)
    if rel is None:
        return JSONResponse({"error": "路径不允许（只能浏览 home 内相对路径）"},
                            status_code=403)
    if any(p in SECRET_DIRS for p in rel.split("/") if p):
        return JSONResponse({"error": "密钥目录不允许列出"}, status_code=403)
    script = (
        "import os,json,time\n"
        "home=os.path.expanduser('~')\n"
        f"rel={rel!r}\n"
        "d=os.path.join(home,rel) if rel else home\n"
        "out=[]\n"
        "for n in sorted(os.listdir(d))[:500]:\n"
        " p=os.path.join(d,n)\n"
        " try:\n"
        "  st=os.lstat(p); isdir=os.path.isdir(p)\n"
        "  out.append({'name':n,'dir':isdir,'size':None if isdir else st.st_size,"
        "'mtime':time.strftime('%Y-%m-%d %H:%M',time.localtime(st.st_mtime))})\n"
        " except Exception:\n"
        "  out.append({'name':n,'dir':False,'size':None,'mtime':''})\n"
        "print(json.dumps(out))\n")
    rc, out, err = _ib_run(cfg.get("instabox", ""),
                           ["exec", cfg.get("box", ""), "--timeout", "20",
                            "--json", "--", "python3", "-c", script],
                           timeout=60)
    if rc is None:
        return JSONResponse({"error": err}, status_code=502)
    try:
        d = json.loads(out)
        entries = json.loads(d.get("stdout") or "[]")
        if d.get("exitCode"):
            raise ValueError((d.get("stderr") or "")[:300])
    except Exception as e:
        return JSONResponse(
            {"error": f"列目录失败（box 可能未运行）：{e}"[:400]},
            status_code=502)
    for e in entries:
        e["path"] = (rel + "/" + e["name"]) if rel else e["name"]
        e["secret"] = _is_secret_rel(e["path"])
    entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
    parent = rel.rsplit("/", 1)[0] if "/" in rel else ("" if rel else None)
    return {"path": rel, "parent": parent, "entries": entries, "target": tid,
            "note": "Instabox 文件页仅浏览列表；写/下载请用命令窗口或 Instabox 页 exec"}

@app.post("/api/instabox/exec")
async def api_instabox_exec(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    account = str((body or {}).get("account") or "").strip()
    box = str((body or {}).get("box") or "").strip()
    if account not in IB_ACCOUNTS:
        return JSONResponse({"error": "未知 instabox 账号"}, status_code=400)
    def run():
        found, e = _ib_check_box(account, box)
        if not found:
            return JSONResponse({"error": e}, status_code=400)
        return _ib_terminal({"instabox": account, "box": found["name"]},
                            f"instabox-{account}-{found['name']}",
                            str((body or {}).get("cmd", "")))
    return await asyncio.to_thread(run)

# ---------------------------------------------------------------- OpenHands
# uv tool 安装的 OpenHands CLI（~/.local/bin/openhands，SDK 1.21.0；上游漏
# authlib 依赖，安装时 --with authlib 补齐）。模型走自建免费网关
# https://llm.example.com/v1（openai/free-agent），key 运行时读
# ~/.panel/llm-gateway.key 注入 LLM_API_KEY，绝不回传/打印；不用
# OpenRouter / Workers AI。headless 自动批准会改文件：执行必须 confirm:true，
# 工作目录限 home 内，默认专用 ~/openhands-workspace。
OH_BIN = os.path.join(HOME, ".local", "bin", "openhands")
OH_HIST_PATH = os.path.join(PANEL_DIR, "openhands_history.json")
OH_DEFAULT_WS = os.path.join(HOME, "openhands-workspace")

def _oh_version():
    if not os.path.isfile(OH_BIN):
        return ""
    try:
        env = dict(os.environ, OPENHANDS_SUPPRESS_BANNER="1")
        r = subprocess.run([OH_BIN, "--version"], capture_output=True,
                           text=True, timeout=60, cwd=HOME, env=env)
        out = _redact(((r.stdout or "") + (r.stderr or "")).strip())
        for line in out.splitlines():
            if "OpenHands" in line or "openhands" in line.lower():
                return line.strip()[:120]
        return out.splitlines()[0][:120] if out else ""
    except Exception:
        return ""

def _oh_workdirs():
    dirs = []
    try:
        os.makedirs(OH_DEFAULT_WS, exist_ok=True)
    except Exception:
        pass
    for name in sorted(os.listdir(HOME)):
        p = os.path.join(HOME, name)
        if os.path.isdir(p) and not name.startswith("."):
            dirs.append(name)
    if "openhands-workspace" not in dirs:
        dirs.insert(0, "openhands-workspace")
    return dirs

def _oh_history():
    try:
        with open(OH_HIST_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, list) else []
    except Exception:
        return []

def _oh_hist_add(item):
    hist = (_oh_history() + [item])[-50:]
    tmp = OH_HIST_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False)
    os.chmod(tmp, 0o600)
    os.replace(tmp, OH_HIST_PATH)

@app.get("/api/openhands/status")
async def api_openhands_status(request: Request):
    u, err = require(request)
    if err:
        return err
    return {"ok": os.path.isfile(OH_BIN), "installed": os.path.isfile(OH_BIN),
            "version": _oh_version(), "model": "openai/free-agent",
            "base_url": "https://llm.example.com/v1",
            "key_set": os.path.isfile(LLM_KEY_PATH),
            "cloud": {"url": "https://app.all-hands.dev",
                      "login": "GitHub github-user",
                      "model": "openhands/deepseek-v4.1-flash (free)",
                      "note": "平台免费沙盒，余额 $0 可用，不耗自有网关；"
                              "不要把网关 key 填进 Cloud，不要充值"},
            "workdirs": _oh_workdirs(), "default_workdir": "openhands-workspace",
            "history": _oh_history()[-20:]}

@app.post("/api/openhands/run")
async def api_openhands_run(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    task = str((body or {}).get("task") or "").strip()[:4000]
    workdir = str((body or {}).get("workdir") or "openhands-workspace").strip()
    if not task:
        return JSONResponse({"ok": False, "error": "任务不能为空"}, status_code=400)
    if not (body or {}).get("confirm"):
        return JSONResponse(
            {"ok": False, "error": "OpenHands headless 会自动批准并可能修改文件，"
                                   "请确认后再执行（confirm:true）"},
            status_code=400)
    if workdir not in _oh_workdirs():
        return JSONResponse({"ok": False, "error": "工作目录不在允许列表内"},
                            status_code=400)
    if not os.path.isfile(OH_BIN):
        return {"ok": False, "error": "容器里没有安装 OpenHands CLI"}
    key = ""
    try:
        with open(os.path.join(PANEL_DIR, "llm-gateway.key"), encoding="utf-8") as f:
            key = f.read().strip()
    except Exception:
        pass
    if not key:
        return {"ok": False, "error": "免费网关 key 未设置（~/.panel/llm-gateway.key）"}
    cwd = os.path.join(HOME, workdir)
    os.makedirs(cwd, exist_ok=True)
    env = dict(os.environ, OPENHANDS_SUPPRESS_BANNER="1",
               LLM_MODEL="openai/free-agent",
               LLM_BASE_URL="https://llm.example.com/v1", LLM_API_KEY=key)
    started = int(time.time())
    try:
        r = subprocess.run(
            [OH_BIN, "--headless", "--json", "--override-with-envs", "-t", task],
            capture_output=True, text=True, timeout=600, cwd=cwd, env=env)
        out = _redact(((r.stdout or "") + "\n" + (r.stderr or "")).strip())
        if key:
            out = out.replace(key, "***")
        ok = r.returncode == 0
        result = {"ok": ok, "exit_code": r.returncode, "workdir": workdir,
                  "task": task, "output": out[-16000:],
                  "seconds": int(time.time()) - started}
    except subprocess.TimeoutExpired as e:
        out = _redact(((e.stdout or b"").decode("utf-8", "replace")
                       if isinstance(e.stdout, bytes) else (e.stdout or "")))
        result = {"ok": False, "error": "执行超时（600 秒上限）",
                  "workdir": workdir, "task": task, "output": out[-16000:],
                  "seconds": int(time.time()) - started}
    except Exception as e:
        result = {"ok": False, "error": _redact(f"执行失败：{e}"),
                  "workdir": workdir, "task": task, "output": "",
                  "seconds": int(time.time()) - started}
    _oh_hist_add({"ts": started, "task": task, "workdir": workdir,
                  "ok": bool(result.get("ok")),
                  "seconds": result.get("seconds"),
                  "output_tail": (result.get("output") or "")[-2000:]})
    return result


# ---------------------------------------------------------------- Kaggle / Colab（GPU 页）
# Kaggle：~/bin/kaggle 包装脚本内含 API token（运行时由包装脚本注入 env），
# 面板不读不回传 token；账号 your-kaggle-user。quota/kernels 用 --format json。
# Colab：google-colab-cli（~/.local/bin/colab，uv tool 安装并 --with
# keyrings.alt），OAuth token 存 keyring；容器无系统 keyring 后端，子进程
# 强制 PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring，token 落
# ~/.local/share/python_keyring/（明文文件，靠文件权限保护，面板不读不回传）。
# 未授权时 colab 会打印 OAuth URL 并等输入 code：子进程 stdin 关闭，
# 检测到授权提示即返回 authorized:false，绝不把 OAuth URL 回传前端。
# 危险操作（push/new/stop/exec/output 下载）必须 confirm:true。
KG_BIN = os.path.join(HOME, "bin", "kaggle")
if not os.path.isfile(KG_BIN):
    KG_BIN = os.path.join(HOME, ".local", "bin", "kaggle")
KG_ACCOUNT = "your-kaggle-user"
KG_JOBS_DIR = os.path.join(PANEL_DIR, "kaggle-jobs")
COLAB_BIN = os.path.join(HOME, ".local", "bin", "colab")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

def _clean_cli(text):
    text = _ANSI_RE.sub("", str(text or ""))
    lines = []
    for ln in text.splitlines():
        if "accounts.google.com" in ln or "oauth2/auth" in ln:
            continue
        if "Could not read the OAuth token" in ln:
            continue
        if "Could not save the OAuth token" in ln:
            continue
        lines.append(ln.rstrip())
    return _redact("\n".join(lines)).strip()

def _kg_run(args, timeout=60):
    if not os.path.isfile(KG_BIN):
        return None, "", "容器里没有 Kaggle CLI"
    try:
        r = subprocess.run([KG_BIN] + list(args), capture_output=True,
                           text=True, timeout=timeout, cwd=HOME,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "", f"Kaggle 命令超时（{timeout} 秒）"
    except Exception as e:
        return None, "", _redact(f"运行 Kaggle 失败：{e}")[:300]
    return r.returncode, _clean_cli(r.stdout), _clean_cli(r.stderr)

def _kg_scripts():
    """容器内可选 .py：home 下深度≤2、非隐藏目录，最多 50 个。"""
    skip = {"pylib", "node_modules", "archive", "__pycache__", "tmp"}
    out = []
    try:
        for name in sorted(os.listdir(HOME)):
            p = os.path.join(HOME, name)
            if name.startswith(".") or name in skip:
                continue
            if os.path.isfile(p) and name.endswith(".py"):
                out.append(name)
            elif os.path.isdir(p):
                try:
                    for sub in sorted(os.listdir(p)):
                        sp = os.path.join(p, sub)
                        if (sub.endswith(".py") and not sub.startswith(".")
                                and os.path.isfile(sp)):
                            out.append(name + "/" + sub)
                except Exception:
                    pass
            if len(out) >= 50:
                break
    except Exception:
        pass
    return out[:50]

def _kg_status_sync():
    st = {"installed": os.path.isfile(KG_BIN), "account": KG_ACCOUNT,
          "version": "", "quota": [], "kernels": [], "scripts": _kg_scripts(),
          "error": ""}
    if not st["installed"]:
        st["error"] = "容器里没有 Kaggle CLI"
        return st
    rc, out, err = _kg_run(["--version"], timeout=30)
    if rc == 0:
        st["version"] = out.splitlines()[0][:80] if out else ""
    rc, out, err = _kg_run(["quota", "--format", "json"], timeout=60)
    if rc is None or rc != 0:
        st["error"] = (err or out)[:500] or f"kaggle quota 退出码 {rc}"
        return st
    try:
        for q in json.loads(out):
            def _h(v):
                try:
                    return float(str(v).rstrip("h"))
                except Exception:
                    return None
            st["quota"].append({"resource": q.get("resource", ""),
                                "used_h": _h(q.get("used")),
                                "remaining_h": _h(q.get("remaining")),
                                "total_h": _h(q.get("total")),
                                "refresh_at": q.get("refreshAt", "")})
    except Exception:
        st["error"] = "kaggle quota 返回的不是有效 JSON"
        return st
    rc, out, err = _kg_run(["kernels", "list", "--mine", "--format", "json"],
                           timeout=60)
    if rc == 0:
        try:
            for k in json.loads(out)[:10]:
                st["kernels"].append({
                    "ref": k.get("ref", ""), "title": k.get("title", ""),
                    "author": k.get("author", ""),
                    "last_run": k.get("lastRunTime", ""),
                    "votes": k.get("totalVotes")})
        except Exception:
            st["error"] = "kaggle kernels list 返回的不是有效 JSON"
    elif not st["error"]:
        st["error"] = (err or out)[:500] or f"kaggle kernels list 退出码 {rc}"
    return st

@app.get("/api/kaggle/status")
async def api_kaggle_status(request: Request):
    u, err = require(request)
    if err:
        return err
    return await asyncio.to_thread(_kg_status_sync)

def _kg_push_sync(body):
    slug = str(body.get("slug") or "").strip().lower()
    title = str(body.get("title") or slug).strip()[:80] or slug
    accel = str(body.get("accelerator") or "cpu").strip()
    code = str(body.get("code") or "")
    script_path = str(body.get("script_path") or "").strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", slug):
        return JSONResponse(
            {"error": "slug 只能是小写字母/数字/连字符，3-61 位"}, status_code=400)
    if accel not in ("cpu", "NvidiaTeslaT4"):
        return JSONResponse({"error": "accelerator 只支持 cpu / NvidiaTeslaT4（T4x2）"},
                            status_code=400)
    if script_path:
        rel = script_path.lstrip("/")
        full = os.path.realpath(os.path.join(HOME, rel))
        if (not full.startswith(os.path.realpath(HOME) + os.sep)
                or not full.endswith(".py")
                or any(p.startswith(".") for p in rel.split("/"))
                or not os.path.isfile(full)):
            return JSONResponse({"error": "script_path 必须是 home 内非隐藏 .py 文件"},
                                status_code=400)
        try:
            with open(full, encoding="utf-8", errors="replace") as f:
                code = f.read(512 * 1024)
        except Exception as e:
            return JSONResponse({"error": f"读脚本失败：{e}"[:300]}, status_code=400)
    if not code.strip():
        return JSONResponse({"error": "代码不能为空（粘贴代码或选容器内 .py）"},
                            status_code=400)
    if len(code) > 512 * 1024:
        return JSONResponse({"error": "代码超过 512KB 上限"}, status_code=400)
    job_dir = os.path.join(KG_JOBS_DIR, slug)
    os.makedirs(job_dir, exist_ok=True)
    with open(os.path.join(job_dir, "script.py"), "w", encoding="utf-8") as f:
        f.write(code)
    meta = {"id": f"{KG_ACCOUNT}/{slug}", "title": title,
            "code_file": "script.py", "language": "python",
            "kernel_type": "script", "is_private": True,
            "enable_gpu": accel == "NvidiaTeslaT4",
            "enable_internet": False, "dataset_sources": [],
            "competition_sources": [], "kernel_sources": []}
    with open(os.path.join(job_dir, "kernel-metadata.json"), "w",
              encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    args = ["kernels", "push", "-p", job_dir]
    if accel != "cpu":
        args += ["--accelerator", accel]
    rc, out, err = _kg_run(args, timeout=180)
    if rc is None:
        return JSONResponse({"error": err}, status_code=502)
    if rc != 0:
        return JSONResponse(
            {"error": (err or out)[:800] or f"kaggle kernels push 退出码 {rc}"},
            status_code=502)
    return {"ok": True, "ref": f"{KG_ACCOUNT}/{slug}", "accelerator": accel,
            "output": (out or err)[:4000]}

@app.post("/api/kaggle/push")
async def api_kaggle_push(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not (body or {}).get("confirm"):
        return JSONResponse({"error": "提交 Kaggle kernel 需确认（confirm:true），"
                                      "GPU 任务会消耗每周 GPU 额度"},
                            status_code=400)
    return await asyncio.to_thread(_kg_push_sync, body or {})

def _kg_ref_ok(ref):
    return bool(re.fullmatch(r"[A-Za-z0-9_-]+/[a-z0-9][a-z0-9-]*", ref or ""))

@app.get("/api/kaggle/kernel/status")
async def api_kaggle_kernel_status(request: Request):
    u, err = require(request)
    if err:
        return err
    ref = str(request.query_params.get("ref") or "").strip()
    if not _kg_ref_ok(ref):
        return JSONResponse({"error": "ref 格式应为 owner/kernel-name"},
                            status_code=400)
    def run():
        rc, out, err2 = _kg_run(["kernels", "status", ref], timeout=60)
        if rc is None:
            return JSONResponse({"error": err2}, status_code=502)
        if rc != 0:
            return JSONResponse(
                {"error": (err2 or out)[:500] or f"退出码 {rc}"}, status_code=502)
        return {"ok": True, "ref": ref, "status": (out or err2)[:1000]}
    return await asyncio.to_thread(run)

@app.post("/api/kaggle/kernel/output")
async def api_kaggle_kernel_output(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    ref = str((body or {}).get("ref") or "").strip()
    if not _kg_ref_ok(ref):
        return JSONResponse({"error": "ref 格式应为 owner/kernel-name"},
                            status_code=400)
    if not (body or {}).get("confirm"):
        return JSONResponse({"error": "下载 output 到容器需确认（confirm:true）"},
                            status_code=400)
    def run():
        dest = os.path.join(HOME, "kaggle-output", ref.split("/")[1])
        os.makedirs(dest, exist_ok=True)
        rc, out, err2 = _kg_run(
            ["kernels", "output", ref, "-p", dest, "-o", "-q"], timeout=300)
        if rc is None:
            return JSONResponse({"error": err2}, status_code=502)
        if rc != 0:
            return JSONResponse(
                {"error": (err2 or out)[:800] or f"退出码 {rc}"}, status_code=502)
        files = []
        for root, _dirs, names in os.walk(dest):
            for n in sorted(names)[:100]:
                p = os.path.join(root, n)
                try:
                    files.append({"name": os.path.relpath(p, dest),
                                  "size": os.path.getsize(p)})
                except Exception:
                    pass
        return {"ok": True, "ref": ref,
                "dest": "~/kaggle-output/" + ref.split("/")[1],
                "files": files, "output": (out or err2)[:2000]}
    return await asyncio.to_thread(run)

def _colab_run(args, timeout=60):
    """返回 (rc, stdout, stderr, unauthorized)。stdin 关闭防等 code 挂起。"""
    if not os.path.isfile(COLAB_BIN):
        return None, "", "容器里没有 Colab CLI（~/.local/bin/colab）", False
    env = dict(os.environ,
               PYTHON_KEYRING_BACKEND="keyrings.alt.file.PlaintextKeyring")
    env["PATH"] = os.path.join(HOME, ".local", "bin") + ":" + env.get("PATH", "")
    try:
        r = subprocess.run([COLAB_BIN] + list(args), capture_output=True,
                           text=True, timeout=timeout, cwd=HOME, env=env,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "", f"Colab 命令超时（{timeout} 秒）", False
    except Exception as e:
        return None, "", _redact(f"运行 Colab 失败：{e}")[:300], False
    raw = (r.stdout or "") + "\n" + (r.stderr or "")
    unauth = ("To authorize colab-cli" in raw
              or "Enter the authorization code" in raw
              or "Could not read the OAuth token" in raw)
    return r.returncode, _clean_cli(r.stdout), _clean_cli(r.stderr), unauth

def _colab_status_sync():
    st = {"installed": os.path.isfile(COLAB_BIN), "authorized": False,
          "account": "", "usage": "", "sessions": [], "sessions_text": "",
          "error": "",
          "note": "未授权时在容器运行 colab usage，按提示在浏览器批准 Google "
                  "授权并粘贴 code；token 存 keyring（keyrings.alt 明文后端，"
                  "文件权限保护），面板不读不回传。"}
    if not st["installed"]:
        st["error"] = "容器里没有 Colab CLI"
        return st
    rc, out, err, unauth = _colab_run(["usage"], timeout=60)
    if unauth:
        return st
    if rc is None:
        st["error"] = err
        return st
    st["authorized"] = True
    st["usage"] = (out or err)[:3000]
    rc, out, err, unauth = _colab_run(["whoami"], timeout=60)
    if not unauth and rc == 0:
        m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", out)
        if m:
            st["account"] = m.group(0)
    rc, out, err, unauth = _colab_run(["sessions"], timeout=60)
    if unauth:
        st["authorized"] = False
        return st
    text = (out or err)[:4000]
    st["sessions_text"] = text
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.lower().startswith(("name", "session", "-", "no ")):
            continue
        name = ln.split()[0]
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
            st["sessions"].append({"name": name, "detail": ln[:200]})
    return st

@app.get("/api/colab/status")
async def api_colab_status(request: Request):
    u, err = require(request)
    if err:
        return err
    return await asyncio.to_thread(_colab_status_sync)

@app.post("/api/colab/new")
async def api_colab_new(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    name = str((body or {}).get("session") or "").strip()
    gpu = str((body or {}).get("gpu") or "T4").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        return JSONResponse({"error": "session 名只能是字母/数字/-/_"}, status_code=400)
    if gpu not in ("T4", "cpu"):
        return JSONResponse({"error": "gpu 只支持 T4 / cpu"}, status_code=400)
    if not (body or {}).get("confirm"):
        return JSONResponse({"error": "新建 Colab 会话需确认（confirm:true），"
                                      "会消耗 compute units"}, status_code=400)
    def run():
        args = ["new", "-s", name]
        if gpu != "cpu":
            args += ["--gpu", gpu]
        rc, out, err2, unauth = _colab_run(args, timeout=300)
        if unauth:
            return JSONResponse({"error": "Colab 未授权，先完成 Google 授权"},
                                status_code=400)
        if rc is None:
            return JSONResponse({"error": err2}, status_code=502)
        if rc != 0:
            return JSONResponse(
                {"error": (err2 or out)[:800] or f"退出码 {rc}"}, status_code=502)
        return {"ok": True, "session": name, "gpu": gpu,
                "output": (out or err2)[:4000]}
    return await asyncio.to_thread(run)

@app.post("/api/colab/stop")
async def api_colab_stop(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    name = str((body or {}).get("session") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        return JSONResponse({"error": "session 名只能是字母/数字/-/_"}, status_code=400)
    if not (body or {}).get("confirm"):
        return JSONResponse({"error": "停止 Colab 会话需确认（confirm:true）"},
                            status_code=400)
    def run():
        rc, out, err2, unauth = _colab_run(["stop", "-s", name], timeout=120)
        if unauth:
            return JSONResponse({"error": "Colab 未授权，先完成 Google 授权"},
                                status_code=400)
        if rc is None:
            return JSONResponse({"error": err2}, status_code=502)
        if rc != 0:
            return JSONResponse(
                {"error": (err2 or out)[:800] or f"退出码 {rc}"}, status_code=502)
        return {"ok": True, "session": name, "output": (out or err2)[:2000]}
    return await asyncio.to_thread(run)

@app.post("/api/colab/exec")
async def api_colab_exec(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    name = str((body or {}).get("session") or "").strip()
    code = str((body or {}).get("code") or "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        return JSONResponse({"error": "session 名只能是字母/数字/-/_"}, status_code=400)
    if not code.strip() or len(code) > 256 * 1024:
        return JSONResponse({"error": "代码不能为空且不超过 256KB"}, status_code=400)
    if not (body or {}).get("confirm"):
        return JSONResponse({"error": "在 Colab 会话执行代码需确认（confirm:true）"},
                            status_code=400)
    def run():
        tmp = os.path.join(PANEL_DIR, "colab-exec.py")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(code)
        os.chmod(tmp, 0o600)
        rc, out, err2, unauth = _colab_run(
            ["exec", "-s", name, "-f", tmp, "--timeout", "120"], timeout=180)
        if unauth:
            return JSONResponse({"error": "Colab 未授权，先完成 Google 授权"},
                                status_code=400)
        if rc is None:
            return JSONResponse({"error": err2}, status_code=502)
        return {"ok": rc == 0, "session": name, "rc": rc,
                "output": ((out or "") + (("\n" + err2) if err2 else ""))[:16000]}
    return await asyncio.to_thread(run)


# ---------------------------------------------------------------- Tailscale
# 只读展示 tailnet 节点：容器用户空间模式，socket 在 ~/.ts/tailscaled.sock。
# 不做 up/down/改配置；ping 只允许节点列表内的 IP。输出脱敏、截断。
TS_BIN = os.path.join(HOME, "bin", "tailscale")
TS_SOCK = os.path.join(HOME, ".ts", "tailscaled.sock")

def _ts_node(n, is_self=False):
    ips = n.get("TailscaleIPs") or []
    last = n.get("LastSeen") or ""
    if last.startswith("0001-"):
        last = ""
    return {"name": n.get("HostName") or "", "dns": (n.get("DNSName") or "").rstrip("."),
            "os": n.get("OS") or "", "online": bool(n.get("Online")) or is_self,
            "ip": next((i for i in ips if ":" not in i), ips[0] if ips else ""),
            "ips": ips, "last_seen": last, "self": is_self,
            "exit_node": bool(n.get("ExitNode")), "relay": n.get("Relay") or ""}

def _ts_status():
    if not os.path.isfile(TS_BIN):
        return None, "容器里没有找到 tailscale 程序（~/bin/tailscale）"
    try:
        r = subprocess.run([TS_BIN, "--socket=" + TS_SOCK, "status", "--json"],
                           capture_output=True, text=True, timeout=15, cwd=HOME)
    except subprocess.TimeoutExpired:
        return None, "tailscale status 超时（15 秒），tailscaled 可能没在运行"
    except Exception as e:
        return None, _redact(f"运行 tailscale 失败：{e}")
    if r.returncode != 0:
        return None, _redact("tailscale status 失败：" +
                             ((r.stderr or r.stdout or "").strip()[:500] or f"退出码 {r.returncode}"))
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None, "tailscale status 返回的不是有效 JSON"
    self_node = _ts_node(d.get("Self") or {}, is_self=True)
    peers = [_ts_node(p) for p in (d.get("Peer") or {}).values()]
    peers.sort(key=lambda x: (not x["online"], x["name"].lower()))
    nodes = [self_node] + peers
    return {"ok": True, "backend_state": d.get("BackendState") or "",
            "version": (d.get("Version") or "").split("-")[0],
            "health": d.get("Health") or [],
            "self": self_node, "nodes": nodes,
            "total": len(nodes), "online": sum(1 for n in nodes if n["online"]),
            "ts": int(time.time())}, None

@app.get("/api/tailscale/status")
async def api_tailscale_status(request: Request):
    u, err = require(request)
    if err:
        return err
    data, msg = _ts_status()
    if msg:
        return {"ok": False, "error": msg, "nodes": [], "total": 0, "online": 0}
    return data

@app.post("/api/tailscale/ping")
async def api_tailscale_ping(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    ip = str((body or {}).get("ip") or "").strip()
    data, msg = _ts_status()
    if msg:
        return {"ok": False, "error": msg}
    allowed = {i for n in data["nodes"] for i in n["ips"]}
    if ip not in allowed:
        return JSONResponse({"ok": False, "error": "只能 ping 节点列表里的 IP"},
                            status_code=400)
    try:
        r = subprocess.run([TS_BIN, "--socket=" + TS_SOCK, "ping",
                            "--timeout=5s", "--c=1", ip],
                           capture_output=True, text=True, timeout=20, cwd=HOME)
        out = _redact(((r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")).strip())
        # 收到 pong 即通（直连未建立时退出码非 0，但已通）
        return {"ok": "pong" in out.lower(), "ip": ip, "output": out[:2000]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "ip": ip, "output": "ping 超时（20 秒），对方可能离线"}
    except Exception as e:
        return {"ok": False, "ip": ip, "output": _redact(f"ping 失败：{e}")[:2000]}



# ---------------------------------------------------------------- Solare 服务器 / 电源 / 控制台
# 走 me.solare.cc 管理 API（已实测可用）：GET /api/session 取 csrf →
# POST /api/auth/login {login:邮箱,password} → GET /api/overview →
# GET /api/servers/{id}（allocations/node/panel_link）→ POST /api/servers/{id}/power。
# 凭据运行时引用已存配置，绝不打印/回传：account1/581 用容器 ~/.env 的
# SOLARE_PASSWORD，account4 用 SOLARE_ACCOUNT4_PASSWORD，邮箱映射见下表
# （同 tools.py SOLARE_ACCOUNTS）。pterodactyl.json 里的是 SSH/SFTP 密码，
# 登不了管理 API，这里绝不使用。account3 还没填密码 → pending，不报错；
# 用户在账号页填了手动密码且用户名是邮箱时，用手动密码尝试 me 登录。
# 管理 API 无 console/logs/files/command 接口（404），控制台只给本机日志/panel_link。
SOLARE_ME_ACCOUNTS = {
    "account1": ("user1@example.com", "SOLARE_PASSWORD"),
    "account2": ("user2@example.com", "SOLARE_PASSWORD"),
    "account4": ("user@example.com", "SOLARE_ACCOUNT4_PASSWORD"),
    "account3": ("user@example.com", "SOLARE_PASSWORD"),
}
SOLARE_ME_BY_EMAIL = {email: (name, env) for name, (email, env) in SOLARE_ME_ACCOUNTS.items()}
_ME_SESS = {}
_ME_LOCK = __import__("threading").Lock()

def _env_value(key):
    """运行时只读 ~/.env 里指定键（不加载全部、不打印），缺失时回退进程环境。"""
    try:
        with open(os.path.join(HOME, ".env"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() == key:
                        return v.strip().strip('"').strip("'")
    except Exception:
        pass
    return os.environ.get(key, "")

def _me_credentials(a):
    """返回 (login邮箱, password)；无可用凭据返回 (None, None) 表示 pending。"""
    username = str(a.get("username") or "").strip()
    legacy = str(a.get("legacy_ref") or "").strip()
    manual = decrypt_pw(a.get("password_enc", ""))
    for name in (username, legacy):
        if name in SOLARE_ME_ACCOUNTS:
            email, env_key = SOLARE_ME_ACCOUNTS[name]
            pw = _env_value(env_key) or manual
            return (email, pw) if pw else (None, None)
    if username.lower() in SOLARE_ME_BY_EMAIL:
        _name, env_key = SOLARE_ME_BY_EMAIL[username.lower()]
        pw = _env_value(env_key) or manual
        return (username, pw) if pw else (None, None)
    if "@" in username and manual:
        return username, manual
    return None, None

def _find_account(aid):
    aid = str(aid or "").strip()
    for a in load_accounts():
        if a.get("id") == aid or str(a.get("username") or "").lower() == aid.lower() \
                or str(a.get("legacy_ref") or "").lower() == aid.lower():
            return a
    return None

def _me_session(login, pw, force=False):
    """me.solare.cc 登录会话缓存（按邮箱+密码指纹）；401 时调用方 force 重登。"""
    import http.cookiejar, ssl
    fp = hashlib.sha256(pw.encode()).hexdigest()[:16]
    with _ME_LOCK:
        s = _ME_SESS.get(login)
        if s and not force and s.get("fp") == fp:
            return s, ""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Accept", "application/json"),
                     ("Origin", "https://me.solare.cc"),
                     ("Referer", "https://me.solare.cc/")]
    def call(method, path, body=None, csrf=None, timeout=25):
        headers = {}
        if csrf:
            headers["X-CSRF-Token"] = csrf
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request("https://me.solare.cc/api" + path, data=data,
                                     headers=headers, method=method)
        try:
            with op.open(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception as e:
            return 0, f"{type(e).__name__}: {e}"
    st, t = call("GET", "/session")
    if st != 200:
        return None, f"管理 API session 失败 HTTP {st}"
    try:
        csrf = (json.loads(t) or {}).get("csrf") or ""
    except Exception:
        csrf = ""
    st, t = call("POST", "/auth/login", {"login": login, "password": pw}, csrf)
    if st != 200 or '"user"' not in t:
        detail = _redact(t.replace(pw, "***"))[:120] if pw else _redact(t)[:120]
        return None, f"管理 API 登录失败 HTTP {st} {detail}".strip()
    st, t = call("GET", "/session")
    try:
        csrf = (json.loads(t) or {}).get("csrf") or csrf
    except Exception:
        pass
    s = {"op": op, "csrf": csrf, "call": call, "fp": fp}
    with _ME_LOCK:
        _ME_SESS[login] = s
    return s, ""

def _me_call(login, pw, method, path, body=None):
    """返回 (status, parsed_json_or_None, raw_text)；401/419 自动重登重试一次。"""
    s, err = _me_session(login, pw)
    if not s:
        return 0, None, err
    st, t = s["call"](method, path, body, csrf=s["csrf"], timeout=25)
    if st in (401, 419):
        s, err = _me_session(login, pw, force=True)
        if not s:
            return 0, None, err
        st, t = s["call"](method, path, body, csrf=s["csrf"], timeout=25)
    try:
        j = json.loads(t)
    except Exception:
        j = None
    return st, j, t

def _alloc_address(alloc):
    """allocations 主端口拼 ip:port。兼容 list/dict 与 is_default/primary 标记。"""
    items = []
    if isinstance(alloc, list):
        items = [x for x in alloc if isinstance(x, dict)]
    elif isinstance(alloc, dict):
        if alloc.get("ip") or alloc.get("port"):
            items = [alloc]
        else:
            items = [x for x in alloc.values() if isinstance(x, dict)]
    chosen = None
    for x in items:
        if x.get("is_default") or x.get("primary") or x.get("default"):
            chosen = x
            break
    if chosen is None:
        for x in items:
            if (x.get("ip") or x.get("ip_alias")) and x.get("port"):
                chosen = x
                break
    if not chosen:
        return ""
    ip = chosen.get("ip") or chosen.get("ip_alias") or chosen.get("alias") or ""
    port = chosen.get("port")
    return f"{ip}:{port}" if ip and port else ""

def _node_name(node):
    if isinstance(node, dict):
        return str(node.get("name") or node.get("display_name")
                   or node.get("id") or "")
    return str(node or "")

def _server_public(x, detail):
    d = detail if isinstance(detail, dict) else {}
    for key in ("server", "data"):
        if isinstance(d.get(key), dict) and (
                "allocations" in d[key] or "panel_link" in d[key]):
            merged = dict(d)
            merged.update(d[key])
            d = merged
            break
    lv = x.get("live") or {}
    panel_link = (d.get("panel_link") or d.get("panel_url")
                  or (d.get("links") or {}).get("panel") or "")
    return {
        "id": x.get("id"), "name": x.get("name") or d.get("name") or "",
        "identifier": x.get("identifier") or d.get("identifier") or "",
        "state": lv.get("state") or d.get("state") or "",
        "egg": x.get("egg") or d.get("egg") or "",
        "cpu": x.get("cpu"), "ram": x.get("ram"), "disk": x.get("disk"),
        "liveCpu": lv.get("cpu"), "liveRam": lv.get("ram"),
        "liveDisk": lv.get("disk"), "uptime": lv.get("uptime"),
        "address": _alloc_address(d.get("allocations")),
        "node": _node_name(d.get("node") if d.get("node") is not None else x.get("node")),
        "panel_link": panel_link,
        "suspended": bool(x.get("suspended") or d.get("suspended")),
    }

_PENDING = {"ok": False, "pending": True,
            "error": "还没填密码，请在账号页编辑填写"}

def _me_servers(a):
    login, pw = _me_credentials(a)
    if not login:
        return dict(_PENDING)
    st, j, t = _me_call(login, pw, "GET", "/overview")
    if st != 200 or not isinstance(j, dict):
        return {"ok": False, "error": f"获取服务器列表失败 HTTP {st} {_redact(t)[:120]}".strip()}
    servers = []
    for x in (j.get("servers") or []):
        if not isinstance(x, dict):
            continue
        detail = {}
        if x.get("id") is not None:
            dst, dj, _dt = _me_call(login, pw, "GET", f"/servers/{x['id']}")
            if dst == 200 and isinstance(dj, dict):
                detail = dj
        servers.append(_server_public(x, detail))
    return {"ok": True, "plan": j.get("plan") or "", "usage": j.get("usage") or {},
            "limits": j.get("limits") or {}, "servers": servers,
            "account": {"id": a.get("id"), "username": a.get("username", ""),
                        "label": a.get("label", "")}}

@app.get("/api/solare-accounts/{aid}/servers")
async def api_account_servers(aid: str, request: Request):
    u, err = require(request)
    if err:
        return err
    a = _find_account(aid)
    if not a:
        return JSONResponse({"error": "账号不存在"}, status_code=404)
    import asyncio
    return await asyncio.to_thread(_me_servers, a)

def _me_power(a, server, signal):
    login, pw = _me_credentials(a)
    if not login:
        return dict(_PENDING)
    st, j, t = _me_call(login, pw, "GET", "/overview")
    if st != 200 or not isinstance(j, dict):
        return {"ok": False, "error": f"获取服务器列表失败 HTTP {st} {_redact(t)[:120]}".strip()}
    sid = None
    for x in (j.get("servers") or []):
        if isinstance(x, dict) and (str(x.get("id")) == str(server)
                                    or x.get("identifier") == str(server)
                                    or x.get("name") == str(server)):
            sid = x.get("id")
            break
    if sid is None:
        return {"ok": False, "error": "未找到该容器"}
    st, j, t = _me_call(login, pw, "POST", f"/servers/{sid}/power", {"signal": signal})
    if st == 200 and isinstance(j, dict) and j.get("ok", True):
        return {"ok": True, "id": sid, "signal": signal}
    return {"ok": False, "error": f"电源操作失败 HTTP {st} {_redact(t)[:160]}".strip()}

@app.post("/api/solare-accounts/{aid}/power")
async def api_account_power(aid: str, request: Request):
    u, err = require(request)
    if err:
        return err
    a = _find_account(aid)
    if not a:
        return JSONResponse({"error": "账号不存在"}, status_code=404)
    try:
        body = await request.json()
    except Exception:
        body = {}
    signal = str(body.get("signal") or "").strip()
    server = body.get("server")
    if signal not in ("start", "restart", "stop"):
        return JSONResponse({"error": "signal 仅支持 start / restart / stop"},
                            status_code=400)
    if server is None or str(server).strip() == "":
        return JSONResponse({"error": "缺少 server（容器 id/identifier/名称）"},
                            status_code=400)
    if body.get("confirm") is not True:
        return JSONResponse({"error": "电源操作需要确认，请带 confirm=true",
                             "need_confirm": True}, status_code=400)
    import asyncio
    return await asyncio.to_thread(_me_power, a, server, signal)

def _redact_log(line):
    line = _redact(line)
    line = re.sub(r"((?:password|passwd|token|secret|api[_-]?key|session_key|"
                  r"authorization)\s*[:=]\s*)\S+", r"\1***", line, flags=re.I)
    return line

def _me_console(a, server):
    """管理 API 无控制台日志：tidal-current 给本机 panel_v3.log 尾部 80 行（脱敏），
    其他容器给 panel_link 让用户打开面板控制台。"""
    param = str(server or "").strip()
    is_local_acct = str(a.get("username") or "") == "account4" \
        or str(a.get("legacy_ref") or "") == "account4"
    if param.lower() in ("tidal-current", "xxxxxxxx") or (is_local_acct and not param):
        log_path = os.path.join(PANEL_DIR, "panel_v3.log")
        try:
            size = os.path.getsize(log_path)
            with open(log_path, "rb") as f:
                f.seek(max(0, size - 512 * 1024))
                text = f.read().decode("utf-8", "replace")
            lines = [_redact_log(l[:2000]) for l in text.splitlines()[-80:]]
            return {"ok": True, "server": "tidal-current", "source": "local-log",
                    "lines": lines, "content": "\n".join(lines)}
        except Exception as e:
            return {"ok": False, "server": "tidal-current",
                    "error": f"本机面板日志读取失败：{type(e).__name__}"}
    panel_link = str(a.get("panel_url") or "https://we.solare.cc")
    login, pw = _me_credentials(a)
    if login and param:
        try:
            st, j, _t = _me_call(login, pw, "GET", "/overview")
            if st == 200 and isinstance(j, dict):
                for x in (j.get("servers") or []):
                    if isinstance(x, dict) and (str(x.get("id")) == param
                                                or x.get("identifier") == param
                                                or x.get("name") == param):
                        if x.get("name") == "tidal-current":
                            return _me_console(a, "tidal-current")
                        dst, dj, _dt = _me_call(login, pw, "GET",
                                                f"/servers/{x.get('id')}")
                        if dst == 200 and isinstance(dj, dict):
                            link = _server_public(x, dj).get("panel_link")
                            if link:
                                panel_link = link
                        break
        except Exception:
            pass
    return {"ok": False,
            "error": "管理 API 不提供控制台日志，请打开面板控制台",
            "panel_link": panel_link, "server": param}

@app.get("/api/solare-accounts/{aid}/console")
async def api_account_console(aid: str, request: Request, server: str = ""):
    u, err = require(request)
    if err:
        return err
    a = _find_account(aid)
    if not a:
        return JSONResponse({"error": "账号不存在"}, status_code=404)
    import asyncio
    return await asyncio.to_thread(_me_console, a, server)

# ---------------------------------------------------------------- MCP 面板接口
# 面板内查看/调用本机 panel_mcp（Streamable HTTP，127.0.0.1:8765，
# 公网 https://mcp.example.com/mcp）。token 运行时读 ~/.panel/mcp.json，
# 绝不回传前端。协议：POST /mcp initialize → 取 Mcp-Session-Id →
# notifications/initialized → tools/list / tools/call；响应兼容 SSE 与 JSON。
MCP_DANGEROUS_WORDS = ("power", "delete", "write", "move", "restart", "action",
                       "exec", "send", "remove", "kill", "stop", "start",
                       "upload", "mkdir", "make", "rename", "append", "update",
                       "openhands_run", "kaggle_push", "colab_exec")

def _mcp_conf():
    try:
        with open(os.path.join(PANEL_DIR, "mcp.json"), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def _mcp_public_url(conf):
    url = str(conf.get("public_url") or "").strip()
    if url.startswith("http"):
        return url if url.rstrip("/").endswith("/mcp") else url.rstrip("/") + "/mcp"
    return "https://mcp.example.com/mcp"

def _mcp_port(conf):
    try:
        return int(conf.get("port") or 8765)
    except Exception:
        return 8765

def _mcp_status_sync():
    conf = _mcp_conf()
    port = _mcp_port(conf)
    health = {"ok": False, "status": None}
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/healthz",
                                     headers={"User-Agent": "solare-panel"})
        with urllib.request.urlopen(req, timeout=5) as r:
            health = {"ok": r.status == 200, "status": r.status}
            r.read()
    except urllib.error.HTTPError as e:
        health = {"ok": False, "status": e.code}
    except Exception as e:
        health = {"ok": False, "status": None, "error": type(e).__name__}
    return {"ok": health["ok"], "url": _mcp_public_url(conf),
            "local": f"127.0.0.1:{port}", "health": health,
            "token_set": bool(conf.get("token"))}

@app.get("/api/mcp/status")
async def api_mcp_status(request: Request):
    u, err = require(request)
    if err:
        return err
    import asyncio
    return await asyncio.to_thread(_mcp_status_sync)

def _parse_rpc_body(text):
    text = (text or "").strip()
    if text.startswith("{"):
        try:
            return json.loads(text)
        except Exception:
            pass
    obj = None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            try:
                cand = json.loads(line[5:].strip())
            except Exception:
                continue
            if isinstance(cand, dict) and ("result" in cand or "error" in cand):
                obj = cand
    return obj

def _mcp_post(payload, token, port, sid=None, timeout=30):
    headers = {"Authorization": "Bearer " + token,
               "Accept": "application/json, text/event-stream",
               "Content-Type": "application/json",
               "User-Agent": "solare-panel"}
    if sid:
        headers["Mcp-Session-Id"] = sid
    req = urllib.request.Request(f"http://127.0.0.1:{port}/mcp",
                                 data=json.dumps(payload).encode("utf-8"),
                                 headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, \
                r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, \
            e.read().decode("utf-8", "replace")

def _mcp_rpc(method, params=None, timeout=30):
    """完整 MCP 会话：initialize → notifications/initialized → method。
    返回 (jsonrpc_obj, error_str)。"""
    conf = _mcp_conf()
    token = str(conf.get("token") or "")
    if not token:
        return None, "MCP token 未配置（~/.panel/mcp.json）"
    port = _mcp_port(conf)
    try:
        st, headers, body = _mcp_post(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "solare-panel", "version": "v3"}}},
            token, port, timeout=min(timeout, 30))
        obj = _parse_rpc_body(body)
        if st != 200 or not isinstance(obj, dict) or obj.get("error"):
            msg = ((obj or {}).get("error") or {}).get("message") if isinstance(obj, dict) else ""
            return None, f"MCP initialize 失败 HTTP {st} {msg}".strip()
        sid = headers.get("mcp-session-id")
        try:
            _mcp_post({"jsonrpc": "2.0", "method": "notifications/initialized"},
                      token, port, sid=sid, timeout=10)
        except Exception:
            pass
        st, _headers, body = _mcp_post(
            {"jsonrpc": "2.0", "id": 2, "method": method, "params": params or {}},
            token, port, sid=sid, timeout=timeout)
        obj = _parse_rpc_body(body)
        if not isinstance(obj, dict):
            return None, f"MCP {method} 响应无法解析 HTTP {st}"
        return obj, ""
    except Exception as e:
        return None, f"MCP 请求失败：{type(e).__name__}: {e}"[:300]

def _mcp_tools_sync():
    conf = _mcp_conf()
    obj, err = _mcp_rpc("tools/list", {}, timeout=30)
    if err:
        return {"ok": False, "error": err, "url": _mcp_public_url(conf),
                "local": f"127.0.0.1:{_mcp_port(conf)}", "tools": []}
    if obj.get("error"):
        return {"ok": False, "tools": [],
                "error": str((obj["error"] or {}).get("message") or obj["error"])[:300]}
    tools = []
    for t in ((obj.get("result") or {}).get("tools") or []):
        if isinstance(t, dict) and t.get("name"):
            tools.append({"name": t["name"],
                          "description": t.get("description") or "",
                          "inputSchema": t.get("inputSchema") or {}})
    return {"ok": True, "url": _mcp_public_url(conf),
            "local": f"127.0.0.1:{_mcp_port(conf)}",
            "count": len(tools), "tools": tools}

@app.get("/api/mcp/tools")
async def api_mcp_tools(request: Request):
    u, err = require(request)
    if err:
        return err
    import asyncio
    return await asyncio.to_thread(_mcp_tools_sync)

@app.post("/api/mcp/call")
async def api_mcp_call(request: Request):
    u, err = require(request)
    if err:
        return err
    try:
        body = await request.json()
    except Exception:
        body = {}
    tool = str(body.get("tool") or "").strip()
    args = body.get("args") if isinstance(body.get("args"), dict) else {}
    if not tool:
        return JSONResponse({"ok": False, "error": "缺少 tool"}, status_code=400)
    if any(w in tool.lower() for w in MCP_DANGEROUS_WORDS) \
            and body.get("confirm") is not True:
        return JSONResponse(
            {"ok": False, "tool": tool, "need_confirm": True,
             "error": "这是写操作/危险工具，需要确认，请带 confirm=true"},
            status_code=400)
    import asyncio
    obj, rpc_err = await asyncio.to_thread(
        _mcp_rpc, "tools/call", {"name": tool, "arguments": args}, 120)
    if rpc_err:
        return {"ok": False, "tool": tool, "error": rpc_err}
    if obj.get("error"):
        return {"ok": False, "tool": tool,
                "error": str((obj["error"] or {}).get("message") or obj["error"])[:500]}
    result = obj.get("result") or {}
    return {"ok": not bool(result.get("isError")), "tool": tool, "result": result}


# ---------------------------------------------------------------- pages
def _asset_version():
    """静态资源版本号：app.js/app.css/login.js 内容 hash，防浏览器/CDN 缓存新旧错配。"""
    h = hashlib.md5()
    for name in ("app.js", "app.css", "login.js"):
        try:
            with open(os.path.join(STATIC_DIR, name), "rb") as f:
                h.update(f.read())
        except OSError:
            pass
    return h.hexdigest()[:12]

NO_CACHE = {"Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache", "Expires": "0"}

@app.get("/login", response_class=HTMLResponse)
async def login_page():
    return HTMLResponse(LOGIN_HTML.replace("__ASSET_V__", _asset_version()),
                        headers=NO_CACHE)

@app.get("/", response_class=HTMLResponse)
async def index_page(request: Request):
    if not session_user(request):
        return RedirectResponse("/login", status_code=302)
    return HTMLResponse(INDEX_HTML.replace("__ASSET_V__", _asset_version()),
                        headers=NO_CACHE)

LOGIN_HTML = """<!doctype html><html lang="zh-CN" data-theme="light"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>登录 · Solare 面板</title>
<script>try{var t=localStorage.getItem('solare-theme');if(t)document.documentElement.dataset.theme=t;
else if(matchMedia('(prefers-color-scheme: dark)').matches)document.documentElement.dataset.theme='dark';}catch(e){}</script>
<link rel="stylesheet" href="/static/app.css?v=__ASSET_V__">
</head><body class="login-body"><div id="root"></div>
<script src="/static/react.production.min.js"></script>
<script src="/static/react-dom.production.min.js"></script>
<script src="/static/htm.umd.js"></script>
<script src="/static/login.js?v=__ASSET_V__"></script>
</body></html>"""

INDEX_HTML = """<!doctype html><html lang="zh-CN" data-theme="light"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Solare 面板</title>
<script>try{var t=localStorage.getItem('solare-theme');if(t)document.documentElement.dataset.theme=t;
else if(matchMedia('(prefers-color-scheme: dark)').matches)document.documentElement.dataset.theme='dark';}catch(e){}</script>
<link rel="stylesheet" href="/static/app.css?v=__ASSET_V__">
</head><body><div id="root"></div>
<script src="/static/react.production.min.js"></script>
<script src="/static/react-dom.production.min.js"></script>
<script src="/static/htm.umd.js"></script>
<script src="/static/app.js?v=__ASSET_V__"></script>
</body></html>"""

if __name__ == "__main__":
    import uvicorn
    print(f"[panel_v3] http://0.0.0.0:{PORT}  data={PANEL_DIR}", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
