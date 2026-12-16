#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solare 面板 v2.0 (NiceGUI) —— 宝塔风格卡片式多账号资源控制台.
依托 NiceGUI (Quasar + Tailwind) 渲染；配置沿用 /home/container/.panel/config.json。
"""
import sys, os, json, time, base64, hashlib, hmac, struct, html, io, subprocess, urllib.parse

sys.path.insert(0, "/home/container/pylib")
sys.path.insert(0, "/home/container")

from nicegui import ui, app, run
from fastapi import Request
import logstore
import novu
import tools
import cloudflare
import omnivoice_tts
import gpu

# 统一使用北京时间（容器默认 UTC），保证日志/备份时间与用户一致
os.environ["TZ"] = "CST-8"
try:
    time.tzset()
except Exception:
    pass

BASE_DIR = "/home/container"
CONF_PATH = os.path.join(BASE_DIR, ".panel", "config.json")
STEP, DIGITS = 30, 6
SESSION_TTL = 8 * 3600
T0 = time.time()


def push_notify(title, body, level="INFO", source="面板"):
    """异步触发 Novu 站内通知：不阻塞当前请求/线程，失败由 novu.notify 记入系统日志。"""
    import threading as _th
    _th.Thread(target=novu.notify, args=(title, body, level, source), daemon=True).start()

# ============================================================ inventory
ACCOUNTS = [
    {"id": "kscaiyun", "email": "work@kscaiyun.cv", "plan": "Dawn", "color": "#34d399",
     "quota": {"cpu": 100, "ram": 5120, "disk": 25600, "slots": 2}},
    {"id": "alimjan581", "email": "1094725209@qq.com", "plan": "Dawn", "color": "#38bdf8",
     "quota": {"cpu": 100, "ram": 5120, "disk": 25600, "slots": 2}},
    {"id": "alimjan580", "email": "talayweb@qq.com", "plan": "Dawn", "color": "#a78bfa",
     "quota": {"cpu": 100, "ram": 5120, "disk": 25600, "slots": 2}},
    {"id": "new", "email": "a16699944436@hotmail.com", "plan": "Dawn", "color": "#f472b6",
     "quota": {"cpu": 100, "ram": 5120, "disk": 25600, "slots": 2}},
]

SERVERS = {
    "b79c11ff": {"name": "tidal-current", "account": "kscaiyun", "sw": "Python 3.13",
                 "node": "Amsterdam 03", "addr": "164.152.123.74:26000",
                 "cpu": 50, "ram": 2560, "disk": 12800, "local": True},
    "a36dda9a": {"name": "opencode", "account": "alimjan581", "sw": "Node.js 22",
                 "node": "Amsterdam 03", "addr": "164.152.123.74:25814",
                 "cpu": 75, "ram": 4096, "disk": 15360, "local": False,
                 "link": "http://164.152.123.74:25814"},
    "dabde396": {"name": "deepseek-harness", "account": "alimjan580", "sw": "Node.js",
                 "node": "Amsterdam 02", "addr": "—",
                 "cpu": 100, "ram": 4608, "disk": 20480, "local": False},
    "669fdf0d": {"name": "solar-talay", "account": "new", "sw": "Python",
                 "node": "Solare", "addr": "164.152.123.70:26873",
                 "cpu": 55, "ram": 2432, "disk": 12288, "local": False},
}

EXTERNAL = [
    {"name": "Solare 客户面板", "url": "https://me.solare.cc", "note": "套餐、账单、创建/管理服务器", "icon": "🌐", "color": "#34d399"},
    {"name": "Solare 游戏面板", "url": "https://we.solare.cc", "note": "Pterodactyl 控制台 · 开关机 / 控制台", "icon": "🎛️", "color": "#38bdf8"},
    {"name": "opencode", "url": "http://164.152.123.74:25814", "note": "alimjan581 · Caddy → opencode web :4096", "icon": "🤖", "color": "#f59e0b"},
    {"name": "Cloudflare 隧道", "url": "https://dash.cloudflare.com/931cb35208543590281dc30c751201ab/tunnels", "note": "solare-panel → panel.caiyun.work", "icon": "☁️", "color": "#f97316"},
    {"name": "Backblaze B2", "url": "https://secure.backblaze.com/b2_buckets.htm", "note": "solare-talay-storage · us-west-004", "icon": "🗄️", "color": "#e11d48"},
    {"name": "Antideploy", "url": "https://antideploy.com", "note": "账号 talay0998", "icon": "🚀", "color": "#a78bfa"},
    {"name": "BorgBase 备份", "url": "https://www.borgbase.com/repositories", "note": "eu-mysolar · zupd1g6t · 日志/配置备份", "icon": "💾", "color": "#22d3ee"},
    {"name": "Novu 通知", "url": "https://dashboard.novu.co", "note": "Novu Cloud 免费环境 · In-App 工作流 solare-panel-alert", "icon": "🔔", "color": "#f472b6"},
    {"name": "SnapDeploy 托管", "url": "https://snapdeploy.dev/dashboard", "note": "work@talay.work · FREE 版（100 容器时/月 · AWS）", "icon": "📦", "color": "#60a5fa"},
    {"name": "Supabase 数据库", "url": "https://supabase.com/dashboard/project/mhofgvuzozqypmvfsbag", "note": "mhofgvuzozqypmvfsbag · PostgreSQL · Auth v2.199.0", "icon": "🐘", "color": "#3ecf8e"},
    {"name": "Wasmer 托管", "url": "https://wasmer.io", "note": "talay · work@talay.work · 3 个应用 · fr-roub1", "icon": "⚡", "color": "#6f7cff"},
    {"name": "Render 托管", "url": "https://dashboard.render.com", "note": "talay · a16699944436@hotmail.com · Web Service / Static / Postgres", "icon": "☁️", "color": "#46e3b7"},
    {"name": "Upstash Redis", "url": "https://console.upstash.com", "note": "a16699944436@hotmail.com · Serverless Redis / Vector / QStash", "icon": "⚡", "color": "#00e9a3"},
    {"name": "CockroachDB 数据库", "url": "https://cockroachlabs.cloud/cluster/e689d50e-c406-42b6-93f9-97b322b977f9/overview", "note": "somber-meerkat · Standard 2 vCPU · GCP europe-west1", "icon": "🪳", "color": "#6933ff"},
    {"name": "Turso 数据库", "url": "https://app.turso.tech/alimjan5800/databases/solare", "note": "solare · libSQL / SQLite · AWS Tokyo · Free", "icon": "🗃️", "color": "#4ff8d2"},
    {"name": "n8n Cloud 工作流", "url": "https://solare-panel.app.n8n.cloud", "note": "solare-panel · work@talay.work · 14 天试用", "icon": "🔗", "color": "#ff6d5a"},
    {"name": "GitHub OAuth 应用", "url": "https://github.com/settings/developers", "note": "OAuth Apps · GitHub 账号登录面板", "icon": "🐙", "color": "#8b949e"},
    {"name": "Reducto 文档解析", "url": "https://studio.reducto.ai", "note": "文档解析 / 抽取 / 拆分 · r-1 模型", "icon": "📄", "color": "#f97316"},
    {"name": "FreeTTS 语音合成", "url": "https://freetts.org", "note": "工具类 · 中文神经音色 · 免费版 15,000 字符/月", "icon": "🔊", "color": "#38bdf8"},
    {"name": "OmniVoice 语音合成", "url": "https://huggingface.co/spaces/k2-fsa/OmniVoice", "note": "k2-fsa/OmniVoice · 646 语种 · 中文 / 维吾尔语", "icon": "🗣️", "color": "#a78bfa"},
    {"name": "LXI · lxi2（法国）", "url": "https://ssh.talay.cc.cd", "note": "caiyun@panel.lxi.be:2222 · France · EdgeSSH", "icon": "🇫🇷", "color": "#60a5fa"},
    {"name": "LXI · alimjan（法国）", "url": "https://ssh.talay.cc.cd", "note": "alimjan@panel.lxi.be:2222 · France · EdgeSSH", "icon": "🇫🇷", "color": "#a78bfa"},
    {"name": "Altare（荷兰）", "url": "https://ssh.talay.cc.cd", "note": "root@sg-sgp07.altare.global:26008 · Netherlands · EdgeSSH", "icon": "🇳🇱", "color": "#fb923c"},
    {"name": "f4h4g（中国香港）", "url": "https://ssh.talay.cc.cd", "note": "root@38.39.30.239:22 · Hong Kong, China · EdgeSSH", "icon": "🇭🇰", "color": "#f472b6"},
    {"name": "Google Colab · T4 算力", "url": "https://colab.research.google.com/drive/15enbVA3d8b1EBYPbQdhm-ZUYk4iTvVTn", "note": "免费 T4 GPU · 隧道接入面板「算力卡」", "icon": "🧮", "color": "#f59e0b"},
    {"name": "Kaggle · T4×2 算力", "url": "https://www.kaggle.com/code", "note": "免费 T4×2 GPU · 隧道接入面板「算力卡」", "icon": "📊", "color": "#38bdf8"},
    {"name": "Freestyle 沙盒", "url": "https://dash.freestyle.sh", "note": "完整 Linux VM · API v5 · 面板「沙盒」管理", "icon": "🪄", "color": "#c084fc"},
    {"name": "InstaBox 云沙盒", "url": "https://dashboard.instabox.sh/machines", "note": "solare · 免费 4 vCPU / 8 GiB / 20 GiB · 面板「沙盒」管理", "icon": "📦", "color": "#e5e7eb"},
    {"name": "Lightning AI 工作室", "url": "https://platform.lightning.ai/talay0998-org/general/studios/hopeful-merkle-765/code", "note": "Talay0998 Org · 免费 CPU Studio hopeful-merkle-765 · 服务账号 solare-panel", "icon": "⚡", "color": "#a78bfa"},
    {"name": "Modal 沙盒 / GPU", "url": "https://modal.com/apps/ahsaalem520/main", "note": "ahsaalem520 · 每月 $1 免费额度 · 沙盒区域 ap-south", "icon": "🧪", "color": "#7c3aed"},
    {"name": "boxes.dev 云开发机", "url": "https://boxes.dev/app", "note": "dvb CLI 装在容器 ~/.devbox · Trial 20 box-hours · 面板「沙盒」", "icon": "🧱", "color": "#f59e0b"},
    {"name": "Cloady 云应用", "url": "https://cloady.com", "note": "colday1 / colday2 两个账号 · 应用启动/停止/重启/日志/exec · 面板「沙盒」", "icon": "🟢", "color": "#34d399"},
]

# EdgeSSH（Cloudflare Workers 原生 WebSSH，ssh.talay.cc.cd）中已接入面板的服务器
EDGESSH_URL = "https://ssh.talay.cc.cd"
FR_SERVERS = [
    {"name": "lxi2", "user": "caiyun", "host": "panel.lxi.be", "port": "2222", "country": "France", "icon": "🇫🇷", "ip": "212.227.88.145", "note": "有效期余 6 个月+"},
    {"name": "LXI", "user": "alimjan", "host": "panel.lxi.be", "port": "2222", "country": "France", "icon": "🇫🇷", "ip": "212.227.88.145", "note": "有效期余 6 个月+"},
    {"name": "Altare", "user": "root", "host": "sg-sgp07.altare.global", "port": "26008", "country": "Netherlands", "icon": "🇳🇱", "ip": "172.241.7.103", "note": ""},
    {"name": "f4h4g", "user": "root", "host": "38.39.30.239", "port": "22", "country": "Hong Kong, China", "icon": "🇭🇰", "ip": "38.39.30.239", "note": ""},
]

# ============================================================ config / auth
def load_conf():
    with open(CONF_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_conf(c):
    tmp = CONF_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONF_PATH)

def pbkdf2(pw, salt_hex, iters=120000):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), iters).hex()

def check_password(conf, pw):
    return hmac.compare_digest(pbkdf2(pw, conf["pass_salt"]), conf["pass_hash"])

def b32decode(s):
    s = s.strip().upper().replace(" ", "")
    return base64.b32decode(s + "=" * ((-len(s)) % 8))

def totp_at(secret, counter):
    h = hmac.new(b32decode(secret), struct.pack(">Q", counter), hashlib.sha1).digest()
    o = h[-1] & 0x0F
    return str((struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % (10 ** DIGITS)).zfill(DIGITS)

def verify_totp(secret, code, last_counter=0):
    code = "".join(ch for ch in str(code) if ch.isdigit())
    if len(code) != DIGITS:
        return None
    now = int(time.time() // STEP)
    for c in (now - 1, now, now + 1):
        if c <= last_counter:
            continue
        if hmac.compare_digest(totp_at(secret, c), code):
            return c
    return None

def otpauth_uri(conf):
    return ("otpauth://totp/" + urllib.parse.quote("Solare:" + conf["user"]) +
            "?secret=" + conf["totp_secret"] + "&issuer=Solare&algorithm=SHA1&digits=6&period=30")

def qr_data_uri(uri):
    import qrcode
    q = qrcode.QRCode(border=2, box_size=8, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(uri); q.make(fit=True)
    img = q.make_image(fill_color="#0f1722", back_color="#ffffff")
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def authed():
    s = app.storage.user
    return bool(s.get("auth")) and float(s.get("exp", 0)) > time.time()

# ============================================================ Google OAuth
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
PANEL_PUBLIC_URL = os.environ.get("PANEL_PUBLIC_URL", "https://panel.caiyun.work").rstrip("/")
_GOOGLE_STATES = {}


def google_redirect_uri():
    return PANEL_PUBLIC_URL + "/auth/google/callback"


def google_settings(conf=None):
    c = conf if conf is not None else load_conf()
    cid = (c.get("google_client_id") or "").strip()
    sec = (c.get("google_client_secret") or "").strip()
    raw = str(c.get("google_allowed") or "").replace(";", ",").replace("\n", ",")
    allowed = [x.strip().lower() for x in raw.split(",") if x.strip()]
    enabled = bool(c.get("google_enabled", True))
    return {"client_id": cid, "client_secret": sec, "allowed": allowed, "enabled": enabled,
            "configured": bool(cid and sec), "active": bool(cid and sec and enabled and allowed)}


def google_auth_url():
    g = google_settings(load_conf())
    state = base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("=")
    now = time.time()
    for k, v in list(_GOOGLE_STATES.items()):
        if v < now:
            _GOOGLE_STATES.pop(k, None)
    _GOOGLE_STATES[state] = now + 600
    q = urllib.parse.urlencode({
        "client_id": g["client_id"], "redirect_uri": google_redirect_uri(),
        "response_type": "code", "scope": "openid email profile",
        "state": state, "prompt": "select_account", "access_type": "online",
    })
    return GOOGLE_AUTH_URL + "?" + q


def google_exchange(code):
    g = google_settings(load_conf())
    body = urllib.parse.urlencode({
        "code": code, "client_id": g["client_id"], "client_secret": g["client_secret"],
        "redirect_uri": google_redirect_uri(), "grant_type": "authorization_code",
    }).encode()
    hc, rb, err = tools._curl([
        GOOGLE_TOKEN_URL, "-X", "POST", "-H", "Content-Type: application/x-www-form-urlencoded",
        "--data-binary", "@-"], stdin_bytes=body, timeout=25)
    j = tools._jget(rb)
    if hc != 200 or not isinstance(j, dict) or not j.get("id_token"):
        msg = ""
        if isinstance(j, dict):
            msg = j.get("error_description") or j.get("error") or ""
        return {"ok": False, "error": f"换取令牌失败 HTTP {hc} {msg or err or rb[:120].decode('utf-8', 'replace')}".strip()[:200]}
    idt = j["id_token"]
    vc, vb, verr = tools._curl([GOOGLE_TOKENINFO_URL + "?id_token=" + urllib.parse.quote(idt)], timeout=20)
    vj = tools._jget(vb)
    if vc != 200 or not isinstance(vj, dict):
        return {"ok": False, "error": f"校验 id_token 失败 HTTP {vc} {verr or vb[:120].decode('utf-8', 'replace')}".strip()[:200]}
    if str(vj.get("aud") or "") != g["client_id"]:
        return {"ok": False, "error": "id_token 的 aud 与 Client ID 不匹配"}
    if str(vj.get("email_verified")).lower() not in ("true", "1"):
        return {"ok": False, "error": "Google 账号邮箱未验证"}
    try:
        if int(vj.get("exp") or 0) < time.time():
            return {"ok": False, "error": "id_token 已过期"}
    except Exception:
        pass
    return {"ok": True, "email": (vj.get("email") or "").lower(), "name": vj.get("name") or "",
            "picture": vj.get("picture") or "", "sub": vj.get("sub") or "", "hd": vj.get("hd") or "", "error": ""}


# ============================================================ GitHub OAuth
GITHUB_AUTH_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_API_USER = "https://api.github.com/user"
GITHUB_API_EMAILS = "https://api.github.com/user/emails"
_GITHUB_STATES = {}


def github_redirect_uri():
    return PANEL_PUBLIC_URL + "/auth/github/callback"


def github_settings(conf=None):
    c = conf if conf is not None else load_conf()
    cid = (c.get("github_client_id") or "").strip()
    sec = (c.get("github_client_secret") or "").strip()
    raw = str(c.get("github_allowed") or "").replace(";", ",").replace("\n", ",")
    allowed = [x.strip().lower().lstrip("@") for x in raw.split(",") if x.strip()]
    enabled = bool(c.get("github_enabled", True))
    return {"client_id": cid, "client_secret": sec, "allowed": allowed, "enabled": enabled,
            "configured": bool(cid and sec), "active": bool(cid and sec and enabled and allowed)}


def github_auth_url():
    g = github_settings(load_conf())
    state = base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("=")
    now = time.time()
    for k, v in list(_GITHUB_STATES.items()):
        if v < now:
            _GITHUB_STATES.pop(k, None)
    _GITHUB_STATES[state] = now + 600
    q = urllib.parse.urlencode({
        "client_id": g["client_id"], "redirect_uri": github_redirect_uri(),
        "response_type": "code", "scope": "read:user user:email",
        "state": state, "allow_signup": "false",
    })
    return GITHUB_AUTH_URL + "?" + q


def _github_api(url, token, timeout=20):
    hc, rb, err = tools._curl([
        url, "-H", "Accept: application/vnd.github+json",
        "-H", "Authorization: Bearer " + token,
        "-H", "User-Agent: solare-panel",
        "-H", "X-GitHub-Api-Version: 2022-11-28"], timeout=timeout)
    return hc, tools._jget(rb), err, rb


def github_exchange(code):
    g = github_settings(load_conf())
    body = urllib.parse.urlencode({
        "code": code, "client_id": g["client_id"], "client_secret": g["client_secret"],
        "redirect_uri": github_redirect_uri(),
    }).encode()
    hc, rb, err = tools._curl([
        GITHUB_TOKEN_URL, "-X", "POST", "-H", "Accept: application/json",
        "-H", "Content-Type: application/x-www-form-urlencoded",
        "--data-binary", "@-"], stdin_bytes=body, timeout=25)
    j = tools._jget(rb)
    if hc != 200 or not isinstance(j, dict) or not j.get("access_token"):
        msg = ""
        if isinstance(j, dict):
            msg = j.get("error_description") or j.get("error") or ""
        return {"ok": False, "error": f"换取令牌失败 HTTP {hc} {msg or err or rb[:120].decode('utf-8', 'replace')}".strip()[:200]}
    tok = j["access_token"]
    uc, uj, uerr, urb = _github_api(GITHUB_API_USER, tok)
    if uc != 200 or not isinstance(uj, dict) or not uj.get("login"):
        return {"ok": False, "error": f"读取 GitHub 用户信息失败 HTTP {uc} {uerr or urb[:120].decode('utf-8', 'replace')}".strip()[:200]}
    login = str(uj.get("login") or "")
    name = uj.get("name") or login
    email = (uj.get("email") or "").strip().lower()
    verified = bool(email)
    # /user 的公开邮箱可能为空或未验证：再查 /user/emails，只采用 verified 的邮箱
    ec, ej, eerr, erb = _github_api(GITHUB_API_EMAILS, tok)
    if ec == 200 and isinstance(ej, list):
        prim = [e for e in ej if isinstance(e, dict) and e.get("primary") and e.get("verified") and e.get("email")]
        if prim:
            email = str(prim[0]["email"]).strip().lower(); verified = True
        elif not verified:
            anyv = [e for e in ej if isinstance(e, dict) and e.get("verified") and e.get("email")]
            if anyv:
                email = str(anyv[0]["email"]).strip().lower(); verified = True
            else:
                email = ""
    if not verified:
        email = ""
    return {"ok": True, "login": login, "email": email, "verified": verified, "name": name,
            "avatar": uj.get("avatar_url") or "", "id": uj.get("id") or "", "error": ""}


# ============================================================ Gitee OAuth
GITEE_AUTH_URL = "https://gitee.com/oauth/authorize"
GITEE_TOKEN_URL = "https://gitee.com/oauth/token"
GITEE_API_USER = "https://gitee.com/api/v5/user"
_GITEE_STATES = {}


def gitee_redirect_uri():
    return PANEL_PUBLIC_URL + "/auth/gitee/callback"


def gitee_settings(conf=None):
    c = conf if conf is not None else load_conf()
    cid = (c.get("gitee_client_id") or "").strip()
    sec = (c.get("gitee_client_secret") or "").strip()
    raw = str(c.get("gitee_allowed") or "").replace(";", ",").replace("\n", ",")
    allowed = [x.strip().lower().lstrip("@") for x in raw.split(",") if x.strip()]
    enabled = bool(c.get("gitee_enabled", True))
    return {"client_id": cid, "client_secret": sec, "allowed": allowed, "enabled": enabled,
            "configured": bool(cid and sec), "active": bool(cid and sec and enabled and allowed)}


def gitee_auth_url():
    g = gitee_settings(load_conf())
    state = base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("=")
    now = time.time()
    for k, v in list(_GITEE_STATES.items()):
        if v < now:
            _GITEE_STATES.pop(k, None)
    _GITEE_STATES[state] = now + 600
    q = urllib.parse.urlencode({
        "client_id": g["client_id"], "redirect_uri": gitee_redirect_uri(),
        "response_type": "code", "scope": "user_info", "state": state,
    })
    return GITEE_AUTH_URL + "?" + q


def gitee_exchange(code):
    g = gitee_settings(load_conf())
    body = urllib.parse.urlencode({
        "grant_type": "authorization_code", "code": code,
        "client_id": g["client_id"], "client_secret": g["client_secret"],
        "redirect_uri": gitee_redirect_uri(),
    }).encode()
    hc, rb, err = tools._curl([
        GITEE_TOKEN_URL, "-X", "POST", "-H", "Accept: application/json",
        "-H", "Content-Type: application/x-www-form-urlencoded",
        "--data-binary", "@-"], stdin_bytes=body, timeout=25)
    j = tools._jget(rb)
    if hc != 200 or not isinstance(j, dict) or not j.get("access_token"):
        msg = ""
        if isinstance(j, dict):
            msg = j.get("error_description") or j.get("error") or ""
        return {"ok": False, "error": f"换取令牌失败 HTTP {hc} {msg or err or rb[:120].decode('utf-8', 'replace')}".strip()[:200]}
    tok = j["access_token"]
    uc, ub, uerr = tools._curl([GITEE_API_USER + "?access_token=" + urllib.parse.quote(tok),
                                "-H", "Accept: application/json", "-H", "User-Agent: solare-panel"], timeout=20)
    uj = tools._jget(ub)
    if uc != 200 or not isinstance(uj, dict) or not uj.get("login"):
        return {"ok": False, "error": f"读取 Gitee 用户信息失败 HTTP {uc} {uerr or ub[:120].decode('utf-8', 'replace')}".strip()[:200]}
    return {"ok": True, "login": str(uj.get("login") or ""), "name": uj.get("name") or uj.get("login") or "",
            "email": (uj.get("email") or "").strip().lower(), "avatar": uj.get("avatar_url") or "",
            "id": uj.get("id") or "", "error": ""}


def auth_msg_page(icon, title, text, color="#fca5a5"):
    ui.html(
        f'<div class="login-bg"><div style="width:520px;max-width:94vw;background:#0e1622;border:1px solid #1c2939;border-radius:20px;padding:36px 34px;text-align:center;box-shadow:0 40px 100px rgba(0,0,0,.6)">'
        f'<div style="font-size:40px;margin-bottom:10px">{icon}</div>'
        f'<h2 style="margin:0 0 8px;font-size:19px;color:{color}">{esc(title)}</h2>'
        f'<p style="color:#8494ab;font-size:13.5px;line-height:1.7;margin:0 0 20px">{esc(text)}</p>'
        f'<a href="/login" style="display:inline-block;padding:10px 22px;border-radius:10px;background:#16a35a;color:#04140b;font-weight:700;font-size:13.5px">返回登录</a>'
        f'</div></div>', sanitize=False)


# ============================================================ metrics
_CPU = {"t": None, "idle": None}

def cpu_percent():
    try:
        vals = [int(x) for x in open("/proc/stat").readline().split()[1:]]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0); total = sum(vals)
        prev = (_CPU["t"], _CPU["idle"]); _CPU["t"], _CPU["idle"] = total, idle
        if prev[0] is None or total <= prev[0]:
            return 0.0
        return round(max(0.0, 100.0 * (1 - (idle - prev[1]) / (total - prev[0]))), 1)
    except Exception:
        return 0.0

def mem_info():
    d = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1); d[k] = int(v.strip().split()[0]) * 1024
    except Exception:
        pass
    total = d.get("MemTotal", 0); avail = d.get("MemAvailable", d.get("MemFree", 0))
    return max(total - avail, 0), total

def disk_info(path=BASE_DIR):
    try:
        st = os.statvfs(path); total = st.f_blocks * st.f_frsize; free = st.f_bavail * st.f_frsize
        return total - free, total
    except Exception:
        return 0, 0

def uptime_sec():
    try:
        return int(float(open("/proc/uptime").read().split()[0]))
    except Exception:
        return int(time.time() - T0)

def procs_count():
    n = 0
    try:
        for pid in os.listdir("/proc"):
            if pid.isdigit():
                try:
                    if open(f"/proc/{pid}/cmdline", "rb").read(): n += 1
                except Exception:
                    pass
    except Exception:
        pass
    return n

def cloudflared_up():
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\x00", b" ").decode("utf-8", "replace")
            except Exception:
                continue
            if "cloudflared" in cmd and "tunnel" in cmd:
                return True
    except Exception:
        pass
    return False

def exec_local(cmd):
    try:
        p = subprocess.run(["/bin/bash", "-lc", cmd], cwd=BASE_DIR, capture_output=True, text=True, errors="replace", timeout=25)
        return {"rc": p.returncode, "output": p.stdout[-20000:], "stderr": p.stderr[-8000:]}
    except subprocess.TimeoutExpired:
        return {"rc": 124, "output": "", "stderr": "执行超时（25 秒）"}
    except Exception as e:
        return {"rc": 1, "output": "", "stderr": str(e)}

def fmt_b(n):
    if n is None: return "—"
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return (f"{int(n)} {u}" if u == "B" else f"{n:.1f} {u}")
        n /= 1024.0

def fmt_uptime(s):
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return (f"{d} 天 " if d else "") + f"{h} 时 {m} 分"

def esc(s):
    return html.escape(str(s), quote=True)

# ============================================================ borg / logs helpers
BORG_ENV = {
    **os.environ,
    "BORG_RSH": "/home/container/bin/borg-ssh.sh",
    "BORG_REPO": "ssh://zupd1g6t@zupd1g6t.repo.borgbase.com/./repo",
    "BORG_PASSCOMMAND": "cat /home/container/.config/borg/passphrase.txt",
    "BORG_BASE_DIR": BASE_DIR,
    "HOME": BASE_DIR,
}

def run_borg_backup(trigger="手动"):
    logstore.add("备份", "INFO", f"开始备份（触发：{trigger}）")
    t0 = time.time()
    try:
        p = subprocess.run(["/bin/bash", os.path.join(BASE_DIR, "bin", "borg_backup.sh"), trigger],
                           cwd=BASE_DIR, capture_output=True, text=True, errors="replace", timeout=900)
        rc = p.returncode
        err = (p.stderr or "").strip().splitlines()[-1:] or [""]
    except subprocess.TimeoutExpired:
        rc, err = 124, ["备份脚本超时（900 秒）"]
    except Exception as e:
        rc, err = 1, [str(e)]
    logstore.collect()
    if rc == 0:
        logstore.add("备份", "INFO", f"备份任务完成（{trigger}），耗时 {time.time() - t0:.1f} 秒")
        push_notify("备份完成", f"BorgBase 备份（{trigger}）成功，耗时 {time.time() - t0:.1f} 秒，归档已推送至 eu-mysolar 仓库。", "INFO", "备份")
    else:
        logstore.add("备份", "ERROR", f"备份任务失败（{trigger}）：退出码 {rc} {err[0]}"[:500])
        push_notify("备份失败", f"BorgBase 备份（{trigger}）失败：退出码 {rc} {err[0]}", "ERROR", "备份")
    _BORG_CACHE["t"] = 0
    return rc

_BORG_CACHE = {"t": 0, "data": None}

def borg_status(force=False):
    """读取 BorgBase 仓库状态 + 最近归档（带 60 秒缓存）。"""
    if not force and _BORG_CACHE["data"] and time.time() - _BORG_CACHE["t"] < 60:
        return _BORG_CACHE["data"]
    info = {"ok": False, "repo": BORG_ENV["BORG_REPO"], "id": "—", "archives": 0, "last_name": "—",
            "last_time": "—", "last_size": "—", "total_size": "—", "last_rc": None, "error": ""}
    try:
        p = subprocess.run([os.path.join(BASE_DIR, "bin", "borg"), "info", "--json"], cwd=BASE_DIR,
                           env=BORG_ENV, capture_output=True, text=True, errors="replace", timeout=25)
        if p.returncode == 0:
            j = json.loads(p.stdout)
            r = j.get("repository", {})
            info["ok"] = True
            info["id"] = (r.get("id") or "")[:16]
            info["total_size"] = fmt_b((j.get("cache", {}).get("stats", {}) or {}).get("unique_csize"))
            pl = subprocess.run([os.path.join(BASE_DIR, "bin", "borg"), "list", "--json"], cwd=BASE_DIR,
                                env=BORG_ENV, capture_output=True, text=True, errors="replace", timeout=25)
            arch = []
            if pl.returncode == 0:
                try:
                    arch = json.loads(pl.stdout).get("archives") or []
                except Exception:
                    arch = []
            info["archives"] = len(arch)
            if arch:
                a = arch[-1] if isinstance(arch[-1], dict) else {}
                info["last_name"] = a.get("name", "—")
                tv = a.get("time") or a.get("start")
                try:
                    if isinstance(tv, str):
                        import datetime as _dt
                        d = _dt.datetime.fromisoformat(tv.replace("Z", "+00:00"))
                        if d.tzinfo is not None:
                            d = d.astimezone()
                        info["last_time"] = d.strftime("%Y-%m-%d %H:%M")
                    else:
                        info["last_time"] = time.strftime("%Y-%m-%d %H:%M", time.localtime(tv))
                except Exception:
                    info["last_time"] = "—"
                st = a.get("stats") or {}
                info["last_size"] = fmt_b(st.get("deduplicated_size") if st.get("deduplicated_size") is not None else st.get("compressed_size"))
        else:
            info["error"] = (p.stderr or p.stdout or "").strip().splitlines()[-1][:200] if (p.stderr or p.stdout).strip() else f"exit {p.returncode}"
    except Exception as e:
        info["error"] = str(e)[:200]
    # 最近一次备份脚本日志里的结果
    try:
        tail = open(os.path.join(BASE_DIR, ".panel", "logs", "borg.log"), "rb").read()[-6000:].decode("utf-8", "replace")
        lines = [l for l in tail.splitlines() if l.strip()]
        if lines:
            info["last_line"] = lines[-1][:200]
            info["last_rc"] = 0 if "备份结束（成功）" in tail.splitlines()[-1] else None
    except Exception:
        pass
    _BORG_CACHE["t"] = time.time()
    _BORG_CACHE["data"] = info
    return info

# ============================================================ styles
STYLE = r"""
:root{--bg:#0a0f16;--side:#0d141e;--card:#121a27;--card2:#0f1723;--line:#1e2b3d;--line2:#26364c;--txt:#e7edf5;--mut:#8494ab;--dim:#5d6b80;--green:#2dd47a;--green2:#16a35a;--red:#f87171;--amber:#fbbf24;--blue:#38bdf8}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--txt);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
body{font-size:14px;line-height:1.6}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-thumb{background:#27364b;border-radius:6px}
a{color:inherit;text-decoration:none}
.nicegui-content{padding:0!important;margin:0!important}
/* ============ login ============ */
.login-bg{min-height:100vh;width:100%;flex:1 1 auto;display:flex;align-items:center;justify-content:center;padding:24px;background:
 radial-gradient(900px 520px at 12% -10%,rgba(45,212,122,.16) 0%,transparent 60%),
 radial-gradient(800px 480px at 105% 110%,rgba(56,189,248,.13) 0%,transparent 55%),#070b11}
.login-wrap{display:flex;width:940px;max-width:100%;min-height:560px;border-radius:22px;overflow:hidden;border:1px solid #1c2939;box-shadow:0 40px 100px rgba(0,0,0,.65);background:#0e1622}
.login-wrap>div:first-child{display:flex;flex:1.08;min-width:0}
.login-hero{flex:1;min-width:0;padding:42px 40px;display:flex;flex-direction:column;justify-content:space-between;gap:26px;position:relative;overflow:hidden;background:linear-gradient(155deg,#0f2130 0%,#0b2a25 60%,#0c1f1b 100%)}
.login-hero::before{content:"";position:absolute;right:-110px;top:-110px;width:360px;height:360px;border-radius:50%;background:radial-gradient(circle,rgba(45,212,122,.30),transparent 65%)}
.login-hero::after{content:"";position:absolute;left:-80px;bottom:-120px;width:280px;height:280px;border-radius:50%;background:radial-gradient(circle,rgba(56,189,248,.16),transparent 65%)}
.brand-row{display:flex;align-items:center;gap:12px;font-size:21px;font-weight:700;letter-spacing:.5px;position:relative;z-index:1}
.brand-logo{width:40px;height:40px;border-radius:11px;background:linear-gradient(135deg,#2dd47a,#0e9d6a);display:flex;align-items:center;justify-content:center;box-shadow:0 8px 22px rgba(45,212,122,.35);font-size:19px}
.login-hero h2{font-size:27px;line-height:1.35;margin:0 0 10px;font-weight:700;letter-spacing:.3px}
.login-hero p{color:#9db2c8;margin:0;font-size:13px;max-width:330px}
.hero-feats{display:flex;flex-direction:column;gap:12px;position:relative;z-index:1}
.hero-feats div{display:flex;align-items:center;gap:10px;color:#cfe0ef;font-size:13px}
.hero-feats i{width:28px;height:28px;border-radius:8px;background:rgba(45,212,122,.14);color:#5be59c;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:13px;border:1px solid rgba(45,212,122,.2)}
.login-form{flex:1;min-width:0;padding:46px 42px;display:flex;flex-direction:column;justify-content:center;background:#0f1826;overflow:hidden}
.login-form .q-field,.login-form .q-field__inner,.login-form .q-field__control-container{min-width:0}
.login-form h3{margin:0 0 4px;font-size:21px;font-weight:650}
.login-sub{color:var(--mut);font-size:12.5px;margin-bottom:24px}
.login-form .q-field{width:100%}
.login-form .q-field__label{color:#7f90a8!important}
.login-form .q-field--outlined .q-field__control{background:#0a121d;border-radius:10px;height:46px}
.login-form .q-field--outlined .q-field__control:before{border:1px solid #223247}
.login-form .q-field--focused .q-field__control:after{border:1px solid var(--green)}
.login-form .q-field__native,.login-form .q-field__prefix,.login-form .q-field__input{color:var(--txt)!important;font-size:14px}
.otp-field input{letter-spacing:6px;font-size:17px!important;font-variant-numeric:tabular-nums}
.btn-green{background:linear-gradient(180deg,#31d982,#16a35a)!important;color:#04140b!important;font-weight:700!important;border-radius:10px!important;height:46px;letter-spacing:2px;box-shadow:0 10px 24px rgba(34,197,94,.22)}
.btn-green::before{background:linear-gradient(180deg,#31d982,#16a35a)!important;box-shadow:none!important}
.btn-green .q-btn__content{color:#04140b!important;font-weight:700!important}
.login-foot{margin-top:14px;color:var(--dim);font-size:11.5px;text-align:center}
.login-sec{margin-top:18px;padding-top:14px;border-top:1px solid #1a2738;color:#5d6b80;font-size:11.5px;text-align:center}
.login-badge{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;border:1px solid rgba(45,212,122,.28);background:rgba(45,212,122,.08);color:#7fe3ae;font-size:11.5px;margin-bottom:16px;width:fit-content}
.login-hero h2{font-size:29px;line-height:1.32;margin:0 0 12px;font-weight:700;letter-spacing:.3px}
.login-hero p{color:#9db2c8;margin:0;font-size:13px;max-width:340px}
@media (max-width:820px){
 html,body{overflow-x:hidden}
 .login-bg{padding:12px;align-items:flex-start;width:100%}
 .login-wrap{flex-direction:column;width:100%;max-width:100%;min-height:0;margin:auto 0}
 .login-wrap>div:first-child{flex:none}
 .login-hero{padding:26px 24px;gap:16px}
 .login-hero h2{font-size:23px}
 .hero-feats{display:none}
 .login-form{padding:28px 24px}
 .login-third-t em{display:none}
 .btn-oauth{font-size:13px}
}
.login-or{display:flex;align-items:center;gap:10px;color:#5d6b80;font-size:11.5px;margin:14px 0 12px}
.login-or:before,.login-or:after{content:"";flex:1;height:1px;background:#1e2b3d}
.btn-google{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;height:42px;border-radius:10px;background:#fff;color:#1f1f1f;font-weight:600;font-size:13.5px;border:1px solid #dadce0;text-decoration:none;transition:.15s}
.btn-google:hover{background:#f1f3f4}
.btn-github{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;height:42px;border-radius:10px;background:#24292f;color:#fff;font-weight:600;font-size:13.5px;border:1px solid #3d444d;text-decoration:none;transition:.15s;margin-top:10px}
.btn-github:hover{background:#32383f}
.btn-oauth-off{opacity:.45;cursor:not-allowed;filter:grayscale(.45);position:relative}
.btn-oauth-off:hover{background:inherit}
.login-third{margin-top:16px;padding-top:14px;border-top:1px solid #1a2738}
.login-third-t{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:4px 10px;font-size:11.5px;color:#7f90a8;margin-bottom:10px;min-width:0}
.login-third-t em{font-style:normal;color:#5d6b80}
.btn-oauth{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;height:42px;border-radius:10px;font-weight:600;font-size:13.5px;text-decoration:none;transition:.15s;border:1px solid transparent}
.btn-oauth.google{background:#fff;color:#1f1f1f;border-color:#dadce0}
.btn-oauth.google.on:hover{background:#f1f3f4}
.btn-oauth.github{background:#24292f;color:#fff;border-color:#3d444d;margin-top:10px}
.btn-oauth.github.on:hover{background:#32383f}
.btn-oauth.gitee{background:#c71d23;color:#fff;border-color:#a8151a;margin-top:10px}
.btn-oauth.gitee.on:hover{background:#b0191e}
.btn-oauth.off{opacity:.55;cursor:pointer;filter:grayscale(.5)}
.btn-oauth.off:hover{opacity:.8;filter:grayscale(.15)}
.btn-oauth .tag{font-size:10px;font-weight:500;padding:1px 6px;border-radius:999px;border:1px solid currentColor;opacity:.75;margin-left:2px}
/* ============ shell ============ */
.shell{display:flex;min-height:100vh;width:100%;background:var(--bg)}
.sidebar{width:224px;flex:none;background:linear-gradient(180deg,#0d1520 0%,#0a1119 100%);border-right:1px solid var(--line);display:flex;flex-direction:column;position:sticky;top:0;height:100vh}
.sb-brand{display:flex;align-items:center;gap:11px;padding:20px 18px 16px;font-weight:700;font-size:16px;letter-spacing:.4px}
.sb-brand .brand-logo{width:34px;height:34px;border-radius:9px;font-size:16px;box-shadow:0 6px 16px rgba(45,212,122,.3)}
.sb-brand small{display:block;font-size:10.5px;font-weight:500;color:var(--dim);letter-spacing:1px}
.sb-nav{flex:1;padding:6px 12px;display:flex;flex-direction:column;gap:4px}
.nav-btn{width:100%;justify-content:flex-start!important;color:#9aabc1!important;border-radius:10px!important;height:42px;font-size:13.5px!important;font-weight:500!important;padding:0 12px!important;margin:0!important}
.nav-btn .q-btn__content{justify-content:flex-start;gap:10px}
.nav-btn:hover{background:#141f2e!important;color:#fff!important}
.nav-btn.active{background:linear-gradient(90deg,rgba(45,212,122,.2),rgba(45,212,122,.04))!important;color:#eafff3!important;box-shadow:inset 3px 0 0 var(--green)}
.nav-btn.active .q-icon{color:var(--green)}
.sb-foot{padding:14px 18px;border-top:1px solid var(--line);font-size:11.5px;color:var(--dim);line-height:1.7}
.sb-foot b{color:#9fb3c9;font-weight:500}
.main-col{flex:1;min-width:0;display:flex;flex-direction:column}
.topbar{height:58px;display:flex;align-items:center;justify-content:space-between;padding:0 26px;border-bottom:1px solid var(--line);background:rgba(10,15,22,.86);backdrop-filter:blur(10px);position:sticky;top:0;z-index:20}
.crumb{font-size:13px;color:var(--mut)}
.crumb b{color:var(--txt);font-weight:600}
.top-right{display:flex;align-items:center;gap:14px;font-size:12.5px;color:var(--mut)}
.clock{font-variant-numeric:tabular-nums}
.user-chip{display:inline-flex;align-items:center;gap:7px;padding:4px 12px;border-radius:99px;background:#111b29;border:1px solid var(--line);color:#c6d3e3}
.content{padding:24px 26px 48px;flex:1}
.page-head{display:flex;align-items:flex-end;justify-content:space-between;margin-bottom:18px;gap:12px;flex-wrap:wrap}
.page-head h1{margin:0;font-size:20px;font-weight:700;letter-spacing:.3px}
.page-head p{margin:2px 0 0;color:var(--mut);font-size:12.5px}
/* ============ cards ============ */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:18px}
.kpi{background:linear-gradient(180deg,#131c2b,#101825);border:1px solid var(--line);border-radius:16px;padding:16px 18px;position:relative;overflow:hidden}
.kpi::after{content:"";position:absolute;right:-30px;top:-30px;width:96px;height:96px;border-radius:50%;background:radial-gradient(circle,rgba(45,212,122,.12),transparent 70%)}
.kpi .kl{font-size:12px;color:var(--mut);display:flex;justify-content:space-between;align-items:center}
.kpi .kv{font-size:25px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums;letter-spacing:.3px}
.kpi .kv small{font-size:12px;font-weight:500;color:var(--mut);margin-left:4px}
.kpi .ks{font-size:11.5px;color:var(--dim);margin-top:2px}
.acct-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px;margin-bottom:20px}
.acct-card{background:linear-gradient(180deg,#131c2b 0%,#101825 100%);border:1px solid var(--line);border-radius:18px;padding:18px 18px 16px;position:relative;overflow:hidden}
.acct-card::before{content:"";position:absolute;inset:0 0 auto 0;height:3px;background:linear-gradient(90deg,var(--ac),transparent 75%)}
.acct-top{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.acct-ava{width:42px;height:42px;border-radius:12px;flex:none;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:17px;color:#08120c;background:linear-gradient(135deg,var(--ac),rgba(255,255,255,.25));box-shadow:0 8px 18px rgba(0,0,0,.3)}
.acct-name{font-size:16px;font-weight:700;display:flex;align-items:center;gap:8px}
.plan-chip{font-size:10.5px;font-weight:600;padding:1px 8px;border-radius:99px;color:var(--ac);background:color-mix(in srgb,var(--ac) 14%,transparent);border:1px solid color-mix(in srgb,var(--ac) 32%,transparent);letter-spacing:.5px}
.acct-mail{font-size:12px;color:var(--mut);margin-top:1px;word-break:break-all}
.acct-slots{margin-left:auto;text-align:right;font-size:11.5px;color:var(--mut);line-height:1.5}
.acct-slots b{display:block;font-size:13px;color:var(--txt);font-weight:600}
.alloc{background:#0c1420;border:1px solid #182437;border-radius:12px;padding:12px 14px;margin-bottom:14px;display:grid;gap:9px}
.alloc-row{display:flex;justify-content:space-between;font-size:11.5px;color:var(--mut)}
.alloc-row b{color:#cfdaea;font-weight:600;font-variant-numeric:tabular-nums}
.abar{height:5px;border-radius:4px;background:#1a2637;overflow:hidden;margin-top:4px}
.abar i{display:block;height:100%;border-radius:4px;background:linear-gradient(90deg,var(--ac),color-mix(in srgb,var(--ac) 55%,#fff 15%))}
.srv{background:#0e1725;border:1px solid #1c2a3d;border-radius:13px;padding:13px 14px;margin-top:10px;transition:.15s}
.srv:hover{border-color:#2c4260;transform:translateY(-1px)}
.srv-head{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.srv-head b{font-size:14px;font-weight:650}
.live-dot{width:8px;height:8px;border-radius:50%;background:var(--green);box-shadow:0 0 0 3px rgba(45,212,122,.16);display:inline-block}
.sw{font-size:10.5px;padding:1px 7px;border-radius:6px;background:#17263b;color:#8fb4d9;border:1px solid #223651}
.srv-state{margin-left:auto;font-size:11px;color:#5fe59b;background:rgba(45,212,122,.1);padding:1px 9px;border-radius:99px;border:1px solid rgba(45,212,122,.22)}
.srv-meta{font-size:11.5px;color:var(--mut);margin:5px 0 8px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.srv-chips{display:flex;gap:6px;flex-wrap:wrap}
.chipx{font-size:11px;padding:2px 9px;border-radius:7px;background:#101c2c;border:1px solid #1f3047;color:#a9bdd6}
.chipx b{color:#e3edf8;font-weight:600}
.srv-live{margin-top:9px;display:grid;gap:6px}
.slv{display:flex;align-items:center;gap:8px;font-size:11px;color:var(--mut)}
.slv .bar{flex:1;height:4px;background:#182435;border-radius:3px;overflow:hidden}
.slv .bar i{display:block;height:100%;border-radius:3px;background:linear-gradient(90deg,#22c55e,#5eead4)}
.slv b{width:42px;text-align:right;color:#cbd8e8;font-variant-numeric:tabular-nums;font-weight:500}
.panel{background:linear-gradient(180deg,#131c2b,#101825);border:1px solid var(--line);border-radius:18px;overflow:hidden;margin-bottom:18px}
.panel-head{height:54px;padding:0 20px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);gap:12px}
.panel-head .ttl{font-size:14.5px;font-weight:650}
.panel-head .ttl span{font-weight:400;font-size:12px;color:var(--mut);margin-left:8px}
.panel-body{padding:16px 20px}
/* ============ terminal ============ */
.term-select{min-width:330px}
.term-select .q-field__control{background:#0a121d!important;border-radius:10px!important;min-height:38px}
.term-cap{font-size:12px;color:#8494ab}
.term-select .q-field__native,.term-select .q-field__input{color:var(--txt)!important}
.term-select .q-field__label{color:#7f90a8!important}
.term-wrap{background:#070b11;border-top:1px solid #1a2534}
.term-out{height:calc(100vh - 380px);min-height:240px;overflow:auto;padding:14px 16px;font:12.5px/1.6 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-all;color:#cfd9e6}
.term-out .tp{color:#4ade80}
.term-out .tc{color:#e6edf5}
.term-out .te{color:#fca5a5}
.term-out .tn{color:#93c5fd}
.term-inrow{display:flex;align-items:center;gap:8px;border-top:1px solid #1a2534;padding:8px 12px;background:#0a1019}
.term-inrow .ps1{color:#4ade80;font:13px ui-monospace,monospace;padding-left:4px}
.term-inrow .q-field{flex:1}
.term-inrow .q-field__control{background:transparent!important;min-height:36px}
.term-inrow .q-field__native{color:#e6edf5!important;font:13px ui-monospace,monospace!important}
.term-inrow .q-field--outlined .q-field__control:before{border-color:#1e2c40!important}
.term-inrow .q-field--outlined .q-field__control:after{border-color:var(--green)!important}
.ghost-btn{color:#a9bdd6!important;border:1px solid var(--line2)!important;border-radius:9px!important}
.target-bar{display:flex;align-items:center;gap:10px;padding:10px 20px;background:#0c1421;border-bottom:1px solid #172334;font-size:12.5px;color:#a9bdd6;flex-wrap:wrap}
.target-bar .warn{color:#fcd34d}
.target-bar .ok{color:#5fe59b}
/* ============ files/service ============ */
.file-head{display:flex;align-items:center;justify-content:space-between;padding:10px 20px;border-bottom:1px solid var(--line);gap:10px;flex-wrap:wrap}
.pathx{display:flex;align-items:center;gap:4px;flex-wrap:wrap;font-size:12.5px;color:var(--mut)}
.pathx .pb{color:#8fc4ff!important;min-height:26px!important;padding:0 6px!important;font-size:12.5px!important}
.file-row{display:flex;align-items:center;gap:12px;padding:8px 20px;border-bottom:1px solid #16202f;font-size:13px}
.file-row:last-child{border-bottom:0}
.file-row:hover{background:#152031}
.file-row .fname{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.file-row .fsize{width:100px;text-align:right;color:var(--mut);font-size:12px;font-variant-numeric:tabular-nums}
.file-row .ftime{width:140px;text-align:right;color:var(--dim);font-size:12px}
.svc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}
.svc-card{display:flex;flex-direction:column;gap:6px;background:linear-gradient(180deg,#131c2b,#101825);border:1px solid var(--line);border-radius:16px;padding:16px 18px;transition:.15s}
.svc-card:hover{border-color:#2e4a6b;transform:translateY(-2px)}
.svc-ico{width:38px;height:38px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:19px;background:#0e1928;border:1px solid #1e2f46}
.svc-card b{font-size:14.5px;margin-top:4px}
.svc-card span{font-size:12px;color:var(--mut)}
.svc-card .go{color:var(--green);font-size:12px;margin-top:4px}
.secret{font:13px ui-monospace,monospace;background:#0a121d;border:1px solid var(--line2);border-radius:9px;padding:8px 12px;letter-spacing:1px;user-select:all;word-break:break-all;color:#d7e3f1}
.qr-box{background:#fff;padding:8px;border-radius:12px;width:206px;height:206px;display:flex;align-items:center;justify-content:center}
.qr-box img{width:190px;height:190px;display:block}
/* ============ logs ============ */
.borg-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}
.borg-cell{background:#0c1420;border:1px solid #182437;border-radius:12px;padding:11px 13px}
.borg-cell .bl{font-size:11.5px;color:var(--mut)}
.borg-cell .bv{font-size:14px;font-weight:650;margin-top:3px;word-break:break-all;font-variant-numeric:tabular-nums}
.borg-cell .bv.mono{font:12px ui-monospace,Menlo,Consolas,monospace;color:#9fd3ff}
.log-toolbar{display:flex;align-items:center;gap:10px;padding:12px 20px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.log-toolbar .q-field__control{background:#0a121d!important;border-radius:9px!important;min-height:36px}
.log-toolbar .q-field__native,.log-toolbar .q-field__input{color:var(--txt)!important;font-size:12.5px}
.log-toolbar .q-field__label{color:#7f90a8!important}
.log-q{width:250px}
.log-sel{width:132px}
.log-list{max-height:calc(100vh - 430px);min-height:280px;overflow:auto}
.log-row{display:flex;align-items:flex-start;gap:10px;padding:8px 20px;border-bottom:1px solid #16202f;font-size:12.5px}
.log-row:hover{background:#152031}
.log-row .lt{flex:none;width:142px;color:var(--dim);font:11.5px/1.7 ui-monospace,Menlo,Consolas,monospace}
.lbadge{flex:none;width:52px;text-align:center;font-size:10.5px;font-weight:700;border-radius:6px;padding:1px 0;margin-top:1px;letter-spacing:.4px}
.lbadge.INFO{color:#7dd3fc;background:rgba(56,189,248,.12);border:1px solid rgba(56,189,248,.28)}
.lbadge.WARN{color:#fcd34d;background:rgba(251,191,36,.12);border:1px solid rgba(251,191,36,.3)}
.lbadge.ERROR{color:#fca5a5;background:rgba(248,113,113,.12);border:1px solid rgba(248,113,113,.32)}
.lsrc{flex:none;width:46px;font-size:11px;color:#9db2c8;background:#111c2b;border:1px solid #1f3047;border-radius:6px;text-align:center;padding:1px 0;margin-top:1px}
.lmsg{flex:1;min-width:0;color:#cfd9e6;white-space:pre-wrap;word-break:break-all;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;line-height:1.6}
.log-row.ERROR .lmsg{color:#fecaca}
.ntf-row{display:flex;align-items:flex-start;gap:12px;padding:13px 20px;border-bottom:1px solid #16202f}
.ntf-row:hover{background:#152031}
.ntf-row.unread{background:rgba(45,212,122,.04)}
.ntf-dot{flex:none;width:8px;height:8px;border-radius:50%;margin-top:7px;background:#2b3a50}
.ntf-row.unread .ntf-dot{background:var(--green);box-shadow:0 0 8px rgba(45,212,122,.7)}
.ntf-main{flex:1;min-width:0}
.ntf-title{font-size:13.5px;font-weight:650;color:var(--txt);display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.ntf-body{font-size:12.5px;color:#a9bdd6;margin-top:4px;line-height:1.65;white-space:pre-wrap;word-break:break-word}
.ntf-meta{font-size:11px;color:var(--dim);margin-top:6px;font-family:ui-monospace,Menlo,Consolas,monospace}
.ntf-src{font-size:10.5px;color:#9db2c8;background:#111c2b;border:1px solid #1f3047;border-radius:6px;padding:0 6px;font-weight:500}
.ntf-empty{padding:38px;text-align:center;color:#5d6b80;font-size:13px}
.log-foot{display:flex;align-items:center;justify-content:space-between;padding:10px 20px;color:var(--mut);font-size:12px;border-top:1px solid var(--line);gap:10px;flex-wrap:wrap}
/* ============ toolbox ============ */
.tool-row{display:flex;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-top:12px}
.tool-row .q-field__control{background:#0a121d!important;border-radius:10px!important}
.tool-row .q-field__native,.tool-row .q-field__input,.tool-row .q-field__prefix,.tool-row .q-field__suffix{color:var(--txt)!important;font-size:12.5px}
.tool-row .q-field__label{color:#7f90a8!important}
.tool-sel{width:250px}
.tool-sel-sm{width:116px}
.tool-area .q-field__control{background:#0a121d!important;border-radius:10px!important}
.tool-area .q-field__native{color:var(--txt)!important;font-size:13px;line-height:1.7}
.tool-out{padding:0 20px 16px}
.tool-meta{font-size:12px;color:#9db2c8;line-height:1.8;display:flex;gap:14px;flex-wrap:wrap;align-items:center}
.tool-meta a{color:#7dd3fc;text-decoration:none}
.tool-meta a:hover{text-decoration:underline}
.tool-pre{margin:10px 0 0;padding:12px 14px;background:#070b11;border:1px solid #1a2534;border-radius:10px;color:#cfd9e6;font:12px/1.65 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-word;max-height:360px;overflow:auto}
.tool-pre.sm{max-height:200px}
.tts-audio{width:100%;max-width:560px;height:40px;margin-top:4px;filter:invert(.92) hue-rotate(180deg)}
.tts-err{color:#fca5a5;font-size:12.5px}
.tool-area textarea{direction:auto;unicode-bidi:plaintext}
.tool-tip{font-size:12px;color:#6f8198;line-height:1.7;margin-top:8px}
.q-uploader{background:#0c1420!important;border:1px dashed #24364f!important;border-radius:12px!important;box-shadow:none!important;max-width:100%!important}
.q-uploader__header{background:#11213a!important;color:#dbe7f5!important}
.q-uploader__header .q-btn,.q-uploader__header .q-uploader__title{color:#dbe7f5!important}
.q-uploader__header .q-linear-progress{background:rgba(45,212,122,.18)!important}
.q-uploader__list{background:#0a121d!important;min-height:46px!important;color:#9db2c8!important}
.q-uploader__subtitle{color:#9db2c8!important;opacity:1!important}
.tool-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
@media(max-width:900px){.sidebar{width:66px}.sb-brand span,.sb-brand small,.nav-btn .q-btn__content span,.sb-foot{display:none}.nav-btn{justify-content:center!important;padding:0!important}.acct-grid{grid-template-columns:1fr}.term-select{min-width:200px}}
"""

# ============================================================ html builders
def srv_live_html(sid, s):
    if not s.get("local"):
        return ""
    cpu = cpu_percent(); mu, mt = mem_info(); du, dt = disk_info()
    mp = round(100 * mu / mt, 1) if mt else 0
    dp = round(100 * du / dt, 1) if dt else 0
    return (f'<div class="srv-live">'
            f'<div class="slv"><span>CPU</span><div class="bar"><i style="width:{min(cpu,100)}%"></i></div><b>{cpu}%</b></div>'
            f'<div class="slv"><span>内存</span><div class="bar"><i style="width:{min(mp,100)}%"></i></div><b>{mp}%</b></div>'
            f'<div class="slv"><span>磁盘</span><div class="bar"><i style="width:{min(dp,100)}%"></i></div><b>{dp}%</b></div>'
            f'</div>')

def acct_card_html(acc):
    srvs = [s for s in SERVERS.values() if s["account"] == acc["id"]]
    q_total = acc["quota"]
    used_cpu = sum((s["cpu"] or 0) for s in srvs)
    used_ram = sum((s["ram"] or 0) for s in srvs)
    used_disk = sum((s["disk"] or 0) for s in srvs)
    used_slots = len(srvs)
    def bar(label, used, total, fmt):
        if total:
            pct = min(100.0, 100.0 * used / total)
            txt = f"{fmt(used)} / {fmt(total)}"
        else:
            pct, txt = 0, "待同步"
        return (f'<div><div class="alloc-row"><span>{label}</span><b>{txt}</b></div>'
                f'<div class="abar"><i style="width:{pct:.1f}%"></i></div></div>')
    known = any(s["cpu"] is not None for s in srvs)
    alloc = (bar("CPU 分配", used_cpu, q_total["cpu"], lambda v: f"{v:g}%") +
             bar("内存分配", used_ram, q_total["ram"], lambda v: fmt_b(v)) +
             bar("磁盘分配", used_disk, q_total["disk"], lambda v: fmt_b(v)))
    if not known:
        alloc = '<div class="alloc-row"><span>容器资源配额</span><b>待同步</b></div><div style="font-size:11px;color:#5d6b80;margin-top:-4px">该账号配额需登录 we.solare.cc 读取，暂未接入</div>'
    else:
        alloc += f'<div class="alloc-row" style="margin-top:-2px"><span>槽位</span><b>{used_slots} / {q_total["slots"]}</b></div>'
    srv_html = ""
    for s in srvs:
        chips = ""
        if s["cpu"] is not None:
            chips = (f'<span class="chipx">CPU <b>{s["cpu"]:g}%</b></span>'
                     f'<span class="chipx">内存 <b>{fmt_b(s["ram"])}</b></span>'
                     f'<span class="chipx">磁盘 <b>{fmt_b(s["disk"])}</b></span>')
        else:
            chips = '<span class="chipx">配额 <b>待同步</b></span>'
        srv_html += (f'<div class="srv">'
                     f'<div class="srv-head"><span class="live-dot"></span><b>{esc(s["name"])}</b>'
                     f'<span class="sw">{esc(s["sw"])}</span><span class="srv-state">运行中</span></div>'
                     f'<div class="srv-meta">{esc(s["node"])} · {esc(s["addr"])}</div>'
                     f'<div class="srv-chips">{chips}</div>{srv_live_html(None, s)}</div>')
    initial = acc["id"][0].upper()
    return (f'<div class="acct-card" style="--ac:{acc["color"]}">'
            f'<div class="acct-top"><div class="acct-ava">{initial}</div>'
            f'<div style="flex:1;min-width:0"><div class="acct-name">{esc(acc["id"])}<span class="plan-chip">{esc(acc["plan"])}</span></div>'
            f'<div class="acct-mail">{esc(acc["email"])}</div></div>'
            f'<div class="acct-slots">容器数<b>{len(srvs)} 台</b></div></div>'
            f'<div class="alloc">{alloc}</div>{srv_html}</div>')

def build_home_html():
    mu, mt = mem_info(); du, dt = disk_info(); cpu = cpu_percent(); up = uptime_sec()
    cf = cloudflared_up()
    online = sum(1 for _ in SERVERS)
    kpis = (
        f'<div class="kpi"><div class="kl"><span>账号</span><span>💠</span></div><div class="kv">{len(ACCOUNTS)}<small>个</small></div>'
        f'<div class="ks">{" / ".join(a["id"] for a in ACCOUNTS)}</div></div>'
        f'<div class="kpi"><div class="kl"><span>容器</span><span>📦</span></div><div class="kv">{online}<small>台运行中</small></div>'
        f'<div class="ks">{" · ".join(s["name"] for s in SERVERS.values())}</div></div>'
        f'<div class="kpi"><div class="kl"><span>本机 CPU</span><span>⚡</span></div><div class="kv">{cpu}<small>%</small></div>'
        f'<div class="ks">内存 {round(100*mu/mt,1) if mt else 0}% · 磁盘 {round(100*du/dt,1) if dt else 0}%</div></div>'
        f'<div class="kpi"><div class="kl"><span>本机运行时长</span><span>⏱</span></div><div class="kv" style="font-size:19px;margin-top:8px">{fmt_uptime(up)}</div>'
        f'<div class="ks">隧道 {"在线" if cf else "离线"} · 进程 {procs_count()} 个</div></div>'
    )
    cards = "".join(acct_card_html(a) for a in ACCOUNTS)
    return (f'<div class="page-head"><div><h1>资源总览</h1><p>按账号分组的资源卡片 · 每台容器归属、节点、配额与实时用量一目了然</p></div></div>'
            f'<div class="kpis">{kpis}</div><div class="acct-grid">{cards}</div>')

# ============================================================ pages
@ui.page("/login")
def login_page():
    ui.dark_mode(True)
    ui.add_head_html(f"<style>{STYLE}</style>")
    fails = {"n": 0, "until": 0}

    def do_login():
        if time.time() < fails["until"]:
            err.set_text(f"尝试过于频繁，请 {int(fails['until'] - time.time())} 秒后再试"); err.set_visibility(True); return
        conf = load_conf()
        u = (user_in.value or "").strip(); p = pass_in.value or ""; code = (code_in.value or "").strip()
        if not (hmac.compare_digest(u, conf["user"]) and check_password(conf, p)):
            fails["n"] += 1
            logstore.add("安全", "WARN", f"登录失败：用户名或密码错误（输入账号 {u[:32]!r}）")
            if fails["n"] >= 5:
                fails["n"] = 0; fails["until"] = time.time() + 300
                logstore.add("安全", "ERROR", "登录失败次数过多，已锁定 5 分钟")
                push_notify("登录告警：连续失败已锁定", "面板登录密码连续输错 5 次，已锁定 5 分钟。如非本人操作请尽快检查。", "ERROR", "安全")
            err.set_text("用户名或密码错误"); err.set_visibility(True); return
        c = verify_totp(conf["totp_secret"], code, conf.get("last_totp_counter", 0))
        if c is None:
            fails["n"] += 1
            logstore.add("安全", "WARN", f"登录失败：动态验证码无效或已使用（用户 {u!r}）")
            if fails["n"] >= 5:
                fails["n"] = 0; fails["until"] = time.time() + 300
                logstore.add("安全", "ERROR", "动态码连续错误 5 次，已锁定 5 分钟")
                push_notify("登录告警：动态码连续错误", "动态验证码连续错误 5 次，已锁定 5 分钟。如非本人操作请立即修改密码并检查 Authenticator。", "ERROR", "安全")
            err.set_text("动态验证码无效或已使用，请等 Authenticator 刷新出下 6 位再试"); err.set_visibility(True); return
        conf["last_totp_counter"] = c; save_conf(conf)
        logstore.add("安全", "INFO", f"登录成功：用户 {u}（TOTP 动态码验证通过）")
        push_notify("登录成功", f"用户 {u} 已通过 TOTP 动态码验证登录面板（{time.strftime('%Y-%m-%d %H:%M:%S')}）。", "INFO", "安全")
        app.storage.user.update({"auth": True, "user": u, "auth_method": "password", "exp": time.time() + SESSION_TTL})
        ui.navigate.to("/")

    with ui.element("div").classes("login-bg"):
        with ui.element("div").classes("login-wrap"):
            ui.html(
                '<div class="login-hero">'
                '<div class="brand-row"><div class="brand-logo">🛡</div><div>Solare 面板</div></div>'
                '<div><div class="login-badge">● 私有控制台 · 仅授权账号</div><h2>多账号容器<br>统一管理控制台</h2>'
                '<p>按账号分卡展示资源配额与容器用量，支持 Web 终端、文件浏览与动态码两步验证。</p></div>'
                '<div class="hero-feats"><div><i>👤</i>多个 Solare 账号 · 一屏总览</div><div><i>🖥️</i>Web 终端 · 下拉切换目标容器</div><div><i>🔐</i>Authenticator 动态码保护</div></div>'
                '</div>', sanitize=False)
            with ui.element("div").classes("login-form"):
                ui.html('<h3>欢迎登录</h3><div class="login-sub">输入用户名、密码与 6 位动态验证码</div>', sanitize=False)
                err = ui.label("").style("background:rgba(248,113,113,.12);border:1px solid rgba(248,113,113,.4);color:#fca5a5;padding:8px 12px;border-radius:9px;font-size:12.5px;margin-bottom:12px;width:100%")
                err.set_visibility(False)
                user_in = ui.input(label="用户名", autocomplete="username").props("outlined dense dark prepend-icon=person").classes("w-full mb-3")
                pass_in = ui.input(label="密码", password=True, password_toggle_button=True).props("outlined dense dark prepend-icon=lock").classes("w-full mb-3")
                code_in = ui.input(label="动态验证码（Authenticator）").props("outlined dense dark prepend-icon=shield inputmode=numeric maxlength=6 autocomplete=one-time-code").classes("w-full mb-1 otp-field")
                code_in.on("keydown.enter", lambda: do_login())
                pass_in.on("keydown.enter", lambda: do_login())
                ui.html('<div style="font-size:11.5px;color:#7f90a8;margin:2px 0 18px 2px">Microsoft Authenticator → Solare → 当前 6 位数字（30 秒刷新，一次有效）</div>', sanitize=False)
                ui.button("登 录", on_click=do_login).props("unelevated no-caps").classes("btn-green w-full")
                _g = google_settings(load_conf())
                _gh = github_settings(load_conf())
                _gt = gitee_settings(load_conf())
                _g_on = bool(_g["active"])
                _gh_on = bool(_gh["active"])
                _gt_on = bool(_gt["active"])
                _g_cls = "btn-oauth google " + ("on" if _g_on else "off")
                _gh_cls = "btn-oauth github " + ("on" if _gh_on else "off")
                _gt_cls = "btn-oauth gitee " + ("on" if _gt_on else "off")
                _g_svg = ('<svg width="16" height="16" viewBox="0 0 48 48"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.6 2.4 30.1 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.1C12.4 13.4 17.7 9.5 24 9.5z"/><path fill="#4285F4" d="M46.1 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.4c-.5 2.9-2.2 5.3-4.6 6.9l7.5 5.8c4.4-4 7-10 7-17.2z"/><path fill="#FBBC05" d="M10.5 28.7c-.5-1.5-.8-3.1-.8-4.7s.3-3.2.8-4.7l-7.9-6.1C1 16.3 0 20 0 24s1 7.7 2.6 10.8l7.9-6.1z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.8 2.2-8.4 2.2-6.3 0-11.6-3.9-13.5-9.8l-7.9 6.1C6.5 42.6 14.6 48 24 48z"/></svg>')
                _gh_svg = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>')
                _gt_svg = ('<svg width="16" height="16" viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#fff"/><text x="12" y="17" text-anchor="middle" font-size="15" font-weight="700" fill="#c71d23" font-family="Arial,Helvetica,sans-serif">G</text></svg>')
                _ntf = "Quasar.Notify.create({message:'%s 登录尚未开通，请管理员在「安全设置 → %s 账号登录」填写 OAuth 凭据并启用',color:'warning',position:'top',timeout:3500})"
                _g_html = (f'<a class="{_g_cls}" href="{esc(google_auth_url())}">{_g_svg}使用 Google 账号登录</a>' if _g_on
                            else f'<a href="javascript:void(0)" class="{_g_cls}" title="管理员尚未开通 Google 登录" onclick="{_ntf % ("Google", "Google")}">{_g_svg}使用 Google 账号登录<span class="tag">未开通</span></a>')
                _gh_html = (f'<a class="{_gh_cls}" href="{esc(github_auth_url())}">{_gh_svg}使用 GitHub 账号登录</a>' if _gh_on
                            else f'<a href="javascript:void(0)" class="{_gh_cls}" title="管理员尚未开通 GitHub 登录" onclick="{_ntf % ("GitHub", "GitHub")}">{_gh_svg}使用 GitHub 账号登录<span class="tag">未开通</span></a>')
                _gt_html = (f'<a class="{_gt_cls}" href="{esc(gitee_auth_url())}">{_gt_svg}使用 Gitee 账号登录</a>' if _gt_on
                            else f'<a href="javascript:void(0)" class="{_gt_cls}" title="管理员尚未开通 Gitee 登录" onclick="{_ntf % ("Gitee", "Gitee")}">{_gt_svg}使用 Gitee 账号登录<span class="tag">未开通</span></a>')
                ui.html(
                    '<div class="login-third">'
                    '<div class="login-third-t"><span>第三方账号登录</span><em>单点登录 · 免密码与动态码</em></div>'
                    + _g_html + _gh_html + _gt_html +
                    '</div>', sanitize=False)
                ui.html('<div class="login-sec">Solare Panel v2 · NiceGUI · 会话 8 小时有效</div>', sanitize=False)


@ui.page("/auth/google/callback")
def google_callback(request: Request):
    ui.dark_mode(True)
    ui.add_head_html(f"<style>{STYLE}</style>")
    if not google_settings(load_conf())["active"]:
        auth_msg_page("⚠️", "Google 登录未启用", "管理员尚未完成 Google OAuth 配置或已停用该登录方式。", "#fcd34d")
        return
    p = request.query_params
    errp = p.get("error") or ""
    code = p.get("code") or ""
    state = p.get("state") or ""
    st_exp = _GOOGLE_STATES.pop(state, None) if state else None
    if errp:
        logstore.add("安全", "WARN", f"Google 登录未完成：Google 返回 {errp[:60]}")
        auth_msg_page("✖️", "Google 登录已取消", f"Google 返回：{errp}。如需登录请重新点击「使用 Google 账号登录」。", "#fcd34d")
        return
    if not state or st_exp is None or st_exp < time.time():
        logstore.add("安全", "WARN", "Google 登录失败：state 无效或已过期")
        auth_msg_page("✖️", "登录请求已失效", "state 校验失败或已超过 10 分钟，请返回登录页重新发起 Google 登录。")
        return
    if not code:
        logstore.add("安全", "WARN", "Google 登录失败：回调缺少 code")
        auth_msg_page("✖️", "登录回调异常", "Google 未返回授权码，请返回登录页重试。")
        return
    r = google_exchange(code)
    if not r.get("ok"):
        logstore.add("安全", "WARN", f"Google 登录失败：{r.get('error')}")
        push_notify("Google 登录失败", f"Google OAuth 校验未通过：{r.get('error')}", "WARN", "安全")
        auth_msg_page("✖️", "Google 登录校验失败", str(r.get("error") or "未知错误"))
        return
    email = r["email"]
    g = google_settings(load_conf())
    if not g["allowed"] or email not in g["allowed"]:
        logstore.add("安全", "WARN", f"Google 登录被拒绝：{email} 不在允许邮箱列表")
        push_notify("Google 登录被拒绝", f"Google 账号 {email} 尝试登录面板，但不在允许邮箱列表。", "WARN", "安全")
        auth_msg_page("🚫", "该 Google 账号未获授权", f"{email} 不在允许登录的邮箱列表中，请联系管理员在 安全设置 → Google 账号登录 中添加。", "#fcd34d")
        return
    app.storage.user.update({"auth": True, "user": email, "auth_method": "google",
                             "name": r.get("name") or "", "exp": time.time() + SESSION_TTL})
    logstore.add("安全", "INFO", f"登录成功：用户 {email}（Google 账号认证{(' · ' + r['name']) if r.get('name') else ''}）")
    push_notify("登录成功", f"{email} 已通过 Google 账号登录面板（{time.strftime('%Y-%m-%d %H:%M:%S')}）。", "INFO", "安全")
    ui.navigate.to("/")


@ui.page("/auth/gitee/callback")
def gitee_callback(request: Request):
    ui.dark_mode(True)
    ui.add_head_html(f"<style>{STYLE}</style>")
    if not gitee_settings(load_conf())["active"]:
        auth_msg_page("⚠️", "Gitee 登录未启用", "管理员尚未完成 Gitee OAuth 配置或已停用该登录方式。", "#fcd34d")
        return
    p = request.query_params
    errp = p.get("error") or ""
    errdesc = p.get("error_description") or ""
    code = p.get("code") or ""
    state = p.get("state") or ""
    st_exp = _GITEE_STATES.pop(state, None) if state else None
    if errp:
        logstore.add("安全", "WARN", f"Gitee 登录未完成：Gitee 返回 {errp[:60]}")
        auth_msg_page("✖️", "Gitee 登录已取消", f"Gitee 返回：{errp}{('（' + errdesc + '）') if errdesc else ''}。如需登录请重新点击「使用 Gitee 账号登录」。", "#fcd34d")
        return
    if not state or st_exp is None or st_exp < time.time():
        logstore.add("安全", "WARN", "Gitee 登录失败：state 无效或已过期")
        auth_msg_page("✖️", "登录请求已失效", "state 校验失败或已超过 10 分钟，请返回登录页重新发起 Gitee 登录。")
        return
    if not code:
        logstore.add("安全", "WARN", "Gitee 登录失败：回调缺少 code")
        auth_msg_page("✖️", "登录回调异常", "Gitee 未返回授权码，请返回登录页重试。")
        return
    r = gitee_exchange(code)
    if not r.get("ok"):
        logstore.add("安全", "WARN", f"Gitee 登录失败：{r.get('error')}")
        push_notify("Gitee 登录失败", f"Gitee OAuth 校验未通过：{r.get('error')}", "WARN", "安全")
        auth_msg_page("✖️", "Gitee 登录校验失败", str(r.get("error") or "未知错误"))
        return
    login = r["login"]; email = (r.get("email") or "").lower()
    g = gitee_settings(load_conf())
    ok = login.lower() in g["allowed"] or (bool(email) and email in g["allowed"])
    if not ok:
        who = login + (f"（{email}）" if email else "")
        logstore.add("安全", "WARN", f"Gitee 登录被拒绝：@{login}{(' / ' + email) if email else ''} 不在允许列表")
        push_notify("Gitee 登录被拒绝", f"Gitee 账号 @{login} 尝试登录面板，但不在允许列表。", "WARN", "安全")
        auth_msg_page("🚫", "该 Gitee 账号未获授权", f"{who} 不在允许登录的列表中，请联系管理员在 安全设置 → Gitee 账号登录 中添加其 Gitee 用户名（不带 @）或邮箱。", "#fcd34d")
        return
    display = email or login
    app.storage.user.update({"auth": True, "user": display, "auth_method": "gitee",
                             "name": r.get("name") or "", "login": login, "exp": time.time() + SESSION_TTL})
    logstore.add("安全", "INFO", f"登录成功：用户 {display}（Gitee 账号认证 · @{login}{(' · ' + r['name']) if r.get('name') else ''}）")
    push_notify("登录成功", f"{display}（Gitee @{login}）已通过 Gitee 账号登录面板（{time.strftime('%Y-%m-%d %H:%M:%S')}）。", "INFO", "安全")
    ui.navigate.to("/")


@ui.page("/auth/github/callback")
def github_callback(request: Request):
    ui.dark_mode(True)
    ui.add_head_html(f"<style>{STYLE}</style>")
    if not github_settings(load_conf())["active"]:
        auth_msg_page("⚠️", "GitHub 登录未启用", "管理员尚未完成 GitHub OAuth 配置或已停用该登录方式。", "#fcd34d")
        return
    p = request.query_params
    errp = p.get("error") or ""
    errdesc = p.get("error_description") or ""
    code = p.get("code") or ""
    state = p.get("state") or ""
    st_exp = _GITHUB_STATES.pop(state, None) if state else None
    if errp:
        logstore.add("安全", "WARN", f"GitHub 登录未完成：GitHub 返回 {errp[:60]}")
        auth_msg_page("✖️", "GitHub 登录已取消", f"GitHub 返回：{errp}{('（' + errdesc + '）') if errdesc else ''}。如需登录请重新点击「使用 GitHub 账号登录」。", "#fcd34d")
        return
    if not state or st_exp is None or st_exp < time.time():
        logstore.add("安全", "WARN", "GitHub 登录失败：state 无效或已过期")
        auth_msg_page("✖️", "登录请求已失效", "state 校验失败或已超过 10 分钟，请返回登录页重新发起 GitHub 登录。")
        return
    if not code:
        logstore.add("安全", "WARN", "GitHub 登录失败：回调缺少 code")
        auth_msg_page("✖️", "登录回调异常", "GitHub 未返回授权码，请返回登录页重试。")
        return
    r = github_exchange(code)
    if not r.get("ok"):
        logstore.add("安全", "WARN", f"GitHub 登录失败：{r.get('error')}")
        push_notify("GitHub 登录失败", f"GitHub OAuth 校验未通过：{r.get('error')}", "WARN", "安全")
        auth_msg_page("✖️", "GitHub 登录校验失败", str(r.get("error") or "未知错误"))
        return
    login = r["login"]; email = (r.get("email") or "").lower()
    g = github_settings(load_conf())
    ok = login.lower() in g["allowed"] or (bool(email) and email in g["allowed"])
    if not ok:
        who = login + (f"（{email}）" if email else "")
        logstore.add("安全", "WARN", f"GitHub 登录被拒绝：@{login}{(' / ' + email) if email else ''} 不在允许列表")
        push_notify("GitHub 登录被拒绝", f"GitHub 账号 @{login}{('（' + email + '）') if email else ''} 尝试登录面板，但不在允许列表。", "WARN", "安全")
        auth_msg_page("🚫", "该 GitHub 账号未获授权", f"GitHub 账号 {who} 不在允许登录的列表中，请联系管理员在 安全设置 → GitHub 账号登录 中添加其 GitHub 用户名（不带 @）或已验证邮箱。", "#fcd34d")
        return
    display = email or login
    app.storage.user.update({"auth": True, "user": display, "auth_method": "github",
                             "name": r.get("name") or login, "login": login, "exp": time.time() + SESSION_TTL})
    logstore.add("安全", "INFO", f"登录成功：用户 {display}（GitHub 账号认证 · @{login}{(' · ' + r['name']) if r.get('name') else ''}）")
    push_notify("登录成功", f"{display}（GitHub @{login}）已通过 GitHub 账号登录面板（{time.strftime('%Y-%m-%d %H:%M:%S')}）。", "INFO", "安全")
    ui.navigate.to("/")


@ui.page("/")
def index_page():
    if not authed():
        return ui.navigate.to("/login")
    ui.dark_mode(True)
    ui.add_head_html(f"<style>{STYLE}</style>")

    state = {"view": "home", "term_target": "b79c11ff", "term_lines": [], "fdir": "."}
    home_holder = {}

    def do_logout():
        logstore.add("安全", "INFO", f"用户 {app.storage.user.get('user', 'admin')} 退出登录")
        app.storage.user.clear()
        ui.navigate.to("/login")

    with ui.element("div").classes("shell"):
        # ---------------- sidebar
        with ui.element("aside").classes("sidebar"):
            ui.html('<div class="sb-brand"><div class="brand-logo">🛡</div><div><span>Solare 面板</span><small>CONTAINER CONSOLE</small></div></div>', sanitize=False)
            with ui.element("div").classes("sb-nav"):
                nav_btns = {}
                NAV = [("home", "home", "资源总览"), ("term", "terminal", "Web 终端"), ("file", "folder_open", "文件管理"), ("logs", "article", "日志中心"), ("notify", "notifications", "通知中心"), ("tools", "handyman", "工具箱"), ("gpu", "developer_board", "算力卡"), ("sandbox", "cloud_queue", "沙盒"), ("serve", "hub", "平台外链"), ("cf", "cloud", "Cloudflare"), ("sec", "verified_user", "安全设置")]
                for key, icon, label in NAV:
                    nav_btns[key] = ui.button(label, icon=icon).props("flat no-caps align=left").classes("nav-btn")
            ui.html('<div class="sb-foot">版本 <b>v2.0</b> · NiceGUI<br>隧道 <b>panel.caiyun.work</b></div>', sanitize=False)

        # ---------------- main
        with ui.element("div").classes("main-col"):
            with ui.element("div").classes("topbar"):
                crumb = ui.html('<span class="crumb">Solare 面板 / <b>资源总览</b></span>', sanitize=False)
                with ui.element("div").classes("top-right"):
                    clock = ui.label("")
                    with ui.element("div").classes("flex items-center gap-1"):
                        ui.button("通知", icon="notifications_none", on_click=lambda: switch("notify")).props("flat no-caps dense").classes("ghost-btn")
                        bell_badge = ui.label("").style("min-width:18px;height:18px;border-radius:9px;background:#2dd47a;color:#04140b;font-size:10.5px;font-weight:700;align-items:center;justify-content:center;padding:0 5px")
                        bell_badge.set_visibility(False)
                    _um = app.storage.user.get("user", "admin"); _am = app.storage.user.get("auth_method")
                    _apfx = "G · " if _am == "google" else ("GH · " if _am == "github" else "👤 ")
                    ui.html(f'<span class="user-chip">{_apfx}{esc(_um)}</span>', sanitize=False)
                    ui.button("退出", icon="logout", on_click=do_logout).props("flat no-caps dense").classes("ghost-btn")

            @ui.refreshable
            def solare_power_panel():
                accts = list(tools.SOLARE_ACCOUNTS.keys())
                ovs = [(acc, tools.solare_overview(acc)) for acc in accts]
                with ui.element("div").classes("panel").style("margin-top:16px"):
                    with ui.element("div").classes("panel-head"):
                        ui.html('<div class="ttl">Solare 容器电源控制<span>me.solare.cc API 直连 · 账号 kscaiyun / alimjan581 / alimjan580 / new · 在面板内直接启停 / 重启，无需去官网</span></div>', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2"):
                            async def sp_refresh():
                                def _all():
                                    for _a in accts:
                                        tools.solare_overview(_a, True)
                                await run.io_bound(_all)
                                solare_power_panel.refresh()
                            ui.button("刷新", icon="refresh", on_click=sp_refresh).props("flat no-caps dense").classes("ghost-btn")
                    with ui.element("div").classes("panel-body"):
                        for acc, ov in ovs:
                            note = (tools.SOLARE_ACCOUNTS.get(acc) or {}).get("note") or acc
                            ui.html(f'<div style="font-size:12.5px;color:#8aa0b8;margin:6px 0 8px;font-weight:600">{esc(acc)} <span style="font-weight:400;color:#62748c">· {esc(note)}</span></div>', sanitize=False)
                            if not ov.get("ok"):
                                ui.html(f'<div class="tool-tip" style="color:#fca5a5;margin:0 0 10px">Solare API 连接失败（{esc(acc)}）：{esc(ov.get("error") or "未知错误")}</div>', sanitize=False)
                                continue
                            servers = ov.get("servers") or []
                            if not servers:
                                ui.html('<div class="tool-tip" style="margin:0 0 10px">该账号下暂无容器。</div>', sanitize=False)
                            for x in servers:
                                sid = x.get("id"); nm = x.get("name") or ""
                                stt = x.get("state") or "unknown"
                                upt = x.get("uptime") or 0
                                up_txt = f'{upt // 3600} 小时 {(upt % 3600) // 60} 分' if upt else "—"
                                live = (f'CPU {x.get("liveCpu", "—")}% · 内存 {x.get("liveRam", "—")} MB · 磁盘 {x.get("liveDisk", "—")} MB · 已运行 {up_txt}'
                                        if stt == "running" else "当前未运行")
                                col = "#5fe59b" if stt == "running" else ("#fbbf24" if stt in ("starting", "restarting") else "#fca5a5")
                                with ui.element("div").style("display:flex;align-items:center;gap:12px;padding:10px 12px;border:1px solid #182437;border-radius:10px;background:#0c1420;margin-bottom:8px"):
                                    ui.html(f'<div style="flex:1;min-width:0"><div style="font-size:13.5px;color:#e7edf5;font-weight:600">{esc(nm)} '
                                            f'<span style="font-family:ui-monospace,monospace;font-size:11px;color:#7f93ab">#{sid} · {esc(x.get("identifier") or "")} · {esc(x.get("egg") or "")}</span></div>'
                                            f'<div style="font-size:12px;color:#8aa0b8;margin-top:2px">状态 <span style="color:{col}">● {esc(stt)}</span> · {esc(live)}</div></div>', sanitize=False)

                                    def make_power(acc=acc, sid=sid, nm=nm, sig="restart"):
                                        async def go():
                                            res = await run.io_bound(tools.solare_power, acc, sid, sig)
                                            if res.get("ok"):
                                                logstore.add("容器", "INFO", f"Solare {acc}/{nm}（{sid}）电源信号 {sig} 已提交")
                                                ui.notify(f"已发送 {sig} 给 {nm}", type="positive", position="bottom-right")
                                                ui.timer(3, solare_power_panel.refresh, once=True)
                                            else:
                                                ui.notify(f"操作失败：{res.get('error')}", type="negative", position="bottom-right")
                                        return go
                                    ui.button("启动", icon="play_arrow", on_click=make_power(sig="start")).props("flat no-caps dense").classes("ghost-btn")
                                    ui.button("重启", icon="restart_alt", on_click=make_power(sig="restart")).props("flat no-caps dense").classes("ghost-btn")
                                    ui.button("停止", icon="stop", on_click=make_power(sig="stop")).props("flat no-caps dense").classes("ghost-btn")
                                    ui.button("强制停止", icon="bolt", on_click=make_power(sig="kill")).props("flat no-caps dense").classes("ghost-btn")

            @ui.refreshable
            def view_area():
                v = state["view"]
                if v == "home":
                    ui.html(build_home_html(), sanitize=False)
                    solare_power_panel()
                elif v == "term":
                    render_term()
                elif v == "file":
                    render_files()
                elif v == "logs":
                    render_logs()
                elif v == "notify":
                    render_notify()
                elif v == "tools":
                    render_tools()
                elif v == "gpu":
                    render_gpu()
                elif v == "sandbox":
                    render_sandbox()
                elif v == "serve":
                    render_services()
                elif v == "cf":
                    render_cloudflare()
                elif v == "sec":
                    render_security()

            with ui.element("main").classes("content"):
                view_area()

    TITLES = {"home": "资源总览", "term": "Web 终端", "file": "文件管理", "logs": "日志中心", "notify": "通知中心", "tools": "工具箱", "gpu": "算力卡", "sandbox": "沙盒", "serve": "平台外链", "cf": "Cloudflare", "sec": "安全设置"}

    def switch(v):
        state["view"] = v
        for k, b in nav_btns.items():
            b.classes(add="active" if k == v else "", remove="" if k == v else "active")
        crumb.content = f'<span class="crumb">Solare 面板 / <b>{TITLES[v]}</b></span>'
        view_area.refresh()

    for k, b in nav_btns.items():
        b.on_click(lambda k=k: switch(k))

    ui.timer(1.0, lambda: clock.set_text(time.strftime("%Y-%m-%d %H:%M:%S")))
    ui.timer(5.0, lambda: view_area.refresh() if state["view"] == "home" else None)

    def _gpu_tick():
        if state["view"] != "gpu":
            return
        for fn in list(state.get("gpu_hooks") or []):
            try:
                fn()
            except Exception:
                pass

    ui.timer(15.0, _gpu_tick)

    async def poll_bell():
        try:
            n = await run.io_bound(novu.unread_count)
        except Exception:
            n = 0
        bell_badge.set_text(str(n))
        bell_badge.set_visibility(bool(n))

    ui.timer(30.0, poll_bell)

    # ======================================================== terminal view
    TERM_PROMPTS = {"solare": "➜ {name} ~ $", "instabox": "user@{name}:~$",
                    "freestyle": "root@{name}:~#", "modal": "root@{name}:~#", "boxes": "box@{name}:~$"}

    def term_targets():
        """终端下拉目标：Solare 容器 + InstaBox 沙盒 + Freestyle VM + Modal 沙盒 + boxes.dev 开发机（全部走 API/CLI，不依赖 103）。"""
        out = []
        accs = {a["id"]: a for a in ACCOUNTS}
        for sid, s in SERVERS.items():
            a = accs.get(s["account"], {})
            loc = bool(s["local"])
            out.append({
                "id": "sol:" + sid, "kind": "solare", "ref": sid, "local": loc,
                "name": s["name"], "icon": "🧩", "platform": "Solare 容器",
                "label": f'{s["name"]} · {s["account"]} · Solare 容器' + ("（本地直连）" if loc else "（未接入）"),
                "sub": f'账号 {s["account"]}（{a.get("email","")}） · {s["sw"]} · {s["node"]}',
                "ok": loc,
                "hint": "" if loc else "该容器尚未接入远程终端通道（需对应账号登录 we.solare.cc 控制台，或后续接入 API 密钥）",
            })
        try:
            ib = tools.instabox_status()
        except Exception as e:
            ib = {"ok": False, "error": str(e), "machines": []}
        ibs = ib.get("machines") or []
        for m in ibs:
            mid = m.get("id") or ""
            if not mid:
                continue
            st = m.get("state") or "unknown"
            mem = round((m.get("memMiB") or 0) / 1024) or "?"
            out.append({
                "id": "ib:" + mid, "kind": "instabox", "ref": mid, "local": False,
                "name": m.get("name") or "instabox", "icon": "📦", "platform": "InstaBox 云沙盒",
                "label": f'{m.get("name") or "instabox"} · InstaBox 沙盒 · {st}',
                "sub": f'InstaBox 云沙盒 · {m.get("vcpus","?")} vCPU / {mem} GiB / {m.get("rootDiskGiB","?")} GiB · 状态 {st}（休眠时执行会自动唤醒）',
                "ok": bool(ib.get("ok")),
                "hint": "" if ib.get("ok") else ("InstaBox 检测失败：" + str(ib.get("error") or "")),
            })
        if ib.get("ok") and not ibs:
            out.append({"id": "ib:", "kind": "none", "ref": "", "local": False, "name": "InstaBox", "icon": "📦",
                        "platform": "InstaBox 云沙盒", "label": "InstaBox 沙盒（暂无）", "sub": "InstaBox 账号下暂无沙盒",
                        "ok": False, "hint": "InstaBox 账号下暂无沙盒，请到「沙盒」页创建"})
        try:
            fs = tools.freestyle_status()
        except Exception as e:
            fs = {"ok": False, "error": str(e), "vms": []}
        for v in (fs.get("vms") or []):
            vid = v.get("id") or ""
            if not vid:
                continue
            mem = round((v.get("memory") or 0) / 1024, 1) if v.get("memory") else "?"
            out.append({
                "id": "fs:" + vid, "kind": "freestyle", "ref": vid, "local": False,
                "name": v.get("name") or "freestyle", "icon": "🪄", "platform": "Freestyle 沙盒 VM",
                "label": f'{v.get("name") or "freestyle"} · Freestyle VM · {v.get("state") or ""}',
                "sub": f'Freestyle 沙盒 VM · {v.get("cpu") or "?"} vCPU / {mem} GiB · 出口 {v.get("egressIpv4") or "—"} · 状态 {v.get("state") or "—"}',
                "ok": bool(fs.get("ok")),
                "hint": "" if fs.get("ok") else ("Freestyle 检测失败：" + str(fs.get("error") or "")),
            })
        try:
            md = tools.modal_sandboxes()
        except Exception as e:
            md = {"ok": False, "error": str(e), "sandboxes": []}
        for sb in (md.get("sandboxes") or []):
            sid = sb.get("id") or ""
            if not sid:
                continue
            short = sid.replace("sb-", "")[:16]
            out.append({
                "id": "md:" + sid, "kind": "modal", "ref": sid, "local": False,
                "name": short, "icon": "☁️", "platform": "Modal 沙盒",
                "label": f'{short} · Modal 沙盒 · ap-south',
                "sub": f'Modal 无服务器沙盒 · {sid} · 区域 ap（ap-south 孟买）· 按秒计费（每月 $1 免费额度）',
                "ok": bool(md.get("ok")),
                "hint": "" if md.get("ok") else ("Modal 检测失败：" + str(md.get("error") or "")),
            })
        if md.get("ok") and not (md.get("sandboxes") or []):
            out.append({"id": "md:", "kind": "none", "ref": "", "local": False, "name": "Modal", "icon": "☁️",
                        "platform": "Modal 沙盒", "label": "Modal 沙盒（暂无）", "sub": "当前没有存活的 Modal 沙盒",
                        "ok": False, "hint": "还没有 Modal 沙盒，请到「沙盒」页新建"})
        try:
            bx = tools.boxes_status()
        except Exception as e:
            bx = {"ok": False, "error": str(e), "boxes": []}
        for b in (bx.get("boxes") or []):
            bid = str(b.get("id") or b.get("instanceId") or b.get("devbox") or "")
            bnm = b.get("name") or b.get("alias") or bid
            proj = b.get("project") or b.get("projectName") or ""
            if not bid:
                continue
            out.append({
                "id": "bx:" + bid, "kind": "boxes", "ref": (proj, bid), "local": False,
                "name": str(bnm), "icon": "🧱", "platform": "boxes.dev 开发机",
                "label": f'{bnm} · boxes.dev 开发机 · {b.get("status") or b.get("state") or ""}',
                "sub": f'boxes.dev 云开发机 · 项目 {proj or "—"} · 目标 {bid}',
                "ok": bool(bx.get("ok")),
                "hint": "" if bx.get("ok") else ("boxes.dev 检测失败：" + str(bx.get("error") or "")),
            })
        try:
            sm = tools.simular_status()
        except Exception as e:
            sm = {"ok": False, "error": str(e), "boxes": [], "credits": None}
        for b in (sm.get("boxes") or []):
            bnm = b.get("name") or b.get("id") or ""
            if not bnm:
                continue
            st = b.get("state") or "unknown"
            out.append({
                "id": "sm:" + bnm, "kind": "simular", "ref": bnm, "local": False,
                "name": bnm, "icon": "🟣", "platform": "Simular Box 沙盒",
                "label": f'{bnm} · Simular Box 沙盒 · {st}',
                "sub": f'Simular Box · {b.get("image") or "—"} · 状态 {st} · 余额 {sm.get("credits")} credits（执行时自动唤醒）',
                "ok": bool(sm.get("ok")),
                "hint": "" if sm.get("ok") else ("Simular 检测失败：" + str(sm.get("error") or "")),
            })
        try:
            cl = tools.cloady_status()
        except Exception as e:
            cl = {"ok": False, "error": str(e), "accounts": []}
        for a in (cl.get("accounts") or []):
            for ap in (a.get("apps") or []):
                subs = ap.get("sub_services") or [{"name": ap.get("slug") or "app"}]
                for x in subs:
                    comp = x.get("name") or ap.get("slug") or "app"
                    st = ap.get("status") or "—"
                    out.append({
                        "id": "cl:" + "|".join([a.get("acc") or "", ap.get("ws") or "", ap.get("slug") or "", ap.get("env") or "production", ap.get("region") or "", comp]),
                        "kind": "cloady",
                        "ref": (a.get("acc"), ap.get("ws"), ap.get("slug"), comp, ap.get("env") or "production", ap.get("region") or ""),
                        "local": False,
                        "name": f'{ap.get("slug")}·{comp}', "icon": "🟢", "platform": "Cloady 云应用",
                        "label": f'{ap.get("slug")} · {comp} · Cloady · {st}',
                        "sub": f'Cloady 云应用 · {a.get("acc")} / {ap.get("ws")} · {ap.get("env") or "production"} · {ap.get("region") or "—"} · 状态 {st}（需先启动应用）',
                        "ok": bool(cl.get("ok")),
                        "hint": "" if cl.get("ok") else ("Cloady 检测失败：" + str(cl.get("error") or "")),
                    })
        return out

    def term_run(t, cmd):
        k = t["kind"]
        if k == "solare":
            if not t["local"]:
                return {"rc": 1, "output": "", "stderr": "该容器未接入远程终端"}
            return exec_local(cmd)
        if k == "instabox":
            r = tools.instabox_exec(t["ref"], cmd, timeout_s=50)
            if not r.get("ok"):
                return {"rc": 1, "output": "", "stderr": r.get("error") or "InstaBox 执行失败"}
            err = r.get("stderr") or ""
            if r.get("timedOut"):
                err = (err + "\n[执行超时]").strip()
            rc = r.get("statusCode")
            return {"rc": rc if rc is not None else (1 if r.get("timedOut") else 0), "output": r.get("stdout") or "", "stderr": err}
        if k == "freestyle":
            r = tools.freestyle_exec(t["ref"], cmd, timeout_ms=60000)
            if not r.get("ok"):
                return {"rc": 1, "output": "", "stderr": r.get("error") or "Freestyle 执行失败"}
            rc = r.get("statusCode")
            return {"rc": rc if rc is not None else 0, "output": r.get("stdout") or "", "stderr": r.get("stderr") or ""}
        if k == "modal":
            r = tools.modal_exec(t["ref"], cmd, timeout=45)
            if not r.get("ok"):
                return {"rc": 1, "output": "", "stderr": r.get("error") or "Modal 执行失败"}
            rc = r.get("statusCode")
            return {"rc": rc if rc is not None else 0, "output": r.get("stdout") or "", "stderr": r.get("stderr") or ""}
        if k == "boxes":
            proj, bid = t["ref"]
            r = tools.boxes_exec(proj, bid, cmd, timeout=45)
            if not r.get("ok"):
                return {"rc": 1, "output": "", "stderr": r.get("error") or "boxes.dev 执行失败"}
            return {"rc": r.get("statusCode") or 0, "output": r.get("stdout") or "", "stderr": r.get("stderr") or ""}
        if k == "simular":
            r = tools.simular_shell(t["ref"], cmd, timeout_s=55)
            if not r.get("ok"):
                return {"rc": 1, "output": "", "stderr": r.get("error") or "Simular 执行失败"}
            return {"rc": r.get("rc") if r.get("rc") is not None else 0,
                    "output": r.get("output") or "", "stderr": r.get("stderr") or ""}
        if k == "cloady":
            acc, ws, app, comp, env, region = t["ref"]
            r = tools.cloady_exec(acc, ws, app, comp, cmd, 30, env, region)
            if not r.get("ok"):
                return {"rc": 1, "output": "", "stderr": r.get("error") or "Cloady 执行失败"}
            err = r.get("stderr") or ""
            if r.get("timed_out"):
                err = (err + "\n[执行超时]").strip()
            return {"rc": r.get("rc") if r.get("rc") is not None else 0,
                    "output": r.get("output") or "", "stderr": err}
        return {"rc": 1, "output": "", "stderr": "未知目标"}

    def render_term():
        targets = term_targets()
        by_id = {t["id"]: t for t in targets}
        opts = {t["id"]: t["label"] for t in targets}
        if state["term_target"] not in by_id:
            state["term_target"] = targets[0]["id"]
            state["term_lines"] = []

        def on_target(e):
            state["term_target"] = e.value
            state["term_lines"] = []
            view_area.refresh()

        def render_lines():
            return "".join(state["term_lines"])

        def clear():
            state["term_lines"] = []
            box.content = ""

        def append(line):
            state["term_lines"].append(line)
            if len(state["term_lines"]) > 300:
                state["term_lines"] = state["term_lines"][-300:]
            box.content = "".join(state["term_lines"])

        t = by_id[state["term_target"]]
        ok = bool(t["ok"])
        ps1 = TERM_PROMPTS.get(t["kind"], "➜ {name} $").format(name=t["name"])
        ui.html('<div class="page-head"><div><h1>Web 终端</h1><p>从下拉框选择目标平台（Solare 容器 / InstaBox / Freestyle / Modal / boxes.dev），全部通过 API 或 CLI 直接执行，不依赖 103</p></div></div>', sanitize=False)
        with ui.element("div").classes("panel"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">终端会话<span>{esc(t["platform"])} · {esc(t["name"])}</span></div>', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2"):
                    ui.html('<span class="term-cap">目标平台</span>', sanitize=False)
                    ui.select(opts, value=t["id"], on_change=on_target).props("dark outlined dense options-dense").classes("term-select")
                    ui.button("清屏", icon="clear_all", on_click=clear).props("flat no-caps dense").classes("ghost-btn")
            dot = "live-dot" if ok else 'live-dot" style="background:#fbbf24;box-shadow:0 0 0 3px rgba(251,191,36,.15)'
            status = (f'<span class="ok">✔ 已连接（{esc(t["platform"])}）</span>' if ok
                      else f'<span class="warn">⚠ {esc(t["hint"] or "未接入")}</span>')
            ui.html(f'<div class="target-bar"><span class="{dot}"></span><b style="color:#e7edf5">{esc(t["icon"])} {esc(t["name"])}</b><span>{esc(t["sub"])}</span>{status}</div>', sanitize=False)
            with ui.element("div").classes("term-wrap"):
                box = ui.html("".join(state["term_lines"]), sanitize=False).classes("term-out")
                if not state["term_lines"]:
                    if t["local"]:
                        hint = "输入命令后回车执行，例如：ls -la / df -h / tail -n 20 .cloudflared/tunnel.log"
                    elif ok:
                        hint = f'当前目标：{esc(t["platform"])}（{esc(t["name"])}），输入命令后回车执行'
                    else:
                        hint = "当前目标暂不支持在此执行命令"
                    box.content = (f'<div class="tn">Solare Web Terminal · 目标：{esc(t["name"])}（{esc(t["platform"])}）</div>'
                                   f'<div style="color:#5d6b80">{hint}</div>')
                with ui.element("div").classes("term-inrow"):
                    if ok:
                        ui.html(f'<span class="ps1">{esc(ps1)}</span>', sanitize=False)
                    else:
                        ui.html('<span class="ps1" style="color:#64748b">➜ 未连接 $</span>', sanitize=False)
                    cmd_in = ui.input(placeholder="输入命令后回车执行…" if ok else "该目标未接入终端").props("borderless dense dark").classes("flex-1")
                    run_btn = ui.button("执行", icon="play_arrow", on_click=lambda: do_exec()).props("unelevated no-caps dense").classes("btn-green")
                    if not ok:
                        cmd_in.set_enabled(False); run_btn.set_enabled(False)

        async def do_exec():
            cmd = (cmd_in.value or "").strip()
            if not cmd:
                return
            cmd_in.value = ""
            append(f'<div><span class="tp">{esc(ps1)}</span> <span class="tc">{esc(cmd)}</span></div>')
            _t0 = time.time()
            res = await run.io_bound(term_run, t, cmd)
            _ms = int((time.time() - _t0) * 1000)
            logstore.add("终端", "INFO" if res.get("rc") == 0 else "WARN",
                         f"[{t['platform']}/{t['name']}] $ {cmd}  →  rc={res.get('rc')} ({_ms}ms)")
            out = (res.get("output") or "").rstrip("\n")
            errt = (res.get("stderr") or "").rstrip("\n")
            if out:
                append(f'<div class="tc">{esc(out)}</div>')
            if errt:
                append(f'<div class="te">{esc(errt)}</div>')
            if res.get("rc") not in (0, None) and not errt:
                append(f'<div class="te">[exit {res["rc"]}]</div>')
            box.scroll_to(bottom=True) if hasattr(box, "scroll_to") else None

        if ok:
            cmd_in.on("keydown.enter", lambda: do_exec())

    # ======================================================== files view
    def render_files():
        base = os.path.realpath(BASE_DIR)
        rel = state["fdir"]
        full = os.path.realpath(os.path.join(base, rel))
        if not full.startswith(base):
            full = base; rel = "."
        ui.html('<div class="page-head"><div><h1>文件管理</h1><p>浏览 tidal-current 容器（kscaiyun）内的文件</p></div></div>', sanitize=False)
        with ui.element("div").classes("panel"):
            with ui.element("div").classes("file-head"):
                with ui.element("div").classes("pathx"):
                    ui.button("根目录", on_click=lambda: (state.update(fdir="."), view_area.refresh())).props("flat no-caps dense").classes("pb")
                    cur = ""
                    if rel != ".":
                        for part in rel.split("/"):
                            cur = part if cur == "" else cur + "/" + part
                            ui.label("/").style("color:#3d4d63")
                            ui.button(part, on_click=lambda c=cur: (state.update(fdir=c), view_area.refresh())).props("flat no-caps dense").classes("pb")
                ui.button("刷新", icon="refresh", on_click=lambda: view_area.refresh()).props("flat no-caps dense").classes("ghost-btn")
            entries = []
            try:
                for e in sorted(os.scandir(full), key=lambda x: (not x.is_dir(), x.name.lower())):
                    try:
                        st = e.stat()
                        entries.append({"name": e.name, "dir": e.is_dir(), "size": st.st_size,
                                        "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
                                        "rel": os.path.relpath(e.path, base).replace(os.sep, "/")})
                    except Exception:
                        pass
            except Exception:
                pass
            if not entries:
                ui.html('<div style="padding:26px;text-align:center;color:#5d6b80">空目录</div>', sanitize=False)
            for it in entries:
                with ui.element("div").classes("file-row"):
                    if it["dir"]:
                        ui.button(it["name"] + "/", icon="folder", on_click=lambda p=it["rel"]: (state.update(fdir=p), view_area.refresh())).props("flat no-caps dense").classes("pb").style("color:#e7edf5;font-size:13px")
                    else:
                        ui.html(f'<span style="opacity:.75">📄</span><span class="fname">{esc(it["name"])}</span>', sanitize=False)
                        ui.html(f'<span class="fsize">{fmt_b(it["size"])}</span><span class="ftime">{it["mtime"]}</span>', sanitize=False)
                        ui.button("查看", on_click=lambda it=it: preview_file(it["rel"], it["name"])).props("flat no-caps dense").classes("ghost-btn")
        if entries and all(it["dir"] for it in entries):
            pass

    def preview_file(rel, name):
        base = os.path.realpath(BASE_DIR)
        full = os.path.realpath(os.path.join(base, rel))
        if not full.startswith(base + os.sep) or not os.path.isfile(full):
            ui.notify("文件不存在", type="negative"); return
        try:
            data = open(full, "rb").read()
            txt = "[二进制文件，无法预览]" if b"\x00" in data[:1024] else data.decode("utf-8", "replace")
            if len(txt) > 200000:
                txt = txt[:200000] + "\n...（已截断）"
        except Exception as e:
            txt = f"读取失败：{e}"
        with ui.dialog() as dlg, ui.card().style("background:#101825;border:1px solid #24344b;border-radius:14px;max-width:860px;width:92vw;max-height:84vh"):
            ui.label(name).style("font-weight:650;font-size:14px")
            ui.html(f'<pre style="margin:0;max-height:62vh;overflow:auto;font:12.5px/1.55 ui-monospace,Menlo,Consolas,monospace;color:#cfd9e6;white-space:pre-wrap;word-break:break-all">{esc(txt)}</pre>', sanitize=False).style("width:100%")
            ui.button("关闭", on_click=dlg.close).props("flat no-caps").classes("ghost-btn")
        dlg.open()

    # ======================================================== logs view
    def render_logs():
        logstore.collect()
        lf = state.setdefault("logf", {"q": "", "src": "", "lvl": "", "range": "7d", "page": 0})
        bs = borg_status()
        ls = logstore.stats()

        ui.html('<div class="page-head"><div><h1>日志中心</h1><p>集中记录登录 / 终端 / 备份 / 隧道 / 系统日志，支持按来源、级别、时间与关键词查询；同时归档到 BorgBase</p></div></div>', sanitize=False)

        # ---- BorgBase status card
        ok = bs.get("ok")
        if ok:
            state_chip = '<span style="color:#5fe59b;font-size:12px">● 仓库在线</span>'
        else:
            state_chip = f'<span style="color:#fca5a5;font-size:12px">● 连接异常：{esc(bs.get("error") or "未知错误")}</span>'
        cells = [
            ("仓库地址", f'<span class="mono">{esc(bs["repo"].replace("ssh://", ""))}</span>'),
            ("仓库 ID", f'<span class="mono">{esc(bs.get("id") or "—")}…</span>'),
            ("加密方式", "repokey BLAKE2b"),
            ("归档数量", f'{bs.get("archives", 0)} 个'),
            ("最近备份", esc(bs.get("last_time") or "—")),
            ("去重后占用", esc(bs.get("total_size") or "—")),
            ("最近归档", f'<span class="mono">{esc(bs.get("last_name") or "—")}</span>'),
            ("自动策略", "每日 03:30 · 保留 日7/周4/月3"),
        ]
        cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
        last_line = bs.get("last_line") or ""
        with ui.element("div").classes("panel"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">BorgBase 加密备份<span>eu-mysolar · 日志 / 配置 / 脚本</span></div>{state_chip}', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2"):
                    bk_btn = ui.button("立即备份", icon="backup", on_click=lambda: do_backup()).props("unelevated no-caps dense").classes("btn-green").style("height:32px;padding:0 14px;letter-spacing:0")
                    ui.button("刷新状态", icon="refresh", on_click=lambda: do_refresh_borg()).props("flat no-caps dense").classes("ghost-btn")
            with ui.element("div").classes("panel-body"):
                ui.html(f'<div class="borg-grid">{cells_html}</div>' +
                        (f'<div style="margin-top:12px;font:11.5px ui-monospace,Menlo,Consolas,monospace;color:#7f90a8">最近备份日志：{esc(last_line)}</div>' if last_line else ""), sanitize=False)

        async def do_backup():
            bk_btn.disable()
            ui.notify("正在执行备份并上传至 BorgBase，请稍候…", position="bottom-right")
            rc = await run.io_bound(run_borg_backup, "手动")
            ui.notify("备份完成，已上传至 BorgBase" if rc == 0 else f"备份失败（退出码 {rc}），详见下方日志",
                      type="positive" if rc == 0 else "negative", position="bottom-right")
            view_area.refresh()

        async def do_refresh_borg():
            await run.io_bound(borg_status, True)
            view_area.refresh()

        # ---- log query panel
        def apply_filter():
            lf.update(q=(q_in.value or "").strip(), src=src_sel.value or "", lvl=lvl_sel.value or "",
                      range=rng_sel.value or "7d", page=0)
            log_rows.refresh()

        def do_purge():
            n = logstore.purge(30)
            logstore.add("系统", "INFO", f"清理 30 天前日志 {n} 条")
            ui.notify(f"已清理 {n} 条 30 天前的日志", position="bottom-right")
            log_rows.refresh()

        with ui.element("div").classes("panel"):
            with ui.element("div").classes("log-toolbar"):
                q_in = ui.input(placeholder="搜索关键词，如 borg / login / timeout…", value=lf["q"]).props("dark outlined dense clearable").classes("log-q")
                src_sel = ui.select({"": "全部来源", **{x: x for x in logstore.SOURCES}}, value=lf["src"], on_change=lambda e: apply_filter()).props("dark outlined dense options-dense").classes("log-sel")
                lvl_sel = ui.select({"": "全部级别", "INFO": "INFO", "WARN": "WARN", "ERROR": "ERROR"}, value=lf["lvl"], on_change=lambda e: apply_filter()).props("dark outlined dense options-dense").classes("log-sel")
                rng_sel = ui.select({"1d": "今天", "7d": "近 7 天", "30d": "近 30 天", "all": "全部时间"}, value=lf["range"], on_change=lambda e: apply_filter()).props("dark outlined dense options-dense").classes("log-sel")
                q_in.on("keydown.enter", lambda: apply_filter())
                ui.button("查询", icon="search", on_click=apply_filter).props("flat no-caps dense").classes("ghost-btn")
                ui.button("清理 30 天前", icon="delete_sweep", on_click=do_purge).props("flat no-caps dense").classes("ghost-btn")

            PAGE_SIZE = 100

            def go_page(delta):
                lf["page"] = max(0, min(lf.get("_pages", 1) - 1, lf["page"] + delta))
                log_rows.refresh()

            @ui.refreshable
            def log_rows():
                now = time.time()
                rng = lf["range"]
                if rng == "1d":
                    since = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1))
                elif rng == "7d":
                    since = now - 7 * 86400
                elif rng == "30d":
                    since = now - 30 * 86400
                else:
                    since = 0.0
                rows, total = logstore.query(lf["q"], lf["src"], lf["lvl"], since, PAGE_SIZE, lf["page"] * PAGE_SIZE)
                if not rows and lf["page"] > 0 and total > 0:
                    lf["page"] = max(0, (total - 1) // PAGE_SIZE)
                    rows, total = logstore.query(lf["q"], lf["src"], lf["lvl"], since, PAGE_SIZE, lf["page"] * PAGE_SIZE)
                if not rows:
                    ui.html('<div style="padding:36px;text-align:center;color:#5d6b80">暂无符合条件的日志</div>', sanitize=False)
                else:
                    parts = []
                    for r in rows:
                        tm = time.strftime("%m-%d %H:%M:%S", time.localtime(r["ts"]))
                        lv = r["level"]
                        meta_html = ""
                        if r.get("meta"):
                            try:
                                meta_html = f'<span style="color:#7f90a8;margin-left:8px">{esc(json.dumps(json.loads(r["meta"]), ensure_ascii=False))}</span>'
                            except Exception:
                                meta_html = ""
                        parts.append(f'<div class="log-row {lv}"><span class="lt">{tm}</span>'
                                     f'<span class="lbadge {lv}">{lv}</span>'
                                     f'<span class="lsrc">{esc(r["source"])}</span>'
                                     f'<span class="lmsg">{esc(r["message"])}{meta_html}</span></div>')
                    ui.html('<div class="log-list">' + "".join(parts) + '</div>', sanitize=False)
                pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
                lf["_pages"] = pages
                with ui.element("div").classes("log-foot"):
                    ui.html(f'<span>共 <b style="color:#e7edf5">{total}</b> 条 · 第 {lf["page"] + 1} / {pages} 页 · 每页 {PAGE_SIZE} 条 · '
                            f'库内合计 {ls["total"]} 条（今日 {ls["today"]}，告警/错误 {ls["warn_err"]}）</span>', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        bp = ui.button("上一页", icon="chevron_left", on_click=lambda: go_page(-1)).props("flat no-caps dense").classes("ghost-btn")
                        bn = ui.button("下一页", icon="chevron_right", on_click=lambda: go_page(1)).props("flat no-caps dense").classes("ghost-btn")
                        if lf["page"] <= 0:
                            bp.disable()
                        if lf["page"] >= pages - 1:
                            bn.disable()
            log_rows()

    # ======================================================== notifications view (Novu Cloud)
    def render_notify():
        ui.html('<div class="page-head"><div><h1>通知中心</h1><p>Novu Cloud 官方免费方案（Development 环境）· 备份 / 安全 / 系统事件实时推送至站内 Inbox</p></div></div>', sanitize=False)

        def fmt_time(iso):
            try:
                import datetime as _dt
                d = _dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
                return d.astimezone(_dt.timezone(_dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                return str(iso)[:19]

        async def do_test():
            ui.notify("正在通过 Novu 发送测试通知…", position="bottom-right")
            ok = await run.io_bound(novu.notify, "测试通知 · Solare 面板",
                                    f"这是一条由面板「通知中心」发出的测试通知（{time.strftime('%Y-%m-%d %H:%M:%S')}），说明 Novu 推送通道正常。",
                                    "INFO", "面板")
            ui.notify("已触发 Novu 通知" if ok else "Novu 触发失败，详见系统日志", type="positive" if ok else "negative", position="bottom-right")
            ui.timer(1.2, lambda: ntf_area.refresh(), once=True)

        async def do_refresh():
            await run.io_bound(novu.status, True)
            ntf_area.refresh()

        async def do_all_read():
            await run.io_bound(novu.mark_all_read)
            await run.io_bound(novu.status, True)
            ui.notify("已全部标为已读", position="bottom-right")
            ntf_area.refresh()

        async def mark_one(nid):
            ok = await run.io_bound(novu.mark_read, nid)
            if not ok:
                ui.notify("标记失败，请稍后重试", type="negative", position="bottom-right")
            await run.io_bound(novu.status, True)
            ntf_area.refresh()

        @ui.refreshable
        def ntf_area():
            s = novu.status()
            if s.get("ok"):
                chip = '<span style="color:#5fe59b;font-size:12px">● 通道在线</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 连接异常：{esc(s.get("error") or "未知错误")}</span>'
            cells = [
                ("接入方式", "Novu Cloud · 官方免费方案"),
                ("环境", f'Development · <span class="mono">{esc(novu.ENV_ID)}</span>'),
                ("API 地址", f'<span class="mono">{esc(novu.API)}</span>'),
                ("工作流", f'<span class="mono">{esc(novu.WORKFLOW)}</span> · In-App'),
                ("订阅者", f'<span class="mono">{esc(novu.SUBSCRIBER)}</span>'),
                ("通知邮箱", esc(novu.SUB_EMAIL)),
                ("未读通知", f'{s.get("unread", 0)} 条'),
                ("通知总数", f'{s.get("total", 0)} 条'),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">Novu 通知通道<span>官方免费方案 · 站内 Inbox · 事件：备份 / 登录 / 安全 / 系统</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        ui.button("发送测试通知", icon="send", on_click=do_test).props("unelevated no-caps dense").classes("btn-green").style("height:32px;padding:0 14px;letter-spacing:0")
                        ui.button("刷新", icon="refresh", on_click=do_refresh).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="borg-grid">{cells_html}</div>', sanitize=False)

            try:
                items, more, _ = novu.feed(50)
                ferr = ""
            except Exception as e:
                items, more, ferr = [], False, str(e)[:160]
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">站内通知<span>订阅者 {esc(novu.SUBSCRIBER)} · 最近 {len(items)} 条'
                            + ('（还有更多）' if more else '') + '</span></div>', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        ui.button("全部标为已读", icon="done_all", on_click=do_all_read).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("ntf-list"):
                    if ferr:
                        ui.html(f'<div class="ntf-empty">读取通知失败：{esc(ferr)}</div>', sanitize=False)
                    elif not items:
                        ui.html('<div class="ntf-empty">暂无通知，点击右上角「发送测试通知」验证通道</div>', sanitize=False)
                    else:
                        for it in items:
                            unread = not it.get("isRead")
                            data = it.get("data") or {}
                            lv = str(data.get("level") or "INFO").upper()
                            if lv not in ("INFO", "WARN", "ERROR"):
                                lv = "INFO"
                            src = str(data.get("source") or "通知")
                            with ui.element("div").classes("ntf-row" + (" unread" if unread else "")):
                                ui.html('<span class="ntf-dot"></span>', sanitize=False)
                                with ui.element("div").classes("ntf-main"):
                                    ui.html(f'<div class="ntf-title"><span class="lbadge {lv}">{lv}</span>'
                                            f'{esc(it.get("subject") or "（无标题）")}<span class="ntf-src">{esc(src)}</span></div>'
                                            f'<div class="ntf-body">{esc(it.get("body") or "")}</div>'
                                            f'<div class="ntf-meta">{fmt_time(it.get("createdAt") or "")} · ID {esc(str(it.get("id") or "")[:12])}'
                                            f'{"" if unread else " · 已读"}</div>', sanitize=False)
                                if unread:
                                    ui.button("标为已读", on_click=lambda e=None, nid=it.get("id"): mark_one(nid)).props("flat no-caps dense").classes("ghost-btn").style("flex:none;height:28px")
        ntf_area()

    # ======================================================== tools view (FreeTTS / Reducto / Supabase)
    def render_tools():
        ui.html('<div class="page-head"><div><h1>工具箱</h1><p>工具类云服务统一入口：OmniVoice 多语种语音（中文 / 维吾尔语）· FreeTTS 文本转语音 · Reducto 文档解析 · Supabase · Render · Upstash · CockroachDB · Turso（数据库）· n8n Cloud（工具）</p></div></div>', sanitize=False)

        # ---------------- FreeTTS
        tts = {"res": None, "b64": "", "busy": False}
        usage = tools.freetts_usage()
        voices = tools.freetts_voices()
        vopts = {v["id"]: v["name"] for v in voices}
        u_ok = bool(usage.get("ok"))
        tts_chip = ('<span style="color:#5fe59b;font-size:12px">● 在线 · 免费版</span>' if u_ok else
                    f'<span style="color:#fca5a5;font-size:12px">● 密钥异常：{esc(usage.get("error") or "未知错误")}</span>')

        @ui.refreshable
        def tts_area():
            r = tts["res"]
            if tts["busy"]:
                ui.html('<div class="tool-out"><div class="tool-meta" style="padding-top:14px">⏳ 正在调用 FreeTTS 合成语音（1–3 秒）…</div></div>', sanitize=False)
                return
            if not r:
                ui.html('<div class="tool-out"><div class="tool-tip">输入文本 → 选择音色与语速 → 生成语音，可直接试听或下载 MP3。免费密钥：单次 5000 字符、每个月 15,000 字符，音频带 FreeTTS 片尾标记，文件保留 1 小时。</div></div>', sanitize=False)
                return
            if not r.get("ok"):
                ui.html(f'<div class="tool-out"><div class="tts-err" style="padding-top:12px">生成失败：{esc(r.get("error") or "未知错误")}</div></div>', sanitize=False)
                return
            b64 = tts["b64"]
            fid = r.get("file_id") or ""
            audio_html = (f'<audio class="tts-audio" controls preload="auto" src="data:audio/mpeg;base64,{b64}"></audio>' if b64 else
                          f'<div class="tool-meta" style="padding-top:8px">音频已生成：<a href="{esc(r.get("audio_url") or "")}" target="_blank">打开音频地址</a></div>')
            meta = (f'<div class="tool-meta" style="padding-top:10px">'
                    f'<span>音色 <b style="color:#e7edf5">{esc(r.get("voice") or "")}</b></span>'
                    f'<span>本次 {r.get("chars_used", 0)} 字符</span>'
                    f'<span>月度额度 {r.get("chars_limit", 0)} 字符</span>'
                    f'<span>MP3 {fmt_b(r.get("bytes") or 0)}</span>'
                    f'<span>file_id <span class="mono" style="font-family:ui-monospace,monospace">{esc(fid[:18])}…</span></span>'
                    + (f'<a download="freetts-{esc(fid[:8])}.mp3" href="data:audio/mpeg;base64,{b64}">下载 MP3</a>' if b64 else '')
                    + f'<a href="{esc(r.get("srt_url") or "")}" target="_blank">SRT 字幕</a>'
                    + '</div>')
            ui.html(f'<div class="tool-out">{audio_html}{meta}</div>', sanitize=False)

        with ui.element("div").classes("panel"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">FreeTTS 文本转语音<span>freetts.org · 中文神经音色 · 工具类</span></div>{tts_chip}', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2"):
                    async def refresh_usage():
                        await run.io_bound(tools.freetts_usage, True)
                        view_area.refresh()
                    ui.button("刷新额度", icon="refresh", on_click=refresh_usage).props("flat no-caps dense").classes("ghost-btn")
            with ui.element("div").classes("panel-body"):
                if u_ok:
                    cells = [
                        ("套餐", f'{esc(str(usage.get("plan") or "free"))} · 保留 {esc(str(usage.get("audio_kept") or "1 hour"))}'),
                        ("月度用量", f'<span title="{usage.get("monthly_chars_used", 0)} / {usage.get("monthly_chars_limit", 0)}">余 {usage.get("monthly_chars_left", 0)} / {usage.get("monthly_chars_limit", 0)} 字符</span>'),
                        ("今日用量", f'{usage.get("daily_chars_used", 0)} / {usage.get("daily_chars_limit", 0)} 字符'),
                        ("频率 / 单次", f'{usage.get("requests_per_minute", 0)} 次/分 · ≤ {usage.get("per_request_chars", 0)} 字'),
                        ("重置日期", esc(str(usage.get("monthly_reset_date") or "—"))),
                        ("水印 / HD", ("片尾标记" if usage.get("watermark") else "无水印") + " · " + ("HD 可用" if usage.get("hd_voices") else "标准音色")),
                    ]
                    cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                    ui.html(f'<div class="tool-grid">{cells_html}</div>', sanitize=False)
                tts_text = ui.textarea(label="待合成文本（最多 5000 字符）", value="").props("outlined dark autogrow maxlength=5000").classes("w-full tool-area mt-4")
                with ui.element("div").classes("tool-row"):
                    v_sel = ui.select(vopts, value="zh-CN-XiaoxiaoNeural", label="音色").props("dark outlined dense options-dense").classes("tool-sel")
                    r_sel = ui.select({"+0%": "正常 +0%", "-10%": "稍慢 -10%", "-20%": "慢 -20%", "+10%": "稍快 +10%", "+20%": "快 +20%", "+30%": "很快 +30%"}, value="+0%", label="语速").props("dark outlined dense options-dense").classes("tool-sel-sm")
                    p_sel = ui.select({"+0Hz": "正常 +0Hz", "-10Hz": "低沉 -10Hz", "+10Hz": "清亮 +10Hz", "+20Hz": "偏高 +20Hz"}, value="+0Hz", label="音调").props("dark outlined dense options-dense").classes("tool-sel-sm")
                    tts_btn = ui.button("生成语音", icon="graphic_eq").props("unelevated no-caps dense").classes("btn-green").style("height:40px;padding:0 18px")

                    async def do_tts():
                        txt = (tts_text.value or "").strip()
                        if not txt:
                            ui.notify("请先输入要合成的文本", position="bottom-right"); return
                        tts.update(busy=True, res=None)
                        tts_btn.disable()
                        tts_area.refresh()
                        r = await run.io_bound(tools.freetts_tts, txt, v_sel.value, r_sel.value, p_sel.value)
                        tts["busy"] = False
                        tts_btn.enable()
                        tts["res"] = r
                        if r.get("ok"):
                            tts["b64"] = tools.freetts_audio_b64(r.get("file_id") or "")
                            logstore.add("工具", "INFO", f"FreeTTS 合成成功：{len(txt)} 字 · 音色 {r.get('voice')} · {fmt_b(r.get('bytes') or 0)}")
                            ui.notify("语音已生成", type="positive", position="bottom-right")
                        else:
                            tts["b64"] = ""
                            logstore.add("工具", "ERROR", f"FreeTTS 合成失败：{r.get('error')}")
                            ui.notify(r.get("error") or "合成失败", type="negative", position="bottom-right")
                        tts_area.refresh()
                    tts_btn.on_click(do_tts)
            tts_area()

        # ---------------- OmniVoice（中文 / 维吾尔语）
        ov = {"res": None, "b64": "", "busy": False, "label": ""}
        ov_stat = omnivoice_tts.space_status()
        ov_chip = ('<span style="color:#5fe59b;font-size:12px">● HF Space 在线 · ZeroGPU</span>' if ov_stat.get("ok") else
                   f'<span style="color:#fca5a5;font-size:12px">● Space 连接异常：{esc(ov_stat.get("error") or "未知错误")}</span>')

        @ui.refreshable
        def ov_area():
            r = ov["res"]
            if ov["busy"]:
                ui.html(f'<div class="tool-out"><div class="tool-meta" style="padding-top:14px">⏳ 正在调用 OmniVoice 合成 {esc(ov.get("label") or "")} 语音（约 2–6 秒）…</div></div>', sanitize=False)
                return
            if not r:
                ui.html('<div class="tool-out"><div class="tool-tip">先选语言，再输入对应语言的文本，生成对应语言的语音：中文（zh）→ 模型语言标签 Chinese；维吾尔语（ug）→ 模型语言标签 Uighur（维吾尔文请用阿拉伯字母输入，输入框会自动按文字方向显示）。输出 24kHz 单声道 WAV，可直接试听或下载。</div></div>', sanitize=False)
                return
            if not r.get("ok"):
                ui.html(f'<div class="tool-out"><div class="tts-err" style="padding-top:12px">生成失败：{esc(r.get("error") or "未知错误")}</div></div>', sanitize=False)
                return
            b64 = ov["b64"]
            audio_html = (f'<audio class="tts-audio" controls preload="auto" src="data:audio/wav;base64,{b64}"></audio>' if b64
                          else f'<div class="tool-meta" style="padding-top:8px">音频已生成：<a href="{esc(r.get("url") or "")}" target="_blank">打开音频地址</a></div>')
            fname = f'omnivoice-{esc(r.get("lang") or "zh")}-{int(time.time())}.wav'
            meta = (f'<div class="tool-meta" style="padding-top:10px">'
                    f'<span>语言 <b style="color:#e7edf5">{esc(r.get("label") or "")}</b></span>'
                    f'<span>模型 k2-fsa/OmniVoice</span>'
                    f'<span>时长 {r.get("duration", 0)} 秒</span>'
                    f'<span>WAV {fmt_b(r.get("bytes") or 0)} · 24kHz</span>'
                    f'<span>{r.get("steps", 32)} 步 · 耗时 {r.get("elapsed", 0)} 秒</span>'
                    + (f'<a download="{fname}" href="data:audio/wav;base64,{b64}">下载 WAV</a>' if b64 else '')
                    + '</div>')
            ui.html(f'<div class="tool-out">{audio_html}{meta}</div>', sanitize=False)

        with ui.element("div").classes("panel"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">OmniVoice 多语种语音合成<span>k2-fsa/OmniVoice · 中文 / 维吾尔语 · HuggingFace Space ZeroGPU</span></div>{ov_chip}', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2"):
                    def refresh_ov():
                        view_area.refresh()
                    ui.button("刷新状态", icon="refresh", on_click=refresh_ov).props("flat no-caps dense").classes("ghost-btn")
            with ui.element("div").classes("panel-body"):
                cells = [
                    ("模型", "k2-fsa/OmniVoice · 612M 参数 · Qwen3-0.6B 底座"),
                    ("语言覆盖", "646 语种 · 本页开放：中文 zh / 维吾尔语 ug"),
                    ("维吾尔语", "语言标签 Uighur · 训练语料 428.77 小时"),
                    ("推理引擎", "官方 HF Space（ZeroGPU）· Gradio REST"),
                    ("HF 账号", "alimjantalay · token scope repo.content.read"),
                    ("脚本分发", "opencode · deepseek-harness → ~/omnivoice_tts.py"),
                ]
                cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                ui.html(f'<div class="tool-grid">{cells_html}</div>', sanitize=False)
                ov_text = ui.textarea(label="待合成文本（中文或维吾尔文，最多 3000 字符）", value="").props("outlined dark autogrow maxlength=3000").classes("w-full tool-area mt-4")
                with ui.element("div").classes("tool-row"):
                    l_sel = ui.select({"zh": "中文（普通话）", "ug": "维吾尔语（ئۇيغۇرچە）"}, value="zh", label="语言").props("dark outlined dense options-dense").classes("tool-sel-sm").style("width:190px")
                    g_sel = ui.select({"auto": "自动音色", "female": "女声", "male": "男声"}, value="auto", label="音色").props("dark outlined dense options-dense").classes("tool-sel-sm").style("width:130px")
                    s_sel = ui.select({16: "16 步（约 2 秒）", 32: "32 步（约 5 秒）"}, value=32, label="质量").props("dark outlined dense options-dense").classes("tool-sel-sm").style("width:160px")
                    ov_btn = ui.button("生成语音", icon="record_voice_over").props("unelevated no-caps dense").classes("btn-green").style("height:40px;padding:0 18px")

                    async def do_ov():
                        txt = (ov_text.value or "").strip()
                        if not txt:
                            ui.notify("请先输入要合成的文本", position="bottom-right"); return
                        lang_code = l_sel.value or "zh"
                        try:
                            _ln, _code, _label = omnivoice_tts.norm_lang(lang_code)
                        except Exception as ex:
                            ui.notify(str(ex), type="negative", position="bottom-right"); return
                        ov.update(busy=True, res=None, label=_label)
                        ov_btn.disable()
                        ov_area.refresh()
                        r = await run.io_bound(omnivoice_tts.synthesize, txt, lang_code, int(s_sel.value or 32), 1.0, g_sel.value or "auto")
                        ov["busy"] = False
                        ov_btn.enable()
                        if r.get("ok"):
                            wi = omnivoice_tts.wav_info(r.get("wav") or b"")
                            r["duration"] = wi.get("duration", 0)
                            ov["b64"] = base64.b64encode(r.get("wav") or b"").decode("ascii")
                            ov["res"] = r
                            logstore.add("工具", "INFO", f"OmniVoice 合成成功：{_label} · {len(txt)} 字 · {r.get('duration')} 秒音频 · {fmt_b(r.get('bytes') or 0)} · {r.get('elapsed')} 秒")
                            ui.notify(f"语音已生成（{_label}）", type="positive", position="bottom-right")
                        else:
                            ov["b64"] = ""
                            ov["res"] = r
                            logstore.add("工具", "ERROR", f"OmniVoice 合成失败：{_label} · {r.get('error')}")
                            ui.notify(r.get("error") or "合成失败", type="negative", position="bottom-right")
                        ov_area.refresh()
                    ov_btn.on_click(do_ov)
            ov_area()

        # ---------------- Reducto
        rd = {"res": None, "busy": False, "label": ""}
        rstat = tools.reducto_status()
        rd_chip = ('<span style="color:#5fe59b;font-size:12px">● 在线 · ' + esc(rstat.get("version") or "") + '</span>' if rstat.get("ok") else
                   f'<span style="color:#fca5a5;font-size:12px">● 连接异常：{esc(rstat.get("error") or "未知错误")}</span>')

        @ui.refreshable
        def rd_area():
            r = rd["res"]
            if rd["busy"]:
                ui.html(f'<div class="tool-out"><div class="tool-meta" style="padding-top:14px">⏳ 正在调用 Reducto 解析：{esc(rd.get("label") or "")}（通常数秒）…</div></div>', sanitize=False)
                return
            if not r:
                ui.html('<div class="tool-out"><div class="tool-tip">支持 PDF / 图片 / Word / Excel / PPT / CSV 等（上传 ≤100MB），或直接填文档 URL；解析结果返回 Markdown 文本、表格与版面分块（r-1 模型，1 页约 1–3 秒）。</div></div>', sanitize=False)
                return
            if not r.get("ok"):
                ui.html(f'<div class="tool-out"><div class="tts-err" style="padding-top:12px">解析失败：{esc(r.get("error") or "未知错误")}</div></div>', sanitize=False)
                return
            full = r.get("text") or ""
            shown = full[:8000]
            trunc = (f'<div class="tool-tip">仅显示前 8000 字符，完整内容共 {len(full)} 字符（可下载完整文本）。</div>' if len(full) > 8000 else "")
            b64 = base64.b64encode(full.encode("utf-8")).decode("ascii") if full else ""
            dl_name = (rd.get("label") or "reducto").split("（")[0].rsplit("/", 1)[-1][:40] or "reducto"
            link = f'<a download="{esc(dl_name)}.md" href="data:text/markdown;charset=utf-8;base64,{b64}">下载完整文本 (.md)</a>' if b64 else ""
            studio = r.get("studio_link") or ""
            meta = (f'<div class="tool-meta" style="padding-top:12px">'
                    f'<span>来源 <b style="color:#e7edf5">{esc(rd.get("label") or "")}</b></span>'
                    f'<span>{r.get("pages") if r.get("pages") is not None else "—"} 页</span>'
                    f'<span>{r.get("chars", 0)} 字符 · {r.get("chunks", 0)} 块</span>'
                    f'<span>耗时 {r.get("duration", 0)} 秒</span>'
                    f'<span>job_id <span style="font-family:ui-monospace,monospace">{esc(str(r.get("job_id") or "")[:14])}…</span></span>'
                    + (f'<a href="{esc(studio)}" target="_blank">在 Reducto Studio 打开</a>' if studio else '')
                    + link + '</div>')
            body = f'<div class="tool-out">{meta}<pre class="tool-pre">{esc(shown)}</pre>{trunc}</div>'
            ui.html(body, sanitize=False)

        async def rd_run(kind, payload, label):
            rd.update(res=None, busy=True, label=label)
            rd_area.refresh()
            if kind == "url":
                r = await run.io_bound(tools.reducto_parse_url, payload)
            else:
                r = await run.io_bound(tools.reducto_parse_file, payload[0], payload[1])
            rd.update(res=r, busy=False)
            if r.get("ok"):
                logstore.add("工具", "INFO", f"Reducto 解析成功：{label} · {r.get('pages')} 页 · {r.get('chars')} 字符 · {r.get('duration')} 秒")
                ui.notify("文档解析完成", type="positive", position="bottom-right")
            else:
                logstore.add("工具", "ERROR", f"Reducto 解析失败：{label} · {r.get('error')}")
                ui.notify(r.get("error") or "解析失败", type="negative", position="bottom-right")
            rd_area.refresh()

        with ui.element("div").classes("panel"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">Reducto 文档解析<span>reducto.ai · POST /upload → /parse（r-1）· 文档转 Markdown / 表格</span></div>{rd_chip}', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row").style("margin-top:0"):
                    rd_url = ui.input(label="文档 URL（https://… 指向 PDF / 图片 / Office 文件）").props("dark outlined dense").classes("flex-1").style("min-width:280px")
                    async def do_rd_url():
                        u = (rd_url.value or "").strip()
                        if not u:
                            ui.notify("请输入文档 URL", position="bottom-right"); return
                        await rd_run("url", u, u[:110])
                    ui.button("解析链接", icon="link").props("unelevated no-caps dense").classes("btn-green").style("height:40px;padding:0 16px").on_click(do_rd_url)
                async def on_upload(e):
                    try:
                        raw = await e.file.read()
                    except Exception as ex:
                        ui.notify(f"读取上传文件失败：{ex}", type="negative", position="bottom-right"); return
                    if len(raw) > 100 * 1024 * 1024:
                        ui.notify("文件超过 100MB 上限", type="negative", position="bottom-right"); return
                    await rd_run("file", (raw, e.file.name), f'{e.file.name}（{fmt_b(len(raw))}）')
                ui.upload(label="或上传本地文件（PDF / 图片 / Word / Excel / PPT / CSV，≤100MB）", on_upload=on_upload,
                          auto_upload=True, max_files=1, max_file_size=100 * 1024 * 1024).props("dark flat accept=.pdf,.png,.jpg,.jpeg,.webp,.gif,.bmp,.tiff,.docx,.doc,.pptx,.xlsx,.xls,.csv,.txt,.md,.rtf").classes("w-full mt-3")
            rd_area()

        # ---------------- Supabase
        @ui.refreshable
        def sb_area():
            s = tools.supabase_status()
            if s.get("ok"):
                ver = (" · Auth v" + esc(s.get("auth_version"))) if s.get("auth_version") else ""
                chip = f'<span style="color:#5fe59b;font-size:12px">● 已连接 · 项目 {esc(s.get("ref") or "")}{ver}</span>'
            elif s.get("configured"):
                chip = f'<span style="color:#fca5a5;font-size:12px">● 检测失败：{esc(s.get("error") or "")}</span>'
            else:
                chip = '<span style="color:#fcd34d;font-size:12px">● 待配置项目 URL</span>'
            key = tools.SUPABASE_KEY
            masked = key[:18] + "…" + key[-4:] if len(key) > 26 else key
            cells = [
                ("接入密钥", "Publishable key（可公开）"),
                ("Key", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(masked)}</span>'),
                ("项目 URL", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("url") or "待填写")}</span>'),
                ("Project ref", esc(s.get("ref") or "—")),
                ("REST 端点", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc((s.get("url") or "—") + "/rest/v1/") if s.get("url") else "—"}</span>'),
                ("数据库主机", f'<span style="font-family:ui-monospace,monospace;font-size:12px">db.{esc(s.get("ref") or "")}.supabase.co:5432</span>'),
                ("密钥能力", ("REST 可用（publishable）" if s.get("rest_ok") else "REST 不可用") + " · " + ("Auth 正常" if s.get("auth_ok") else "Auth 异常")),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">{cells_html}</div>', sanitize=False)
            with ui.element("div").classes("tool-row"):
                sb_in = ui.input(label="Supabase 项目 URL（例如 https://xxxx.supabase.co）", value=s.get("url") or "").props("dark outlined dense").classes("flex-1").style("min-width:280px")
                async def do_save_sb():
                    u = tools.sb_set_url(sb_in.value or "")
                    if not u:
                        ui.notify("请输入 Supabase 项目 URL", position="bottom-right"); return
                    s2 = await run.io_bound(tools.supabase_status, True)
                    if s2.get("ok"):
                        logstore.add("工具", "INFO", f"Supabase 项目 URL 保存成功：{s2.get('ref')}（REST 可用）")
                        ui.notify("连接成功，Supabase 项目可用", type="positive", position="bottom-right")
                    else:
                        logstore.add("工具", "WARN", f"Supabase 连接检测失败：{s2.get('error')}")
                        ui.notify(f"检测失败：{s2.get('error')}", type="negative", position="bottom-right")
                    sb_area.refresh()
                ui.button("保存并检测", icon="save").props("unelevated no-caps dense").classes("btn-green").style("height:40px;padding:0 16px").on_click(do_save_sb)

        with ui.element("div").classes("panel"):
            sb_st = tools.supabase_status()
            sb_chip = ('<span style="color:#5fe59b;font-size:12px">● 已连接</span>' if sb_st.get("ok") else
                       '<span style="color:#fca5a5;font-size:12px">● 检测失败</span>' if sb_st.get("configured") else
                       '<span style="color:#fcd34d;font-size:12px">● 待配置项目 URL</span>')
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">Supabase 数据库<span>PostgreSQL · 项目 mhofgvuzozqypmvfsbag · Publishable Key</span></div>{sb_chip}', sanitize=False)
            with ui.element("div").classes("panel-body"):
                ui.html('<div class="tool-tip" style="margin-top:0;margin-bottom:10px">项目已绑定 <span style="font-family:ui-monospace,monospace">https://mhofgvuzozqypmvfsbag.supabase.co</span>，当前使用 <b>Publishable key</b>：可直接调用 PostgREST（<span style="font-family:ui-monospace,monospace">/rest/v1/</span>，受 RLS 约束）与 Auth（<span style="font-family:ui-monospace,monospace">/auth/v1/</span>）；建表、改 RLS、管理用户等后台操作需要 Supabase 控制台或 <b>Secret key</b>。数据库直连：<span style="font-family:ui-monospace,monospace">postgresql://postgres:[DB密码]@db.mhofgvuzozqypmvfsbag.supabase.co:5432/postgres</span>（密码在控制台 Connect 页查看/重置）。</div>', sanitize=False)
            sb_area()

        # ---------------- Render
        @ui.refreshable
        def rd_panel():
            s = tools.render_status()
            if s.get("ok"):
                chip = f'<span style="color:#5fe59b;font-size:12px">● 已连接 · {esc(s.get("owner") or "账号正常")}</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 检测失败：{esc(s.get("error") or "未知错误")}</span>'
            rk = tools.RENDER_KEY
            rk_mask = rk[:10] + "…" + rk[-4:] if len(rk) > 18 else rk
            cells = [
                ("账号", esc(s.get("owner") or "—") + (f'（{esc(s.get("type") or "")}）' if s.get("type") else "")),
                ("邮箱", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("email") or "—")}</span>'),
                ("Owner ID", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("owner_id") or "—")}</span>'),
                ("服务数", f'{s.get("total", 0)} 个'),
                ("API Key", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(rk_mask)}</span>'),
                ("API", '<span style="font-family:ui-monospace,monospace;font-size:12px">api.render.com/v1</span>'),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            svc_html = ""
            if s.get("services"):
                rows = []
                for x in s["services"]:
                    line = f'<b style="color:#e7edf5">{esc(x.get("name") or "")}</b> · {esc((x.get("type") or "").replace("_", " "))}'
                    if x.get("region"):
                        line += f' · {esc(x["region"])}'
                    if x.get("url"):
                        line += f' · <a href="{esc(x["url"])}" target="_blank" style="color:#60a5fa">{esc(x["url"])}</a>'
                    if x.get("suspended"):
                        line += ' · <span style="color:#fca5a5">已挂起</span>'
                    rows.append(f'<div class="tool-meta" style="padding:2px 0">{line}</div>')
                svc_html = "".join(rows)
            else:
                svc_html = ('<div class="tool-tip" style="margin-top:8px;margin-bottom:0">当前账号下暂无服务。在 Render 控制台创建 Web Service / Static Site / '
                            'Postgres / Cron Job 后会自动显示在这里（免费层：静态站点免费、Web Service 750 小时/月、免费 Postgres 30 天）。</div>')
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">Render 云托管<span>Cloud PaaS · Web Service / Static Site / Postgres · API Key 已配置</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(160px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html(svc_html, sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def rd_refresh():
                            await run.io_bound(tools.render_status, True)
                            rd_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=rd_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Render 控制台", "https://dashboard.render.com", new_tab=True).classes("tool-link").style("font-size:12.5px;color:#60a5fa;margin-left:8px")
        rd_panel()

        # ---------------- Upstash
        @ui.refreshable
        def up_panel():
            s = tools.upstash_status()
            if s.get("ok"):
                chip = f'<span style="color:#5fe59b;font-size:12px">● 已连接 · {s.get("total", 0)} 个 Redis 数据库</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 检测失败：{esc(s.get("error") or "未知错误")}</span>'
            uk = tools.UPSTASH_KEY
            uk_mask = uk[:8] + "…" + uk[-4:] if len(uk) > 14 else uk
            cells = [
                ("账号邮箱", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("email") or "—")}</span>'),
                ("Developer API Key", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(uk_mask)}</span>'),
                ("Redis 数据库", f'{s.get("total", 0)} 个'),
                ("API", '<span style="font-family:ui-monospace,monospace;font-size:12px">api.upstash.com · HTTP Basic</span>'),
                ("免费额度", "Redis 500K 命令/月 · 256MB"),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            db_html = ""
            if s.get("databases"):
                rows = []
                for d in s["databases"]:
                    rows.append(f'<div class="tool-meta" style="padding:2px 0"><b style="color:#e7edf5">{esc(d.get("name") or "")}</b>'
                                f' · {esc(d.get("type") or "")} · {esc(d.get("region") or "")} · {esc(d.get("state") or "")}'
                                f' · <span style="font-family:ui-monospace,monospace">{esc(d.get("endpoint") or "")}:{esc(str(d.get("port") or ""))}</span></div>')
                db_html = "".join(rows)
            else:
                db_html = ('<div class="tool-tip" style="margin-top:8px;margin-bottom:0">当前没有 Redis 数据库。在 console.upstash.com 创建免费 Redis 数据库后会自动显示在这里，'
                           '并可用 REST URL + Token 接入应用（全球多区域、按请求计费）。</div>')
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">Upstash 无服务器数据<span>Serverless Redis / Vector / QStash · Developer API 已配置</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(160px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html(db_html, sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def up_refresh():
                            await run.io_bound(tools.upstash_status, True)
                            up_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=up_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Upstash 控制台", "https://console.upstash.com", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
        up_panel()

        # ---------------- CockroachDB
        @ui.refreshable
        def cr_panel():
            s = tools.cockroach_status()
            if s.get("ok"):
                chip = f'<span style="color:#5fe59b;font-size:12px">● 已连接 · {esc(s.get("cluster") or "")}</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 连接失败：{esc(s.get("error") or "未知错误")}</span>'
            cells = [
                ("集群", f'{esc(s.get("cluster") or "")}（{esc(s.get("edition") or "")} · {s.get("vcpu", "")} vCPU）'),
                ("Cluster ID", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("cluster_id") or "")}</span>'),
                ("部署", f'{esc(s.get("cloud") or "")} · {esc(s.get("region") or "")}'),
                ("版本", esc(s.get("version") or "—")),
                ("SQL 用户", esc(s.get("user") or "")),
                ("数据库", esc(s.get("database") or "") + (f' · 共 {len(s.get("databases") or [])} 个' if s.get("databases") else "")),
                ("用户表", f'{s.get("tables", 0)} 张'),
                ("连接地址", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("host") or "")}:{esc(str(s.get("port") or ""))}</span>'),
                ("连接串", f'<span style="font-family:ui-monospace,monospace;font-size:11.5px;word-break:break-all">{esc(s.get("dsn_mask") or "")}</span>'),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">CockroachDB Cloud<span>分布式 PostgreSQL 兼容数据库 · 账号 ahsaalem520@foxmail.com（Google）</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">连接串（含密码）可直接用于 psql / pg8000 / DSN 环境变量；<span style="font-family:ui-monospace,monospace">sslmode=require</span> 为 TLS 加密不校验 CA，若用 <span style="font-family:ui-monospace,monospace">verify-full</span> 需下载 CA 证书到 <span style="font-family:ui-monospace,monospace">~/.postgresql/root.crt</span>。面板已装 pg8000 直连集群执行只读探测。</div>', sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def cr_copy():
                            try:
                                await ui.clipboard.write(s.get("dsn") or "")
                                logstore.add("工具", "INFO", "CockroachDB 连接串已复制到剪贴板")
                                ui.notify("已复制连接串（含密码）", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制连接串", icon="content_copy", on_click=cr_copy).props("flat no-caps dense").classes("ghost-btn")
                        async def cr_refresh():
                            await run.io_bound(tools.cockroach_status, True)
                            cr_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=cr_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 CockroachDB 控制台", f'https://cockroachlabs.cloud/cluster/{tools.COCKROACH["cluster_id"]}/overview', new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
        cr_panel()

        # ---------------- Turso
        @ui.refreshable
        def turso_panel():
            s = tools.turso_status()
            if s.get("ok"):
                chip = f'<span style="color:#5fe59b;font-size:12px">● 已连接 · SQLite {esc(s.get("version") or "")}</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 连接失败：{esc(s.get("error") or "未知错误")}</span>'
            cells = [
                ("组织", esc(s.get("org") or "") + f' · {esc(s.get("database") or "")}'),
                ("数据库地址", f'<span style="font-family:ui-monospace,monospace;font-size:12px;word-break:break-all">{esc(s.get("url") or "")}</span>'),
                ("区域", esc(s.get("region") or "") + " · Free"),
                ("SQLite 版本", esc(s.get("version") or "—")),
                ("用户表", f'{s.get("table_count", 0)} 张' + ((" · " + esc(", ".join(s.get("tables") or []))) if s.get("tables") else "")),
                ("Auth Token", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("token_mask") or "")}</span>'),
                ("账号", "alimjan5800 · Google ahsaalem520@foxmail.com"),
                ("API", '<span style="font-family:ui-monospace,monospace;font-size:12px">POST /v2/pipeline · Bearer</span>'),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">Turso 数据库<span>SQLite 兼容 libSQL 云数据库 · 分类：数据库 · 账号 alimjan5800（Google）</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">连接串：<span style="font-family:ui-monospace,monospace">libsql://…</span> + Auth Token（Bearer）；HTTP pipeline 端点 <span style="font-family:ui-monospace,monospace">https://…/v2/pipeline</span> 已由面板实测连通（SELECT sqlite_version()）。免费版：9GB 存储、1B 行读/月、500 库。</div>', sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def turso_copy():
                            try:
                                await ui.clipboard.write(s.get("url") or "")
                                logstore.add("工具", "INFO", "Turso 数据库地址已复制到剪贴板")
                                ui.notify("已复制 Turso 数据库地址", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制数据库地址", icon="content_copy", on_click=turso_copy).props("flat no-caps dense").classes("ghost-btn")
                        async def turso_copy_tok():
                            try:
                                await ui.clipboard.write(s.get("token") or "")
                                ui.notify("已复制 Turso Auth Token", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制 Token", icon="key", on_click=turso_copy_tok).props("flat no-caps dense").classes("ghost-btn")
                        async def turso_refresh():
                            await run.io_bound(tools.turso_status, True)
                            turso_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=turso_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Turso 控制台", f'https://app.turso.tech/{tools.TURSO_DB["org"]}/databases/{tools.TURSO_DB["database"]}', new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
        turso_panel()

        # ---------------- n8n Cloud
        @ui.refreshable
        def n8n_panel():
            s = tools.n8n_status()
            if s.get("ok"):
                chip = '<span style="color:#5fe59b;font-size:12px">● 在线 · 实例健康</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 不可用：{esc(s.get("error") or "未知错误")}</span>'
            cells = [
                ("实例地址", f'<a href="{esc(s.get("url") or "")}" target="_blank" style="color:#60a5fa;font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("name") or "")}.app.n8n.cloud</a>'),
                ("登录邮箱", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("email") or "")}</span>'),
                ("账户密码", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("password") or "")}</span>'),
                ("套餐 / 区域", esc(s.get("plan") or "") + " · " + esc(s.get("region") or "")),
                ("健康检查", esc(s.get("status") or "—") + " · /healthz"),
                ("界面语言", esc(s.get("locale") or "—") + (" · 邮件 SMTP 已配置" if s.get("smtp") else "")),
                ("账号", "work@talay.work · 本次注册：" + "只有我一个人 / Engineering / 自学"),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">n8n Cloud 工作流自动化<span>可视化工作流 / 1000+ 集成 · 分类：工具 · 免费试用 14 天</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">用 work@talay.work + 上述密码登录实例（邮箱验证码注册，已通过 Turnstile 人机验证并创建实例；已选填官方引导问卷：团队规模 Only me、角色 Engineering、了解渠道 Google、暂未确定自动化场景）。可在实例内 Settings → API 生成 API Key 后用 Webhook / REST 接入面板或业务。</div>', sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def n8n_copy():
                            try:
                                await ui.clipboard.write(s.get("url") or "")
                                ui.notify("已复制 n8n 实例地址", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制实例地址", icon="content_copy", on_click=n8n_copy).props("flat no-caps dense").classes("ghost-btn")
                        async def n8n_refresh():
                            await run.io_bound(tools.n8n_status, True)
                            n8n_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=n8n_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 n8n 实例", s.get("url") or "https://solare-panel.app.n8n.cloud", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                        ui.link("Cloud 控制台", "https://app.n8n.cloud/account/setup", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:10px")
        n8n_panel()

        # ------------------------------------------------ Lightning AI
        def lightning_panel():
            s = tools.lightning_status()
            if s.get("ok") and s.get("lockdown"):
                chip = '<span style="color:#fbbf24;font-size:12px">● 密钥有效 · 平台 API lockdown</span>'
            elif s.get("ok"):
                chip = f'<span style="color:#5fe59b;font-size:12px">● 已连接 · 沙盒 {s.get("sandboxes", 0)}</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 不可用：{esc(s.get("error") or "未知错误")}</span>'
            cells = [
                ("组织 / 团队空间", esc(s.get("org") or "") + " · " + esc(s.get("teamspace") or "")),
                ("免费工作室", f'<a href="{esc(s.get("studio_url") or "")}" target="_blank" style="color:#60a5fa;font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("studio") or "")}</a>'),
                ("套餐", esc(s.get("plan") or "")),
                ("服务账号", esc(s.get("sa_name") or "") + " · key 到期 " + esc(s.get("sa_expires") or "")),
                ("服务账号密钥", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("key_mask") or "")}</span>'),
                ("API 状态", esc(s.get("note") or (("在线 · 沙盒 " + str(s.get("sandboxes", 0)) + " 个") if s.get("ok") else (s.get("error") or "")))),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">Lightning AI 工作室 / 云沙盒<span>platform.lightning.ai · 账号 GitHub talay0998（Google 授权登录）· Studio + Sandbox SDK</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">Lightning AI 免费档含 1 个免费 CPU Studio（4 核 · 16 GB · 400 GB，0.33 积分/小时免费）；GPU 与额外积分需付费/绑卡。已在组织设置 → Service accounts 创建服务账号 <b>solare-panel</b>（团队空间 general · Member），其密钥（lit_sa_ 开头，2027-03-15 到期）作为 LIGHTNING_API_KEY 供 lightning-sdk / CLI 使用；也可在平台的 Model APIs（https://platform.lightning.ai/api/v1，OpenAI 兼容）调用模型。</div>', sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def lt_copy_key():
                            try:
                                await ui.clipboard.write(tools.LIGHTNING_KEY or "")
                                ui.notify("已复制 Lightning 服务账号密钥", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制服务账号密钥", icon="content_copy", on_click=lt_copy_key).props("flat no-caps dense").classes("ghost-btn")
                        async def lt_refresh():
                            await run.io_bound(tools.lightning_status, True)
                            lightning_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=lt_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开免费 Studio", s.get("studio_url") or "https://platform.lightning.ai", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                        ui.link("组织设置", "https://platform.lightning.ai/talay0998-org/general", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:10px")
        lightning_panel()

        # ------------------------------------------------ Modal
        def modal_panel():
            s = tools.modal_status()
            if s.get("ok"):
                chip = '<span style="color:#5fe59b;font-size:12px">● Token 有效 · 控制面连通</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 不可用：{esc(s.get("error") or "未知错误")}</span>'
            cells = [
                ("工作区", esc(s.get("workspace") or "") + " · " + esc(s.get("email") or "")),
                ("套餐 / 免费额度", esc(s.get("plan") or "") + " · " + esc(s.get("free") or "")),
                ("API Token", esc(s.get("token_name") or "") + " · " + esc(s.get("token_mask") or "")),
                ("环境", " / ".join(s.get("envs") or []) or "—"),
                ("沙盒区域", esc(s.get("region") or "")),
                ("测试沙盒", esc(s.get("tested_sandbox") or "") + " · 已终止"),
            ]
            cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">Modal 无服务器沙盒 / GPU<span>modal.com · Google 账号 ahsaalem520 登录 · app {esc(s.get("app") or "")} · gVisor Sandbox · SDK {esc(s.get("sdk") or "modal")}</span></div>{chip}', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">Modal 按秒计费：Starter 每月赠 $1 免费额度（绑定付款方式共 $30）；已用 SDK 实测创建 gVisor 沙盒（Debian 13）并在区域 <b>ap</b> 调度到 <b>ap-south（孟买 · GCP）</b>，测试后已终止。面板内 SDK 读校验为只读调用，不产生费用。凭据已写入容器 .env（MODAL_TOKEN_ID / MODAL_TOKEN_SECRET），可在 API 脚本或 modal CLI 使用。</div>', sanitize=False)
                    with ui.element("div").classes("tool-row"):
                        async def md_copy_id():
                            try:
                                await ui.clipboard.write(tools.MODAL_TOKEN_ID or "")
                                ui.notify("已复制 Modal Token ID", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制 Token ID", icon="content_copy", on_click=md_copy_id).props("flat no-caps dense").classes("ghost-btn")
                        async def md_copy_secret():
                            try:
                                await ui.clipboard.write(tools.MODAL_TOKEN_SECRET or "")
                                ui.notify("已复制 Modal Token Secret", type="positive", position="bottom-right")
                            except Exception as ex:
                                ui.notify(f"复制失败：{ex}", type="negative", position="bottom-right")
                        ui.button("复制 Token Secret", icon="key", on_click=md_copy_secret).props("flat no-caps dense").classes("ghost-btn")
                        async def md_refresh():
                            await run.io_bound(tools.modal_status, True)
                            modal_panel.refresh()
                        ui.button("刷新检测", icon="refresh", on_click=md_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Modal 控制台", s.get("dashboard") or "https://modal.com/apps/ahsaalem520/main", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                        ui.link("API Tokens", "https://modal.com/settings/ahsaalem520/tokens/api-tokens", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:10px")
        modal_panel()

    # ======================================================== services view
    # ======================================================== gpu view
    def render_gpu():
        gpu_s = state.setdefault("gpu", {"node": "colab", "out": None, "job_id": None, "job": None})
        ui.html('<div class="page-head"><div><h1>算力卡</h1><p>Google Colab / Kaggle 免费 GPU · 多节点隧道接入 · 状态监控 / 远程执行 / 后台任务 / 日志归档</p></div></div>', sanitize=False)
        nodes = gpu.node_list()
        ids = [n["id"] for n in nodes]
        cur = gpu_s.get("node") or "colab"
        if cur not in ids:
            cur = ids[0]
            gpu_s["node"] = cur

        # ---------------- node switcher
        with ui.element("div").classes("flex items-center gap-2 flex-wrap").style("margin-bottom:14px"):
            for n in nodes:
                active = (n["id"] == cur)
                if n["online"]:
                    dot, stxt = "●", "在线"
                elif n["url"]:
                    dot, stxt = "●", "离线"
                else:
                    dot, stxt = "○", "未接入"
                icon = n.get("icon") or "🖥️"
                col = "#5fe59b" if n["online"] else ("#fbbf24" if n["url"] else "#64748b")
                b = ui.button(f'{icon} {n["label"]}  {dot} {stxt}', on_click=lambda nid=n["id"]: pick_node(nid))
                b.props("unelevated no-caps dense").style(
                    f"height:38px;padding:0 16px;font-size:12.5px;border-radius:10px;"
                    + (f"background:#103125;color:#8ff0bb;border:1px solid #1f6b4a" if active and n["online"]
                       else f"background:#162030;color:#cbd5e1;border:1px solid {'#3b5b8a' if active else '#22314a'}")
                )

        def pick_node(nid):
            gpu_s["node"] = nid
            gpu_s["out"] = None
            gpu_s["job_id"] = None
            gpu_s["job"] = None
            view_area.refresh()

        PY_CHECK = ("python3 -c \"import torch;print('torch', torch.__version__);print('cuda', torch.version.cuda);"
                    "print('available', torch.cuda.is_available());"
                    "print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')\"")
        GPU_BENCH = ("python3 -c \"import time,torch;a=torch.randn(4096,4096,device='cuda');torch.cuda.synchronize();"
                     "t=time.time();[a@a for _ in range(10)];torch.cuda.synchronize();dt=time.time()-t;"
                     "print(torch.cuda.get_device_name(0));"
                     "print('10x 4096^3 FP32 matmul: %.2fs (%.1f TFLOPS)'%(dt,10*2*4096**3/dt/1e12))\"")

        @ui.refreshable
        def gpu_live():
            gs = gpu.state_summary(cur)
            st = gpu.status(cur) if gs["online"] else {"ok": False, "error": ""}
            ok = bool(gs["online"] and st.get("ok"))
            if ok:
                gname0 = (st.get("gpu") or {}).get("name") or (gs.get("gpu") or {}).get("name") or "GPU"
                chip = f'<span style="color:#5fe59b;font-size:12px">● 在线 · {esc(str(gname0))} 算力就绪</span>'
            elif gs["online"]:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 隧道在线 · Worker 无响应：{esc(st.get("error") or "未知错误")}</span>'
            elif gs["url"]:
                chip = f'<span style="color:#fbbf24;font-size:12px">● 离线 · 最近心跳 {gs["age"] if gs["age"] is not None else "—"} 秒前（supervisor 正在自动重连）</span>'
            else:
                chip = '<span style="color:#fca5a5;font-size:12px">○ 未接入</span>'
            with ui.element("div").classes("panel").style("margin-bottom:16px"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">{esc(gs.get("icon") or "")} {esc(gs["label"])} 算力节点<span>{esc(gs["platform"])} · cloudflared 隧道 · 心跳 30s · supervisor 守护</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        ui.button("刷新状态", icon="refresh", on_click=lambda: gpu_live.refresh()).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("panel-body"):
                    if ok:
                        g = st.get("gpu") or {}
                        sysi = st.get("system") or {}
                        tj = sysi.get("torch") or {}
                        tk = sysi.get("disk") or {}
                        load = " / ".join(str(x) for x in (sysi.get("loadavg") or [])) or "—"
                        mem_tot = g.get("mem_total_mb") or 0
                        mem_used = g.get("mem_used_mb") or 0
                        mem_pct = round(100 * mem_used / mem_tot, 1) if mem_tot else 0
                        util = g.get("util") or 0
                        n_gpu = 1
                        try:
                            import subprocess as _sp
                        except Exception:
                            pass

                        def _bar(pct, color):
                            return (f'<div style="height:5px;border-radius:3px;background:#162030;margin-top:5px;overflow:hidden">'
                                    f'<div style="height:100%;width:{max(0, min(100, pct))}%;background:{color}"></div></div>')

                        temp = g.get("temp")
                        pw = g.get("power_w")
                        pl = g.get("power_limit_w")
                        glist = st.get("gpus") or gs.get("gpus") or ([g] if g else [])
                        gpu_cells = []
                        if len(glist) > 1:
                            for gi, gg in enumerate(glist):
                                m_used = gg.get("mem_used_mb") or 0
                                m_tot = gg.get("mem_total_mb") or 0
                                m_pct = round(100 * m_used / m_tot, 1) if m_tot else 0
                                u = gg.get("util") or 0
                                gpu_cells.append((
                                    f'GPU {gi + 1} · {esc(str(gg.get("name") or "—"))}',
                                    f'{m_used:.0f} / {m_tot:.0f} MiB · {m_pct}%{_bar(m_pct, "#38bdf8")} '
                                    f'利用率 {u:.0f}%{_bar(u, "#5fe59b")} '
                                    f'{gg.get("temp") if gg.get("temp") is not None else "—"} °C · '
                                    f'{gg.get("power_w") if gg.get("power_w") is not None else "—"} / {gg.get("power_limit_w") if gg.get("power_limit_w") is not None else "—"} W'
                                ))
                        cells = gpu_cells + [
                            ("GPU 型号", esc(str(g.get("name") or "—")) + (f' × {len(glist)}' if len(glist) > 1 else "")),
                            ("显存", f'{mem_used:.0f} / {mem_tot:.0f} MiB · {mem_pct}%{_bar(mem_pct, "#38bdf8")}'),
                            ("GPU 利用率", f'{util:.0f}%{_bar(util, "#5fe59b")}'),
                            ("温度 / 功耗", f'{temp if temp is not None else "—"} °C · {pw if pw is not None else "—"} / {pl if pl is not None else "—"} W'),
                            ("PyTorch", f'{esc(str(tj.get("torch") or "—"))} · CUDA {esc(str(tj.get("cuda") or "—"))} · {"可用" if tj.get("available") else "不可用"}'),
                            ("驱动版本", esc(str(g.get("driver") or "—"))),
                            ("内存", f'{sysi.get("mem_used_gb", "—")} / {sysi.get("mem_total_gb", "—")} GB'),
                            ("磁盘 工作目录", f'{tk.get("used_gb", "—")} / {tk.get("total_gb", "—")} GB（余 {tk.get("free_gb", "—")} GB）'),
                            ("CPU / 负载", f'{sysi.get("cpu_count", "—")} 核 · 负载 {esc(load)}'),
                            ("运行时长", fmt_uptime(sysi.get("uptime_sec") or 0)),
                            ("主机名", esc(str(sysi.get("hostname") or gs.get("host") or "—"))),
                            ("Python / 工作目录", esc(str(sysi.get("python") or "—")) + " · " + esc(str(sysi.get("workdir") or gs.get("workdir") or "—"))),
                        ]
                        cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                        ui.html(f'<div class="tool-grid">{cells_html}</div>', sanitize=False)
                        ui.html(f'<div class="tool-tip" style="margin-top:10px">隧道：<a href="{esc(gs["url"])}" target="_blank" rel="noopener" style="color:#5fe59b">{esc(gs["url"])}</a> · Worker v{esc(gs.get("worker_version") or "—")} · 后台任务 {st.get("jobs_running", 0)} 个运行中 · 归档任务 {gs.get("archived_count", 0)} 条</div>', sanitize=False)
                    else:
                        last = gs.get("gpu") or {}
                        info = ""
                        if gs["online"] or gs.get("url"):
                            info = (f'<div class="tool-meta" style="padding-top:6px">'
                                    f'<span>隧道 <span style="font-family:ui-monospace,monospace">{esc(gs.get("url") or "—")}</span></span>'
                                    f'<span>最近心跳 {gs["age"] if gs["age"] is not None else "—"} 秒前</span>'
                                    + (f'<span>上次 GPU {esc(last.get("name") or "")}</span>' if last.get("name") else "")
                                    + f'<span>归档任务 {gs.get("archived_count", 0)} 条</span>'
                                    + '</div>')
                        err = gs.get("tunnel_error") or (st.get("error") if not st.get("ok") else "")
                        if cur == "kaggle":
                            hint = 'Kaggle 节点尚未在线。请在 Kaggle 笔记本右侧 <b>Settings → Accelerator</b> 选择 <b>GPU T4×2</b>（Internet 打开），然后在代码单元格运行下方接入命令；约 30–60 秒后此处自动变为在线。'
                        else:
                            hint = 'Colab 节点尚未在线。请在 Colab 打开笔记本并确认运行时为 <b>T4 GPU</b>，然后在左侧「终端」粘贴下方接入命令（或运行笔记本里的唤醒单元格）；约 30–60 秒后此处会自动变为在线。'
                        ui.html(f'<div class="tool-tip" style="margin-top:2px">{hint}</div>'
                                + info
                                + (f'<div class="tool-tip" style="color:#fca5a5">最近错误：{esc(err)}</div>' if err else ''), sanitize=False)

        gpu_live()
        gs = gpu.state_summary(cur)

        # ---------------- bootstrap / wake command
        boot_cmd = gpu.bootstrap_command(cur)
        keep_cell = (
            "# Solare 算力卡 · 保活 / 自动唤醒单元（在笔记本代码单元格运行一次，保持运行时活跃）\n"
            "import subprocess, time, urllib.request\n"
            f'CMD = """{boot_cmd}"""\n'
            "while True://n"
            "    try://n"
            '        urllib.request.urlopen("http://127.0.0.1:8765/ping", timeout=3).read()\n'
            "        alive = True\n"
            "    except Exception://n"
            "        alive = False\n"
            "    if not alive://n"
            '        print("worker offline -> restarting...", flush=True)\n'
            '        subprocess.run(["bash", "-lc", CMD], timeout=300)\n'
            '    print(time.strftime("%H:%M:%S"), "worker", "alive" if alive else "restarted", flush=True)\n'
            "    time.sleep(60)\n"
        )
        with ui.element("div").classes("panel").style("margin-bottom:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">接入 / 唤醒命令<span>{esc(gs.get("label") or cur)} · 一次执行，supervisor 守护 + 自动重连</span></div>', sanitize=False)

                async def copy_boot():
                    await ui.clipboard.write(boot_cmd)
                    ui.notify("已复制接入命令", position="bottom-right")

                ui.button("复制接入命令", icon="content_copy", on_click=copy_boot).props("flat no-caps dense").classes("ghost-btn")
            with ui.element("div").classes("panel-body"):
                ui.html(f'<pre class="tool-pre" style="margin-top:0">{esc(boot_cmd)}</pre>'
                        '<div class="tool-tip">执行后会在节点上部署 supervisor 守护进程：Worker 崩溃/被杀 3 秒内自动拉起，cloudflared 断开自动重建隧道并重新注册；任务元数据与日志落盘，并每 15 秒同步到面板归档（节点离线/回收后仍可在下方查看日志）。</div>', sanitize=False)
                with ui.element("div").classes("panel-head").style("margin-top:14px;padding-left:0;border-bottom:none"):
                    ui.html('<div class="ttl" style="font-size:13px">保活 / 自动唤醒单元格<span>Colab / Kaggle 通用：保持运行时活跃 + Worker 掉线自动重拉</span></div>', sanitize=False)

                    async def copy_cell():
                        await ui.clipboard.write(keep_cell)
                        ui.notify("已复制唤醒单元格代码", position="bottom-right")

                    ui.button("复制单元格", icon="content_copy", on_click=copy_cell).props("flat no-caps dense").classes("ghost-btn")
                ui.html(f'<pre class="tool-pre">{esc(keep_cell)}</pre>'
                        '<div class="tool-tip">把上面代码粘贴到笔记本的一个代码单元格里运行：每 60 秒输出一次心跳可避免空闲回收（约 90 分钟），发现 Worker 失联会自动重新执行接入命令。免费版单次会话仍约 12 小时上限。</div>', sanitize=False)

        # ---------------- remote command
        @ui.refreshable
        def gpu_out():
            r = gpu_s.get("out")
            if not r:
                ui.html('<div class="tool-out"><div class="tool-tip">执行结果会显示在这里。</div></div>', sanitize=False)
                return
            res = r.get("res") or {}
            if not res.get("ok"):
                ui.html(f'<div class="tool-out"><div class="tts-err" style="padding-top:10px">$ {esc(r.get("cmd") or "")}<br>失败：{esc(res.get("error") or "未知错误")}</div></div>', sanitize=False)
                return
            out = res.get("stdout") or ""
            errtxt = res.get("stderr") or ""
            body = out + (("\n[stderr]\n" + errtxt) if errtxt else "")
            if not body.strip():
                body = "(无输出)"
            meta = (f'<div class="tool-meta" style="padding-top:10px"><span>$ {esc(r.get("cmd") or "")}</span>'
                    f'<span>退出码 {res.get("rc", 0)}</span><span>耗时 {res.get("elapsed", 0)} s</span>'
                    + (f'<span>{esc(r.get("ts") or "")}</span>' if r.get("ts") else "") + '</div>')
            ui.html(f'<div class="tool-out">{meta}<pre class="tool-pre">{esc(body)}</pre></div>', sanitize=False)

        cmd_in = None
        to_sel = None

        async def run_cmd(text=None):
            cmd = (text if text is not None else (cmd_in.value or "")).strip()
            if not cmd:
                ui.notify("请先输入命令", position="bottom-right")
                return
            if text is not None:
                try:
                    cmd_in.value = cmd
                except Exception:
                    pass
            gpu_s["out"] = {"cmd": cmd, "res": {"ok": True, "stdout": "⏳ 正在执行…", "stderr": "", "rc": 0, "elapsed": 0}}
            gpu_out.refresh()
            res = await run.io_bound(gpu.execute, cur, cmd, int(to_sel.value or 60))
            gpu_s["out"] = {"cmd": cmd, "res": res, "ts": time.strftime("%H:%M:%S")}
            gpu_out.refresh()
            try:
                if res.get("ok"):
                    logstore.add("算力卡", "INFO", f"[{cur}] 远程命令：{cmd[:80]}（rc={res.get('rc')}，{res.get('elapsed')}s）")
                else:
                    logstore.add("算力卡", "ERROR", f"[{cur}] 远程命令失败：{cmd[:80]} → {res.get('error')}")
            except Exception:
                pass

        def clear_out():
            gpu_s["out"] = None
            gpu_out.refresh()

        with ui.element("div").classes("panel").style("margin-bottom:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">远程命令<span>在 {esc(gs.get("label") or cur)} 运行时中执行 shell 命令（≤ 85 秒；长任务请用下方后台任务）</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    cmd_in = ui.input("命令", placeholder="如 nvidia-smi / ls -la / pip list").props("outlined dark dense").classes("tool-sel")
                    to_sel = ui.select({"30": "30 秒", "60": "60 秒", "85": "85 秒"}, value="60", label="超时").props("dark outlined dense options-dense").classes("tool-sel-sm")
                    ui.button("执行", icon="play_arrow", on_click=lambda: run_cmd()).props("unelevated no-caps dense").classes("btn-green").style("height:40px;padding:0 18px")
                with ui.element("div").classes("flex items-center gap-2 flex-wrap").style("margin-top:10px"):
                    ui.button("nvidia-smi", icon="speed", on_click=lambda: run_cmd("nvidia-smi")).props("flat no-caps dense").classes("ghost-btn")
                    ui.button("PyTorch 检测", icon="memory", on_click=lambda: run_cmd(PY_CHECK)).props("flat no-caps dense").classes("ghost-btn")
                    ui.button("GPU 基准测试", icon="bolt", on_click=lambda: run_cmd(GPU_BENCH)).props("flat no-caps dense").classes("ghost-btn")
                    ui.button("清空输出", icon="clear_all", on_click=clear_out).props("flat no-caps dense").classes("ghost-btn")
                gpu_out()

        # ---------------- background jobs
        @ui.refreshable
        def job_log():
            jid = gpu_s.get("job_id")
            if not jid:
                ui.html('<div class="tool-out"><div class="tool-tip">选择任务并点击「查看日志」。</div></div>', sanitize=False)
                return
            r = gpu_s.get("job") or {}
            if not r.get("ok"):
                ui.html(f'<div class="tool-out"><div class="tts-err" style="padding-top:10px">读取任务失败：{esc(r.get("error") or "未知错误")}</div></div>', sanitize=False)
                return
            j = r.get("job") or {}
            arch = " · 面板归档" if r.get("archived") else ""
            meta = (f'<div class="tool-meta" style="padding-top:10px"><span>任务 {esc(j.get("id") or "")}</span>'
                    f'<span>{esc(j.get("status") or "")}{arch}</span>'
                    f'<span>rc {j.get("rc") if j.get("rc") is not None else "—"}</span>'
                    f'<span>$ {esc(j.get("cmd") or "")}</span></div>')
            ui.html(f'<div class="tool-out">{meta}<pre class="tool-pre">{esc(r.get("log") or "(暂无日志)")}</pre></div>', sanitize=False)

        async def open_job():
            jid = jsel.value
            if not jid:
                ui.notify("请先选择一个任务", position="bottom-right")
                return
            gpu_s["job_id"] = jid
            r = await run.io_bound(gpu.job, cur, jid)
            if not r.get("ok"):
                r = gpu.archived_job(cur, jid)
            gpu_s["job"] = r
            job_log.refresh()

        async def kill_job_ui():
            jid = jsel.value
            if not jid:
                ui.notify("请先选择一个任务", position="bottom-right")
                return
            r = await run.io_bound(gpu.kill, cur, jid)
            if r.get("ok"):
                ui.notify("已终止任务", type="positive", position="bottom-right")
                logstore.add("算力卡", "INFO", f"[{cur}] 终止后台任务 {jid}")
            else:
                ui.notify(r.get("error") or "终止失败", type="negative", position="bottom-right")
            jobs_area.refresh()
            gpu_s["job"] = await run.io_bound(gpu.job, cur, jid)
            if not (gpu_s["job"] or {}).get("ok"):
                gpu_s["job"] = gpu.archived_job(cur, jid)
            job_log.refresh()

        async def submit_job_ui():
            cmd = (jcmd.value or "").strip()
            if not cmd:
                ui.notify("请先输入任务命令", position="bottom-right")
                return
            r = await run.io_bound(gpu.submit, cur, cmd, (jname.value or "").strip())
            if r.get("ok"):
                j = r.get("job") or {}
                ui.notify(f'任务已提交：{j.get("id")}', type="positive", position="bottom-right")
                logstore.add("算力卡", "INFO", f"[{cur}] 提交后台任务 {j.get('id')}：{cmd[:80]}")
                jcmd.value = ""
                jname.value = ""
                jobs_area.refresh()
                gpu_s["job_id"] = j.get("id")
                gpu_s["job"] = await run.io_bound(gpu.job, cur, j.get("id"))
                job_log.refresh()
            else:
                ui.notify(r.get("error") or "提交失败", type="negative", position="bottom-right")
                logstore.add("算力卡", "ERROR", f"[{cur}] 提交后台任务失败：{cmd[:80]} → {r.get('error')}")

        @ui.refreshable
        def jobs_area():
            online = gpu.state_summary(cur)["online"]
            arch = gpu.archived_jobs(cur)
            live = []
            err = ""
            if online:
                r = gpu.jobs(cur)
                if r.get("ok"):
                    live = r.get("jobs") or []
                else:
                    err = r.get("error") or "未知错误"
            else:
                err = "节点离线，当前显示面板归档的任务日志"
            live_ids = {j.get("id") for j in live}
            merged = [dict(j, archived=False) for j in live]
            for a in arch:
                if a.get("id") not in live_ids:
                    merged.append(dict(a, archived=True))
            merged.sort(key=lambda x: x.get("started") or 0, reverse=True)
            try:
                jsel.set_options({j["id"]: f'{j.get("status")} · {j.get("name")}{"（归档）" if j.get("archived") else ""}' for j in merged[:30]})
            except Exception:
                pass
            tip = f'<div class="tool-tip">{esc(err)}</div>' if err else ""
            if not merged:
                ui.html(tip + '<div class="tool-tip">暂无后台任务。</div>', sanitize=False)
                return
            rows = []
            for j in merged[:30]:
                stt = j.get("status")
                color = {"running": "#fbbf24", "done": "#5fe59b", "failed": "#fca5a5"}.get(stt, "#fb923c" if stt == "interrupted" else "#9fb3c8")
                elapsed = (j.get("ended") or time.time()) - (j.get("started") or 0)
                tag = '<span style="font-size:10px;color:#9fb3c8;border:1px solid #2a3a52;border-radius:5px;padding:1px 5px">归档</span>' if j.get("archived") else ""
                rows.append(
                    f'<div style="display:flex;align-items:center;gap:10px;padding:9px 12px;border:1px solid #182437;border-radius:10px;background:#0c1420">'
                    f'<span style="color:{color};font-size:11px;min-width:74px">● {esc(str(stt or ""))}</span>'
                    f'{tag}'
                    f'<b style="font-size:12.5px;min-width:110px">{esc(j.get("name") or "")}</b>'
                    f'<span style="font-family:ui-monospace,monospace;font-size:11.5px;color:#9fd3ff;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{esc(j.get("cmd") or "")}</span>'
                    f'<span style="font-size:11px;color:var(--mut)">{int(elapsed)}s</span>'
                    f'<span style="font-size:11px;color:var(--mut)">rc {j.get("rc") if j.get("rc") is not None else "—"}</span>'
                    f'</div>')
            ui.html(tip + f'<div style="display:grid;gap:7px;margin-top:12px">{"".join(rows)}</div>', sanitize=False)

        with ui.element("div").classes("panel").style("margin-bottom:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html(f'<div class="ttl">后台任务<span>{esc(gs.get("label") or cur)} 中常驻运行；日志每 15 秒同步到面板归档，节点回收后仍可回看</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    jname = ui.input("任务名称（可选）", placeholder="如 bench / train").props("outlined dark dense").classes("tool-sel-sm")
                    jcmd = ui.input("任务命令", placeholder="如 python3 train.py --epochs 10").props("outlined dark dense").classes("tool-sel")
                    ui.button("提交后台任务", icon="rocket_launch", on_click=lambda: submit_job_ui()).props("unelevated no-caps dense").classes("btn-green").style("height:40px;padding:0 18px")
                with ui.element("div").classes("tool-row").style("margin-top:10px"):
                    jsel = ui.select({}, label="选择任务（查看日志 / 终止）").props("dark outlined dense options-dense").classes("tool-sel")
                    ui.button("查看日志", icon="article", on_click=lambda: open_job()).props("flat no-caps dense").classes("ghost-btn")
                    ui.button("终止任务", icon="stop_circle", on_click=lambda: kill_job_ui()).props("flat no-caps dense").classes("ghost-btn")
                    ui.button("刷新任务", icon="refresh", on_click=lambda: jobs_area.refresh()).props("flat no-caps dense").classes("ghost-btn")
                jobs_area()
                job_log()

        state["gpu_hooks"] = [gpu_live.refresh, jobs_area.refresh]

    # ======================================================== sandbox view (Freestyle VMs)
    def render_sandbox():
        sbx = state.setdefault("sbx", {"out": None, "cmd": "", "ref": ""})
        ui.html('<div class="page-head"><div><h1>沙盒</h1><p>Freestyle 云沙盒（API v5）· InstaBox 云沙盒（免费 4 vCPU · 8 GiB · 20 GiB）· boxes.dev 云开发机（dvb CLI）· 暂停 / 恢复 / 远程执行</p></div></div>', sanitize=False)

        def _state_chip(st):
            st = (st or "").lower()
            if st == "running":
                return '<span style="color:#5fe59b;font-size:12px">● 运行中</span>'
            if st in ("paused", "pausing", "suspended", "suspending"):
                return '<span style="color:#fbbf24;font-size:12px">● 已暂停</span>'
            if st in ("starting", "restoring", "resuming", "creating"):
                return '<span style="color:#60a5fa;font-size:12px">● 启动中</span>'
            if st in ("stopped", "deleted", "deleting", "stopping"):
                return '<span style="color:#94a3b8;font-size:12px">○ 已停止</span>'
            if st == "error":
                return '<span style="color:#fca5a5;font-size:12px">● 错误</span>'
            return f'<span style="color:#94a3b8;font-size:12px">○ {esc(st or "未知")}</span>'

        @ui.refreshable
        def sbx_panel():
            s = tools.freestyle_status()
            if s.get("ok"):
                chip = (f'<span style="color:#5fe59b;font-size:12px">● API 已连接 · 共 {s.get("total", 0)} 台'
                        f'（运行 {s.get("running", 0)} · 暂停 {s.get("paused", 0)} · 停止 {s.get("stopped", 0)}）</span>')
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 连接失败：{esc(s.get("error") or "未知错误")}</span>'
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">🪄 Freestyle 沙盒账号<span>api.freestyle.sh / v5 · 账号级 API Key · Dashboard dash.freestyle.sh</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        async def sbx_refresh():
                            await run.io_bound(tools.freestyle_status, True)
                            sbx_panel.refresh()
                        ui.button("刷新", icon="refresh", on_click=sbx_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Freestyle 控制台", "https://dash.freestyle.sh", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                with ui.element("div").classes("panel-body"):
                    cells = [
                        ("API 端点", '<span style="font-family:ui-monospace,monospace;font-size:12px">https://api.freestyle.sh/v5</span>'),
                        ("API Key", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("key_mask") or "")}</span>'),
                        ("VM 总数", f'{s.get("total", 0)} 台 · 运行 {s.get("running", 0)}'),
                        ("默认规格", "4 vCPU · 8 GiB RAM · 32 GiB 磁盘（Ubuntu 24.04）"),
                    ]
                    cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">Freestyle 提供真实 Linux 虚拟机：root 权限、毫秒级启动、暂停时保留内存与磁盘状态、可快照与克隆；适合运行不可信代码、安装依赖、长期有状态环境。VM 默认 30 天未运行自动删除，创建后请按需使用。</div>', sanitize=False)

            vms = s.get("vms") or []
            if s.get("ok") and not vms:
                with ui.element("div").classes("panel").style("margin-top:16px"):
                    with ui.element("div").classes("panel-body"):
                        ui.html('<div class="tool-tip" style="margin:0">还没有沙盒 VM。可在下方「创建沙盒」新建一台，或到 Freestyle 控制台查看。</div>', sanitize=False)
            for vm in vms:
                ref = vm.get("slug") or vm.get("id")
                r = {"cpu": vm.get("cpu"), "memory": vm.get("memory"), "storage": vm.get("storage")}
                mem = r.get("memory")
                memtxt = f'{round(mem / 1024, 1)} GiB' if isinstance(mem, (int, float)) and mem else "—"
                st = vm.get("state")
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-head"):
                        ui.html(f'<div class="ttl">🧊 {esc(vm.get("name") or ref or "")}<span>slug {esc(vm.get("slug") or "—")} · {esc(vm.get("id") or "")}</span></div>{_state_chip(st)}', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2"):
                            if st == "running":
                                async def do_pause(rf=ref):
                                    res = await run.io_bound(tools.freestyle_action, rf, "pause")
                                    if res.get("ok"):
                                        logstore.add("沙盒", "INFO", f"Freestyle VM {rf} 已暂停")
                                        ui.notify(f"已暂停 {rf}", type="positive", position="bottom-right")
                                    else:
                                        ui.notify(f"暂停失败：{res.get('error')}", type="negative", position="bottom-right")
                                    sbx_panel.refresh()
                                ui.button("暂停", icon="pause", on_click=do_pause).props("flat no-caps dense").classes("ghost-btn")
                            else:
                                async def do_start(rf=ref):
                                    res = await run.io_bound(tools.freestyle_action, rf, "start")
                                    if res.get("ok"):
                                        logstore.add("沙盒", "INFO", f"Freestyle VM {rf} 已启动")
                                        ui.notify(f"已启动 {rf}", type="positive", position="bottom-right")
                                    else:
                                        ui.notify(f"启动失败：{res.get('error')}", type="negative", position="bottom-right")
                                    sbx_panel.refresh()
                                ui.button("启动", icon="play_arrow", on_click=do_start).props("flat no-caps dense").classes("ghost-btn")
                            def ask_delete(rf=ref):
                                with ui.dialog() as dlg, ui.card().style("background:#0d1522;border:1px solid #22314a;min-width:320px"):
                                    ui.html(f'<div style="font-size:13.5px;color:#e5edf7">确定删除沙盒 <b>{esc(rf)}</b>？<br><span style="color:#94a3b8;font-size:12px">VM 内所有数据将丢失，不可恢复。</span></div>', sanitize=False)
                                    with ui.row().classes("justify-end gap-2 w-full mt-3"):
                                        ui.button("取消", on_click=dlg.close).props("flat no-caps dense").classes("ghost-btn")
                                        async def do_del(rf=rf, d=dlg):
                                            res = await run.io_bound(tools.freestyle_action, rf, "delete")
                                            d.close()
                                            if res.get("ok"):
                                                logstore.add("沙盒", "INFO", f"Freestyle VM {rf} 已删除")
                                                ui.notify(f"已删除 {rf}", type="positive", position="bottom-right")
                                            else:
                                                ui.notify(f"删除失败：{res.get('error')}", type="negative", position="bottom-right")
                                            sbx_panel.refresh()
                                        ui.button("确认删除", icon="delete", on_click=do_del).props("unelevated no-caps dense").style("background:#7f1d1d;color:#fecaca")
                                dlg.open()
                            ui.button("删除", icon="delete_outline", on_click=ask_delete).props("flat no-caps dense").classes("ghost-btn")
                    with ui.element("div").classes("panel-body"):
                        stt = r.get("storage") if isinstance(r, dict) else None
                        spec = f'{r.get("cpu", "—")} vCPU · {memtxt} · {round(stt / 1024, 1)} GiB' if stt else "—"
                        cells = [
                            ("状态", esc(st or "—")),
                            ("规格", spec),
                            ("出口 IPv4", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(vm.get("egressIpv4") or "—")}</span>'),
                            ("创建时间", esc((vm.get("createdAt") or "—").replace("T", " ")[:19])),
                        ]
                        cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                        ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr))">{cells_html}</div>', sanitize=False)

        sbx_panel()

        # ---------------- create VM
        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">创建沙盒<span>Ubuntu 24.04 · 开放公网出入口 · 默认 4 vCPU / 8 GiB / 32 GiB</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    nm_in = ui.input("沙盒名称（slug，可留空自动生成）", placeholder="如 my-sandbox").props("outlined dark dense").classes("tool-sel")
                    async def do_create():
                        nm = (nm_in.value or "").strip()
                        ui.notify("正在创建沙盒…", position="bottom-right")
                        res = await run.io_bound(tools.freestyle_create, nm, nm)
                        if res.get("ok"):
                            vm = res.get("vm") or {}
                            logstore.add("沙盒", "INFO", f"创建 Freestyle 沙盒 {vm.get('slug') or vm.get('id')}")
                            ui.notify(f"已创建沙盒 {vm.get('slug') or vm.get('id')}", type="positive", position="bottom-right")
                            if vm.get("slug"):
                                sbx["ref"] = vm.get("slug")
                        else:
                            ui.notify(f"创建失败：{res.get('error')}", type="negative", position="bottom-right")
                        sbx_panel.refresh()
                    ui.button("创建沙盒", icon="add", on_click=do_create).props("unelevated no-caps dense").style("background:#166534;color:#dcfce7")

        # ---------------- exec command
        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">远程执行<span>在沙盒 VM 内执行 shell 命令 · 同步返回 stdout / stderr</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    ref_in = ui.input("目标 VM（slug 或 id）", value=sbx.get("ref") or "", placeholder="如 my-sandbox").props("outlined dark dense").classes("tool-sel-sm")
                    cmd_in = ui.input("命令", value=sbx.get("cmd") or "", placeholder="如 whoami / uname -a / ls -la / df -h").props("outlined dark dense").classes("tool-sel")
                    tm_sel = ui.select({10000: "10 秒", 30000: "30 秒", 60000: "60 秒", 180000: "3 分钟"}, value=30000, label="超时").props("outlined dark dense").classes("tool-sel-sm")

                    async def run_cmd():
                        ref = (ref_in.value or "").strip()
                        cmd = (cmd_in.value or "").strip()
                        sbx["ref"] = ref
                        sbx["cmd"] = cmd
                        if not ref or not cmd:
                            ui.notify("请填写目标 VM 与命令", type="warning", position="bottom-right")
                            return
                        sbx["out"] = {"pending": True}
                        sbx_out.refresh()
                        res = await run.io_bound(tools.freestyle_exec, ref, cmd, int(tm_sel.value or 30000))
                        sbx["out"] = res
                        sbx_out.refresh()
                        logstore.add("沙盒", "INFO", f"沙盒 {ref} 执行命令：{cmd[:80]}")
                    ui.button("执行", icon="play_arrow", on_click=run_cmd).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")

                @ui.refreshable
                def sbx_out():
                    out = sbx.get("out")
                    if not out:
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行结果会显示在这里。</div>', sanitize=False)
                        return
                    if out.get("pending"):
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行中…</div>', sanitize=False)
                        return
                    if not out.get("ok"):
                        ui.html(f'<pre class="tool-pre" style="color:#fca5a5">执行失败：{esc(out.get("error") or "")}</pre>', sanitize=False)
                        return
                    sc = out.get("statusCode")
                    o = out.get("stdout") or ""
                    e = out.get("stderr") or ""
                    head = f'<div class="tool-tip" style="margin:10px 0 0">退出码 {sc if sc is not None else "—"}</div>'
                    body_txt = (o if o else "") + (("\n[stderr]\n" + e) if e else "")
                    ui.html(head + f'<pre class="tool-pre">{esc(body_txt or "(无输出)")}</pre>', sanitize=False)
                sbx_out()

        # ==================================================== InstaBox 云沙盒 (REST v1)
        ibx = state.setdefault("ibx", {"out": None, "cmd": "", "ref": ""})
        ui.html('<div style="height:1px;background:#1c2a3f;margin:30px 0 18px"></div>', sanitize=False)

        @ui.refreshable
        def ib_panel():
            s = tools.instabox_status()
            if s.get("ok"):
                chip = (f'<span style="color:#5fe59b;font-size:12px">● API 已连接 · {s.get("total", 0)}/{s.get("limit", 1)} 台'
                        f'（运行 {s.get("running", 0)} · 暂停 {s.get("paused", 0)} · 停止 {s.get("stopped", 0)}）</span>')
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 连接失败：{esc(s.get("error") or "未知错误")}</span>'
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">📦 InstaBox 云沙盒<span>api.instabox.sh / v1 · 免费档 1 台 · Firecracker microVM · Debian 13</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        async def ib_refresh():
                            await run.io_bound(tools.instabox_status, True)
                            ib_panel.refresh()
                        ui.button("刷新", icon="refresh", on_click=ib_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 InstaBox 控制台", "https://dashboard.instabox.sh/machines", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                with ui.element("div").classes("panel-body"):
                    cells = [
                        ("API 端点", '<span style="font-family:ui-monospace,monospace;font-size:12px">https://api.instabox.sh/v1</span>'),
                        ("API Key", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("key_mask") or "")}</span>'),
                        ("账号", esc(s.get("account") or "ahsaalem520@foxmail.com")),
                        ("套餐", f'{esc(s.get("plan") or "FREE")} · 最多 {s.get("limit", 1)} 台'),
                    ]
                    cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">InstaBox 是带 root 与 Docker 的 Debian 13 微虚拟机（agent-browser 模板，预装桌面 / Chromium / Node / Python 等）。免费档仅 1 台：闲置 30 分钟自动暂停，单次最长运行 120 分钟起；禁止代理中继、挖矿、人工保活。</div>', sanitize=False)

            machines = s.get("machines") or []
            if s.get("ok") and not machines:
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-body"):
                        ui.html('<div class="tool-tip" style="margin:0">还没有 InstaBox 沙盒。可到控制台创建，免费档每月 0 元。</div>', sanitize=False)
            for vm in machines:
                mid = vm.get("id")
                st = vm.get("state")
                mem = vm.get("memMiB")
                memtxt = f'{round(mem / 1024, 1)} GiB' if isinstance(mem, (int, float)) and mem else "—"
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-head"):
                        ui.html(f'<div class="ttl">📦 {esc(vm.get("name") or mid or "")}<span>{esc(mid or "")} · 模板 {esc(vm.get("template") or "—")} · ready={esc(str(vm.get("ready")))}</span></div>{_state_chip(st)}', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2"):
                            if st == "running":
                                async def do_ib_suspend(mid=mid):
                                    res = await run.io_bound(tools.instabox_action, mid, "suspend")
                                    if res.get("ok"):
                                        logstore.add("沙盒", "INFO", f"InstaBox {mid} 已暂停")
                                        ui.notify("已提交暂停", type="positive", position="bottom-right")
                                    else:
                                        ui.notify(f"暂停失败：{res.get('error')}", type="negative", position="bottom-right")
                                    ui.timer(2.5, ib_panel.refresh, once=True)
                                    ib_panel.refresh()
                                ui.button("暂停", icon="pause", on_click=do_ib_suspend).props("flat no-caps dense").classes("ghost-btn")
                            elif st in ("stopped", "suspended", "error"):
                                async def do_ib_start(mid=mid, act=("resume" if st == "suspended" else "start")):
                                    res = await run.io_bound(tools.instabox_action, mid, act)
                                    if res.get("ok"):
                                        logstore.add("沙盒", "INFO", f"InstaBox {mid} 已提交 {act}")
                                        ui.notify("已提交启动", type="positive", position="bottom-right")
                                    else:
                                        ui.notify(f"启动失败：{res.get('error')}", type="negative", position="bottom-right")
                                    ui.timer(3, ib_panel.refresh, once=True)
                                    ib_panel.refresh()
                                ui.button("启动", icon="play_arrow", on_click=do_ib_start).props("flat no-caps dense").classes("ghost-btn")
                            def ask_ib_delete(mid=mid, nm=vm.get("name") or mid):
                                with ui.dialog() as dlg, ui.card().style("background:#0d1522;border:1px solid #22314a;min-width:320px"):
                                    ui.html(f'<div style="font-size:13.5px;color:#e5edf7">确定删除 InstaBox 沙盒 <b>{esc(nm)}</b>？<br><span style="color:#94a3b8;font-size:12px">系统盘与 /data 数据将全部删除，不可恢复。</span></div>', sanitize=False)
                                    with ui.row().classes("justify-end gap-2 w-full mt-3"):
                                        ui.button("取消", on_click=dlg.close).props("flat no-caps dense").classes("ghost-btn")
                                        async def do_ib_del(mid=mid, d=dlg):
                                            res = await run.io_bound(tools.instabox_action, mid, "delete")
                                            d.close()
                                            if res.get("ok"):
                                                logstore.add("沙盒", "INFO", f"InstaBox {mid} 已删除")
                                                ui.notify("已删除", type="positive", position="bottom-right")
                                            else:
                                                ui.notify(f"删除失败：{res.get('error')}", type="negative", position="bottom-right")
                                            ui.timer(2.5, ib_panel.refresh, once=True)
                                            ib_panel.refresh()
                                        ui.button("确认删除", icon="delete", on_click=do_ib_del).props("unelevated no-caps dense").style("background:#7f1d1d;color:#fecaca")
                                dlg.open()
                            ui.button("删除", icon="delete_outline", on_click=ask_ib_delete).props("flat no-caps dense").classes("ghost-btn")
                    with ui.element("div").classes("panel-body"):
                        disk = vm.get("diskGiB") or 0
                        root = vm.get("rootDiskGiB") or 0
                        spec = f'{vm.get("vcpus", "—")} vCPU · {memtxt} · {root} GiB 根盘 + {disk} GiB 数据盘'
                        auto = vm.get("autoSuspendAfterSeconds")
                        auto_txt = f'{round(auto / 60)} 分钟闲置自动暂停' if auto else "关闭"
                        cells = [
                            ("状态", esc(st or "—") + (f' → {esc(vm.get("desiredState") or "")}' if vm.get("desiredState") and vm.get("desiredState") != st else "")),
                            ("规格", spec),
                            ("运行上限", f'{vm.get("maxRunMinutes") or "—"} 分钟 / 次'),
                            ("自动暂停", auto_txt),
                            ("guest 用户", esc(vm.get("guestUser") or "user") + "（root 可用 sudo）"),
                            ("创建时间", esc((vm.get("createdAt") or "—").replace("T", " ")[:19])),
                        ]
                        cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                        link = f'https://dashboard.instabox.sh/machines?open={esc(mid or "")}'
                        ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr))">{cells_html}</div>'
                                f'<div style="margin-top:10px"><a href="{link}" target="_blank" rel="noopener" style="font-size:12px;color:#60a5fa">在 InstaBox 控制台打开桌面 / 终端 ↗</a></div>', sanitize=False)

        ib_panel()

        # ---- InstaBox 新建沙盒（POST /v1/machines）
        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">新建 InstaBox 沙盒<span>调用 POST /v1/machines · 默认 4 vCPU / 8 GiB / 20 GiB 数据盘 · agent-browser 模板</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    ib_new_name = ui.input("沙盒名称", placeholder="如 solare-2（小写字母、数字、-）", value="").props("outlined dark dense").classes("tool-sel-sm")

                    async def do_ib_create():
                        nm = (ib_new_name.value or "").strip()
                        if not nm:
                            ui.notify("请填写沙盒名称", type="warning", position="bottom-right")
                            return
                        ui.notify("正在创建 InstaBox 沙盒…", position="bottom-right")
                        res = await run.io_bound(tools.instabox_create, nm)
                        if res.get("ok"):
                            m = res.get("machine") or {}
                            logstore.add("沙盒", "INFO", f"创建 InstaBox 沙盒 {m.get('name') or nm}（{m.get('id')}）")
                            ui.notify(f"已创建：{m.get('id')}，几秒后变为 running", type="positive", position="bottom-right")
                            ui.timer(4, ib_panel.refresh, once=True)
                            ib_panel.refresh()
                        else:
                            ui.notify(f"创建失败：{res.get('error')}", type="negative", position="bottom-right", timeout=6000)
                    ui.button("创建沙盒", icon="add", on_click=do_ib_create).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")
                ui.html('<div class="tool-tip" style="margin-top:8px">免费档最多 1 台；已有 1 台时再创建会被 InstaBox 拒绝（先删除旧沙盒）。创建完成后可直接在下方「远程执行」或左侧「Web 终端」里操作，无需去官网。</div>', sanitize=False)

        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">InstaBox 远程执行<span>在 InstaBox 沙盒内执行 shell 命令 · 同步返回 stdout / stderr</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    ib_ref_in = ui.input("目标沙盒（ID）", value=ibx.get("ref") or "", placeholder="m_xxxxxxxx").props("outlined dark dense").classes("tool-sel-sm")
                    ib_cmd_in = ui.input("命令", value=ibx.get("cmd") or "", placeholder="如 whoami / uname -a / df -h / cat /etc/os-release").props("outlined dark dense").classes("tool-sel")
                    ib_tm_sel = ui.select({10: "10 秒", 30: "30 秒", 60: "60 秒", 180: "3 分钟", 600: "10 分钟"}, value=60, label="超时").props("outlined dark dense").classes("tool-sel-sm")

                    async def run_ib_cmd():
                        mid = (ib_ref_in.value or "").strip()
                        cmd = (ib_cmd_in.value or "").strip()
                        ibx["ref"] = mid
                        ibx["cmd"] = cmd
                        if not mid or not cmd:
                            ui.notify("请填写目标沙盒与命令", type="warning", position="bottom-right")
                            return
                        ibx["out"] = {"pending": True}
                        ib_out.refresh()
                        res = await run.io_bound(tools.instabox_exec, mid, cmd, int(ib_tm_sel.value or 60))
                        ibx["out"] = res
                        ib_out.refresh()
                        logstore.add("沙盒", "INFO", f"InstaBox {mid} 执行命令：{cmd[:80]}")
                    ui.button("执行", icon="play_arrow", on_click=run_ib_cmd).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")

                @ui.refreshable
                def ib_out():
                    out = ibx.get("out")
                    if not out:
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行结果会显示在这里。</div>', sanitize=False)
                        return
                    if out.get("pending"):
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行中…</div>', sanitize=False)
                        return
                    if not out.get("ok"):
                        ui.html(f'<pre class="tool-pre" style="color:#fca5a5">执行失败：{esc(out.get("error") or "")}</pre>', sanitize=False)
                        return
                    sc = out.get("statusCode")
                    o = out.get("stdout") or ""
                    e = out.get("stderr") or ""
                    head = f'<div class="tool-tip" style="margin:10px 0 0">退出码 {sc if sc is not None else "—"}{" · 已超时" if out.get("timedOut") else ""}</div>'
                    body_txt = (o if o else "") + (("\n[stderr]\n" + e) if e else "")
                    ui.html(head + f'<pre class="tool-pre">{esc(body_txt or "(无输出)")}</pre>', sanitize=False)
                ib_out()

        # ==================================================== boxes.dev（dvb CLI，装在容器 ~/.devbox）
        ui.html('<div style="height:1px;background:#1c2a3f;margin:30px 0 18px"></div>', sanitize=False)

        @ui.refreshable
        def bxd_panel():
            s = tools.boxes_status()
            if s.get("ok"):
                chip = (f'<span style="color:#5fe59b;font-size:12px">● 已登录 · {esc(s.get("who") or "")}'
                        f' · {s.get("count", 0)} 台</span>')
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 不可用：{esc(s.get("error") or "未知错误")}</span>'
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">🧱 boxes.dev 云开发机<span>dvb CLI · 装在容器 ~/.devbox（不依赖 103）· Trial 20 box-hours</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        async def bxd_refresh():
                            await run.io_bound(tools.boxes_status, True)
                            bxd_panel.refresh()
                        ui.button("刷新", icon="refresh", on_click=bxd_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 boxes.dev 控制台", "https://boxes.dev/app", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                with ui.element("div").classes("panel-body"):
                    cells = [
                        ("账号", esc(s.get("who") or s.get("email") or "—")),
                        ("CLI", esc((s.get("cli_ver") or "dvb —") + (" · " + s.get("node_ver", "") if s.get("node_ver") else ""))),
                        ("登录", esc(s.get("login") or "—") + "（本地服务：" + esc(s.get("service") or "—") + "）"),
                        ("套餐", esc(s.get("plan") or "—")),
                    ]
                    cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">CLI 直接安装在 Solare 容器 <code>~/.devbox/standalone/1.0.1151-linux-x64</code>（自带 Node 22.23.5），入口 <code>~/bin/dvb</code>；容器重启后仍在。创建机器需在 Git 仓库目录里执行 <code>dvb agent-init --login-code &lt;控制台登录码&gt;</code> 生成并审批 plan 后由 <code>dvb agent-init start</code> / <code>run</code> 拉起 Template box（按 4 vCPU / 8 GiB 消耗 Trial 小时数）。</div>', sanitize=False)
            if s.get("ok") and not (s.get("boxes") or []):
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-body"):
                        ui.html('<div class="tool-tip" style="margin:0">还没有 boxes.dev 机器（Trial 20 box-hours，未使用不计时）。到 https://boxes.dev/app 获取一次性登录码后，在容器某个 Git 仓库里跑 <code>dvb agent-init --login-code …</code> 即可创建。</div>', sanitize=False)
            for b in (s.get("boxes") or []):
                nm = b.get("name") or b.get("id") or ""
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-body"):
                        ui.html(f'<div class="tool-tip" style="margin:0">🧱 {esc(str(nm))} · {esc(str(b.get("status") or b.get("state") or ""))}</div>', sanitize=False)

        bxd_panel()

        # ==================================================== Simular Box 沙盒（MCP HTTP · shell，不经过 AI）
        ui.html('<div style="height:1px;background:#1c2a3f;margin:30px 0 18px"></div>', sanitize=False)
        smx = state.setdefault("smx", {"out": None, "cmd": "", "ref": "main"})

        @ui.refreshable
        def sm_panel():
            s = tools.simular_status()
            if s.get("ok"):
                cr = s.get("credits")
                chip = (f'<span style="color:#5fe59b;font-size:12px">● 已连接 · {len(s.get("boxes") or [])} 台'
                        f' · 余额 {esc(str(cr if cr is not None else "—"))} credits</span>')
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 不可用：{esc(s.get("error") or "未知错误")}</span>'
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">🟣 Simular Box 沙盒<span>mcp.box.simular.ai · 直接调用 shell / wake / hibernate，不经过 AI Agent</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        async def sm_refresh():
                            await run.io_bound(tools.simular_status, True)
                            sm_panel.refresh()
                        ui.button("刷新", icon="refresh", on_click=sm_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Simular Box 控制台", "https://box.simular.ai/box", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                with ui.element("div").classes("panel-body"):
                    cells = [
                        ("MCP 端点", '<span style="font-family:ui-monospace,monospace;font-size:12px">mcp.box.simular.ai/mcp</span>'),
                        ("Token", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("token_mask") or "—")}</span>'),
                        ("套餐", esc(s.get("plan") or "—")),
                        ("余额", esc(str(s.get("credits") if s.get("credits") is not None else "—")) + " credits"),
                    ]
                    cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">Simular Box 是云端持久化电脑（默认 sbxdesk 桌面镜像），按 credits 计费；余额 ≤ 0 时唤醒/执行会被网关拒绝。命令行访问：<code>ssh ssh.box.simular.ai</code>（密钥 <code>~/.ssh/id_simular_ed25519</code>，已加入 All boxes）。</div>', sanitize=False)
            for b in (s.get("boxes") or []):
                bnm = b.get("name") or b.get("id") or ""
                st = b.get("state") or ""
                col = "#5fe59b" if st == "running" else ("#fbbf24" if st in ("waking", "starting") else "#94a3b8")
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-head"):
                        ui.html(f'<div class="ttl">🟣 {esc(bnm)}<span>{esc(b.get("id") or "")} · 镜像 {esc(b.get("image") or "—")} · ' 
                                f'<span style="color:{col}">● {esc(st or "—")}</span></span></div>', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2"):
                            async def do_sm_wake(box=bnm):
                                ui.notify(f"正在唤醒 {box}…", position="bottom-right")
                                res = await run.io_bound(tools.simular_wake, box)
                                if res.get("ok"):
                                    logstore.add("沙盒", "INFO", f"Simular Box {box} 已唤醒")
                                    ui.notify("已唤醒", type="positive", position="bottom-right")
                                else:
                                    ui.notify(f"唤醒失败：{res.get('error')}", type="negative", position="bottom-right", timeout=7000)
                                sm_panel.refresh()
                            async def do_sm_hib(box=bnm):
                                res = await run.io_bound(tools.simular_hibernate, box)
                                if res.get("ok"):
                                    logstore.add("沙盒", "INFO", f"Simular Box {box} 已休眠")
                                    ui.notify("已休眠", type="positive", position="bottom-right")
                                else:
                                    ui.notify(f"休眠失败：{res.get('error')}", type="negative", position="bottom-right")
                                ui.timer(2, sm_panel.refresh, once=True)
                            ui.button("唤醒", icon="play_arrow", on_click=do_sm_wake).props("flat no-caps dense").classes("ghost-btn")
                            ui.button("休眠", icon="pause", on_click=do_sm_hib).props("flat no-caps dense").classes("ghost-btn")
                    with ui.element("div").classes("panel-body"):
                        ui.html(f'<div style="font-size:12px;color:#8aa0b8">命令可在下方远程执行或左侧「Web 终端」选 <b>{esc(bnm)} · Simular Box 沙盒</b>；桌面预览：'
                                f'<a href="{esc(b.get("view_url") or "")}" target="_blank" rel="noopener" style="color:#60a5fa">{esc(b.get("view_url") or "")}</a></div>', sanitize=False)

        sm_panel()

        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">Simular Box 远程执行<span>调用 MCP shell 工具 · 自动唤醒 · 直接返回 stdout</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    sm_ref_in = ui.input("目标方框", value=smx.get("ref") or "main", placeholder="main").props("outlined dark dense").classes("tool-sel-sm")
                    sm_cmd_in = ui.input("命令", value=smx.get("cmd") or "", placeholder="如 whoami / uname -a / ls -la / df -h").props("outlined dark dense").classes("tool-sel")
                    sm_tm_sel = ui.select({30: "30 秒", 60: "60 秒", 120: "2 分钟", 300: "5 分钟"}, value=60, label="超时").props("outlined dark dense").classes("tool-sel-sm")

                    async def run_sm_cmd():
                        bx = (sm_ref_in.value or "").strip() or "main"
                        cmd = (sm_cmd_in.value or "").strip()
                        smx["ref"] = bx; smx["cmd"] = cmd
                        if not cmd:
                            ui.notify("请填写命令", type="warning", position="bottom-right")
                            return
                        smx["out"] = {"pending": True}
                        sm_out.refresh()
                        res = await run.io_bound(tools.simular_shell, bx, cmd, int(sm_tm_sel.value or 60))
                        smx["out"] = res
                        sm_out.refresh()
                        logstore.add("沙盒", "INFO", f"Simular Box {bx} 执行命令：{cmd[:80]}")
                    ui.button("执行", icon="play_arrow", on_click=run_sm_cmd).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")

                @ui.refreshable
                def sm_out():
                    out = smx.get("out")
                    if not out:
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行结果会显示在这里。</div>', sanitize=False)
                        return
                    if out.get("pending"):
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行中…</div>', sanitize=False)
                        return
                    if not out.get("ok"):
                        ui.html(f'<pre class="tool-pre" style="color:#fca5a5">执行失败：{esc(out.get("error") or "")}</pre>', sanitize=False)
                        return
                    o = out.get("output") or ""
                    e = out.get("stderr") or ""
                    head = f'<div class="tool-tip" style="margin:10px 0 0">退出码 {out.get("rc") if out.get("rc") is not None else "—"}</div>'
                    body_txt = (o if o else "") + (("\n[stderr]\n" + e) if e else "")
                    ui.html(head + f'<pre class="tool-pre">{esc(body_txt or "(无输出)")}</pre>', sanitize=False)
                sm_out()

        # ==================================================== Cloady 云应用（REST API · colday1 / colday2）
        ui.html('<div style="height:1px;background:#1c2a3f;margin:30px 0 18px"></div>', sanitize=False)
        cly = state.setdefault("cly", {"out": None, "logs": None})

        @ui.refreshable
        def cl_panel():
            s = tools.cloady_status()
            accs = s.get("accounts") or []
            n_apps = sum(len(a.get("apps") or []) for a in accs)
            if s.get("ok"):
                chip = f'<span style="color:#5fe59b;font-size:12px">● API 正常 · {len(accs)} 个账号 · 共 {n_apps} 个应用</span>'
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 不可用：{esc(s.get("error") or "未知错误")}</span>'
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">🟢 Cloady 云应用<span>cloady.com REST API · colday1 / colday2 · 启动 / 停止 / 重启 / 日志 / 容器内执行</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        async def cl_refresh():
                            await run.io_bound(tools.cloady_status, True)
                            cl_panel.refresh()
                        ui.button("刷新", icon="refresh", on_click=cl_refresh).props("flat no-caps dense").classes("ghost-btn")
                        ui.link("打开 Cloady 控制台", "https://cloady.com", new_tab=True).style("font-size:12.5px;color:#60a5fa;margin-left:8px")
                with ui.element("div").classes("panel-body"):
                    rows = []
                    for a in accs:
                        st = "已接入" if a.get("ok") else ("错误：" + (a.get("error") or "未知"))
                        rows.append(
                            f'<div class="borg-cell">'
                            f'<div class="bl">{esc(a.get("acc") or "")} · {esc(a.get("label") or "")}</div>'
                            f'<div class="bv"><code style="font-size:11.5px">{esc(a.get("token_mask") or "")}</code> · {esc(st)} · 工作区 {len(a.get("workspaces") or [])} · 应用 {len(a.get("apps") or [])}</div></div>')
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(280px,1fr))">{"".join(rows)}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">Cloady 是容器 PaaS：应用默认按需起停，点「启动」拉起，「停止」暂停，「重启」重新拉取代码并滚动 Pod（redeploy）。令牌存于容器 <code>~/.env</code>（CLOADY_TOKEN_COLDAY1 / CLOADY_TOKEN_COLDAY2），面板直接调用 <code>https://cloady.com/api</code>（不依赖 103）。</div>', sanitize=False)
            if not any((a.get("apps") or []) for a in accs):
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-body"):
                        ui.html('<div class="tool-tip" style="margin:0">两个账号下当前都没有应用。可在 Cloady 控制台新建，或通过 API 部署。</div>', sanitize=False)
            for a in accs:
                if not a.get("ok"):
                    continue
                for ws_obj in (a.get("workspaces") or []):
                    for svc in (ws_obj.get("services") or []):
                        acc = a.get("acc") or ""
                        ws = ws_obj.get("slug") or ""
                        app = svc.get("slug") or ""
                        env = svc.get("env") or "production"
                        region = svc.get("region") or ""
                        st = svc.get("status") or "—"
                        st_color = "#5fe59b" if st == "running" else ("#fca5a5" if st in ("stopped", "failed", "error") else "#facc15")
                        eps = svc.get("endpoints") or []
                        ep_html = " · ".join(
                            f'<a href="{esc(e.get("url") or "")}" target="_blank" rel="noopener" style="color:#60a5fa">{esc(e.get("url") or "")}</a>'
                            for e in eps if e.get("url"))
                        subs = svc.get("sub_services") or []
                        sub_html = "、".join(esc((x.get("name") or "") + ":" + (x.get("status") or "")) for x in subs)
                        lim = svc.get("limits") or {}
                        svc_name = (subs[0].get("name") if subs else "") or app
                        key_app = f"{acc}/{ws}/{app}"
                        with ui.element("div").classes("panel").style("margin-top:14px"):
                            with ui.element("div").classes("panel-head"):
                                ui.html(f'<div class="ttl">🟢 {esc(app)}<span>{esc(acc)} / {esc(ws)} · {esc(env)} · {esc(region or "—")} · 子服务 {sub_html or "—"} · {esc(str(lim.get("cpu", "?")))} vCPU / {esc(str(lim.get("memory", "?")))} GiB / {esc(str(lim.get("storage", "?")))} GiB</span></div>'
                                        f'<span style="color:{st_color};font-size:12px">● {esc(st)} · 运行 {esc(svc.get("uptime") or "—")}</span>', sanitize=False)
                                with ui.element("div").classes("flex items-center gap-2"):
                                    def make_cl_op(acc=acc, ws=ws, app=app, env=env, region=region, action="start"):
                                        async def go():
                                            r = await run.io_bound(tools.cloady_op, acc, ws, app, action, env, region)
                                            if r.get("ok"):
                                                logstore.add("沙盒", "INFO", f"Cloady {acc}/{ws}/{app} {action} → {r.get('status')}")
                                                ui.notify(f"{app} {action} 已提交（{r.get('status')}）", type="positive", position="bottom-right")
                                            else:
                                                ui.notify(f"{action} 失败：{r.get('error')}", type="negative", position="bottom-right")
                                            cl_panel.refresh()
                                        return go
                                    ui.button("启动", icon="play_arrow", on_click=make_cl_op(action="start")).props("flat no-caps dense").classes("ghost-btn")
                                    ui.button("停止", icon="stop", on_click=make_cl_op(action="stop")).props("flat no-caps dense").classes("ghost-btn")
                                    ui.button("重启", icon="restart_alt", on_click=make_cl_op(action="restart")).props("flat no-caps dense").classes("ghost-btn")

                                    def make_cl_logs(acc=acc, ws=ws, app=app, env=env, region=region, svc_name=svc_name, key_app=key_app):
                                        async def go():
                                            r = await run.io_bound(tools.cloady_logs, acc, ws, app, svc_name, env, region)
                                            cly["logs"] = {"key": key_app, "svc": svc_name, "res": r}
                                            cl_panel.refresh()
                                        return go
                                    ui.button("日志", icon="article", on_click=make_cl_logs()).props("flat no-caps dense").classes("ghost-btn")
                            with ui.element("div").classes("panel-body"):
                                endpoints_n = len([e for e in eps if e.get("url")])
                                cells = [
                                    ("工作区", esc(ws_obj.get("name") or ws) + "（" + esc(ws) + "）· " + esc(ws_obj.get("plan") or "—")),
                                    ("令牌", esc(a.get("acc") or "") + " · <code>" + esc(a.get("token_mask") or "") + "</code>"),
                                    ("部署来源", esc(str((svc.get("source") or {}).get("type") or "—")) + " · " + esc(str((svc.get("source") or {}).get("name") or (svc.get("source") or {}).get("repoUrl") or "—"))),
                                    ("入口", f"{endpoints_n} 个"),
                                ]
                                cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                                ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr))">{cells_html}</div>', sanitize=False)
                                if ep_html:
                                    ui.html(f'<div class="tool-tip" style="margin-top:8px">入口：{ep_html}</div>', sanitize=False)
                                if svc.get("blocked"):
                                    ui.html(f'<div class="tool-tip" style="margin-top:6px;color:#fca5a5">阻塞：{esc(str(svc.get("blocked")))}</div>', sanitize=False)
                                lg = cly.get("logs") or {}
                                if lg.get("key") == key_app:
                                    r = lg.get("res") or {}
                                    if r.get("ok"):
                                        txt = r.get("logs") or "(无日志)"
                                        ui.html(f'<div class="tool-tip" style="margin-top:8px">日志 · 容器 {esc(r.get("container") or "")} · 状态 {esc(r.get("state") or "")}（显示最后 200 行）</div><pre class="tool-pre">{esc(txt)}</pre>', sanitize=False)
                                    else:
                                        ui.html(f'<pre class="tool-pre" style="color:#fca5a5;margin-top:8px">读取日志失败：{esc(r.get("error") or "")}</pre>', sanitize=False)

        cl_panel()

        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">Cloady 应用远程执行<span>POST /api/workspaces/{ws}/apps/{app}/exec · 在运行中的容器内执行命令（无需 SSH，组件=子服务名）</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                s0 = tools.cloady_status()
                opts = {}
                for a in s0.get("accounts") or []:
                    if not a.get("ok"):
                        continue
                    for ap in a.get("apps") or []:
                        subs = ap.get("sub_services") or [{"name": ap.get("slug") or "app"}]
                        for x in subs:
                            k = "|".join([a.get("acc") or "", ap.get("ws") or "", ap.get("slug") or "",
                                          ap.get("env") or "production", ap.get("region") or "", x.get("name") or ap.get("slug") or "app"])
                            opts[k] = f'{a.get("acc")} / {ap.get("ws")} / {ap.get("slug")} · {x.get("name") or ap.get("slug")} · {ap.get("status") or ""}'
                if not opts:
                    opts = {"": "（暂无 Cloady 应用）"}
                with ui.element("div").classes("tool-row"):
                    cl_tgt = ui.select(opts, value=next(iter(opts.keys())), label="目标应用 / 组件").props("outlined dark dense").classes("tool-sel")
                    cl_cmd = ui.input("命令", placeholder="如 ls -la / df -h / env / cat /etc/os-release").props("outlined dark dense").classes("tool-sel")

                    async def run_cl_cmd():
                        k = cl_tgt.value or ""
                        cmd = (cl_cmd.value or "").strip()
                        if not k or not cmd:
                            ui.notify("请选择目标并填写命令", type="warning", position="bottom-right")
                            return
                        acc, ws, app, env, region, comp = (k.split("|") + ["", "", "", "", "", ""])[:6]
                        cly["out"] = {"pending": True}
                        cl_out.refresh()
                        r = await run.io_bound(tools.cloady_exec, acc, ws, app, comp, cmd, 30, env, region)
                        cly["out"] = r
                        cl_out.refresh()
                        logstore.add("沙盒", "INFO", f"Cloady exec {acc}/{ws}/{app}#{comp}：{cmd[:80]}")
                    ui.button("执行", icon="play_arrow", on_click=run_cl_cmd).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")

                @ui.refreshable
                def cl_out():
                    out = cly.get("out")
                    if not out:
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行结果会显示在这里（容器未运行时先点上方应用卡片的「启动」）。</div>', sanitize=False)
                        return
                    if out.get("pending"):
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行中…</div>', sanitize=False)
                        return
                    if not out.get("ok"):
                        ui.html(f'<pre class="tool-pre" style="color:#fca5a5">执行失败：{esc(out.get("error") or "")}</pre>', sanitize=False)
                        return
                    o = out.get("output") or ""
                    e = out.get("stderr") or ""
                    flags = []
                    if out.get("timed_out"):
                        flags.append("超时")
                    if out.get("truncated"):
                        flags.append("输出已截断")
                    head = f'<div class="tool-tip" style="margin:10px 0 0">退出码 {out.get("rc") if out.get("rc") is not None else "—"}' + (" · " + " / ".join(flags) if flags else "") + '</div>'
                    body_txt = (o if o else "") + (("\n[stderr]\n" + e) if e else "")
                    ui.html(head + f'<pre class="tool-pre">{esc(body_txt or "(无输出)")}</pre>', sanitize=False)
                cl_out()

        # ==================================================== Modal 无服务器沙盒（SDK · 容器 pylib）
        ui.html('<div style="height:1px;background:#1c2a3f;margin:30px 0 18px"></div>', sanitize=False)
        mdx = state.setdefault("mdx", {"out": None, "cmd": "", "ref": ""})

        @ui.refreshable
        def md_panel():
            s = tools.modal_status()
            sbs = tools.modal_sandboxes()
            if s.get("ok"):
                chip = (f'<span style="color:#5fe59b;font-size:12px">● Token 有效 · 存活沙盒 {len(sbs.get("sandboxes") or [])} 个'
                        f' · 环境 {len(s.get("envs") or [])}</span>')
            else:
                chip = f'<span style="color:#fca5a5;font-size:12px">● 连接失败：{esc(s.get("error") or "未知错误")}</span>'
            with ui.element("div").classes("panel"):
                with ui.element("div").classes("panel-head"):
                    ui.html(f'<div class="ttl">☁️ Modal 沙盒 / GPU<span>modal.com · SDK {esc(s.get("sdk") or "modal")} · app {esc(s.get("app") or "")} · 区域 ap（孟买）</span></div>{chip}', sanitize=False)
                    with ui.element("div").classes("flex items-center gap-2"):
                        async def md_refresh():
                            await run.io_bound(tools.modal_status, True)
                            await run.io_bound(tools.modal_sandboxes, True)
                            md_panel.refresh()
                        ui.button("刷新", icon="refresh", on_click=md_refresh).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("panel-body"):
                    cells = [
                        ("工作区", esc(s.get("workspace") or "ahsaalem520")),
                        ("Token", f'<span style="font-family:ui-monospace,monospace;font-size:12px">{esc(s.get("token_mask") or "")}</span>'),
                        ("套餐", esc(s.get("plan") or "Starter") + " · " + esc(s.get("free") or "")),
                        ("区域", esc(s.get("region") or "ap")),
                    ]
                    cells_html = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in cells)
                    ui.html(f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(180px,1fr))">{cells_html}</div>', sanitize=False)
                    ui.html('<div class="tool-tip" style="margin-top:8px">Modal 沙盒由 SDK 在面板里直接创建 / 执行 / 销毁，按秒计费（Starter 每月 $1 免费额度）。沙盒默认跑 <code>sleep</code> 保活，到期自动结束；不用时请点「终止」。</div>', sanitize=False)
            for sb in (sbs.get("sandboxes") or []):
                sid = sb.get("id") or ""
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-head"):
                        ui.html(f'<div class="ttl">☁️ {esc(sid)}<span>app {esc(sb.get("app_id") or "—")} · task {esc(sb.get("task_id") or "—")}</span></div>'
                                f'<span style="color:#5fe59b;font-size:12px">● 运行中</span>', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2"):
                            def use_md(sid=sid):
                                mdx["ref"] = sid
                                md_ref_in.value = sid
                                ui.notify("已填入下方远程执行目标", position="bottom-right")
                            ui.button("用于执行", icon="terminal", on_click=use_md).props("flat no-caps dense").classes("ghost-btn")

                            async def do_md_term(sid=sid):
                                res = await run.io_bound(tools.modal_terminate, sid)
                                if res.get("ok"):
                                    logstore.add("沙盒", "INFO", f"Modal 沙盒 {sid} 已终止")
                                    ui.notify("已终止", type="positive", position="bottom-right")
                                else:
                                    ui.notify(f"终止失败：{res.get('error')}", type="negative", position="bottom-right")
                                md_panel.refresh()
                            ui.button("终止", icon="stop_circle", on_click=do_md_term).props("flat no-caps dense").classes("ghost-btn")
            if sbs.get("ok") and not (sbs.get("sandboxes") or []):
                with ui.element("div").classes("panel").style("margin-top:14px"):
                    with ui.element("div").classes("panel-body"):
                        ui.html('<div class="tool-tip" style="margin:0">当前没有存活的 Modal 沙盒。在下方新建一个即可在面板内执行命令。</div>', sanitize=False)

            with ui.element("div").classes("panel").style("margin-top:14px"):
                with ui.element("div").classes("panel-head"):
                    ui.html('<div class="ttl">新建 Modal 沙盒<span>SDK Sandbox.create · Debian 13 gVisor · 1 CPU / 512 MiB 起 · 默认 30 分钟自动结束</span></div>', sanitize=False)
                with ui.element("div").classes("panel-body"):
                    with ui.element("div").classes("tool-row"):
                        md_name_in = ui.input("名称（可选）", placeholder="如 solare-2", value="").props("outlined dark dense").classes("tool-sel-sm")
                        md_ttl_sel = ui.select({5: "5 分钟", 15: "15 分钟", 30: "30 分钟", 60: "60 分钟"}, value=30, label="存活时间").props("outlined dark dense").classes("tool-sel-sm")
                        md_cpu_sel = ui.select({0.5: "0.5 CPU", 1: "1 CPU", 2: "2 CPU"}, value=1, label="CPU").props("outlined dark dense").classes("tool-sel-sm")
                        md_mem_sel = ui.select({512: "512 MiB", 1024: "1 GiB", 2048: "2 GiB"}, value=512, label="内存").props("outlined dark dense").classes("tool-sel-sm")

                        async def do_md_create():
                            mins = int(md_ttl_sel.value or 30)
                            ui.notify("正在创建 Modal 沙盒…", position="bottom-right")
                            res = await run.io_bound(tools.modal_create, (md_name_in.value or "").strip(),
                                                     mins * 60, float(md_cpu_sel.value or 1), int(md_mem_sel.value or 512))
                            if res.get("ok"):
                                logstore.add("沙盒", "INFO", f"创建 Modal 沙盒 {res.get('id')}（{mins} 分钟）")
                                ui.notify(f"已创建 {res.get('id')}", type="positive", position="bottom-right")
                                mdx["ref"] = res.get("id") or ""
                                ui.timer(0.3, md_panel.refresh, once=True)
                            else:
                                ui.notify(f"创建失败：{res.get('error')}", type="negative", position="bottom-right", timeout=6000)
                        ui.button("创建沙盒", icon="add", on_click=do_md_create).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")

        md_panel()

        with ui.element("div").classes("panel").style("margin-top:16px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">Modal 远程执行<span>SDK Sandbox.from_id → exec，同步返回 stdout / stderr</span></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("tool-row"):
                    md_ref_in = ui.input("目标沙盒（ID）", value=mdx.get("ref") or "", placeholder="sb-xxxxxxxx").props("outlined dark dense").classes("tool-sel-sm")
                    md_cmd_in = ui.input("命令", value=mdx.get("cmd") or "", placeholder="如 uname -a / cat /etc/os-release / nproc").props("outlined dark dense").classes("tool-sel")

                    async def run_md_cmd():
                        sid = (md_ref_in.value or "").strip()
                        cmd = (md_cmd_in.value or "").strip()
                        mdx["ref"] = sid
                        mdx["cmd"] = cmd
                        if not sid or not cmd:
                            ui.notify("请填写目标沙盒与命令", type="warning", position="bottom-right")
                            return
                        mdx["out"] = {"pending": True}
                        md_out.refresh()
                        res = await run.io_bound(tools.modal_exec, sid, cmd, 45)
                        mdx["out"] = res
                        md_out.refresh()
                        logstore.add("沙盒", "INFO", f"Modal {sid} 执行命令：{cmd[:80]}")
                    ui.button("执行", icon="play_arrow", on_click=run_md_cmd).props("unelevated no-caps dense").style("background:#1d4ed8;color:#e0ecff")

                @ui.refreshable
                def md_out():
                    out = mdx.get("out")
                    if not out:
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行结果会显示在这里。</div>', sanitize=False)
                        return
                    if out.get("pending"):
                        ui.html('<div class="tool-tip" style="margin:10px 0 0">执行中…</div>', sanitize=False)
                        return
                    if not out.get("ok"):
                        ui.html(f'<pre class="tool-pre" style="color:#fca5a5">执行失败：{esc(out.get("error") or "")}</pre>', sanitize=False)
                        return
                    sc = out.get("statusCode")
                    o = out.get("stdout") or ""
                    e = out.get("stderr") or ""
                    head = f'<div class="tool-tip" style="margin:10px 0 0">退出码 {sc if sc is not None else "—"}</div>'
                    body_txt = (o if o else "") + (("\n[stderr]\n" + e) if e else "")
                    ui.html(head + f'<pre class="tool-pre">{esc(body_txt or "(无输出)")}</pre>', sanitize=False)
                md_out()

    def render_services():
        cards = "".join(
            f'<a class="svc-card" href="{esc(x["url"])}" target="_blank" rel="noopener">'
            f'<div class="svc-ico" style="border-color:{x["color"]}55">{x["icon"]}</div>'
            f'<b>{esc(x["name"])}</b><span>{esc(x["note"])}</span><div class="go">官网 ↗</div></a>' for x in EXTERNAL)
        w = tools.wasmer_status()
        if w.get("ok"):
            wchip = '<span style="color:#5fe59b;font-size:12px">● 令牌有效</span>'
            wcells = [
                ("账号", esc(w.get("username") or "—") + " · " + esc(w.get("email") or "—")),
                ("套餐", "Pro" if w.get("is_pro") else "Hobby / 免费"),
                ("托管应用", f'{w.get("total", 0)} 个'),
                ("区域", esc(", ".join(sorted({a.get("region") or "—" for a in (w.get("apps") or [])})) or "—")),
                ("注册时间", esc(w.get("joined") or "—")),
            ]
            wc = "".join(f'<div class="borg-cell"><div class="bl">{k}</div><div class="bv">{v}</div></div>' for k, v in wcells)
            rows = "".join(
                f'<a href="{esc(a.get("url") or "#")}" target="_blank" rel="noopener" style="display:flex;align-items:center;gap:12px;padding:10px 12px;border:1px solid #182437;border-radius:10px;background:#0c1420;text-decoration:none">'
                f'<span style="color:#5fe59b;font-size:11px">●</span>'
                f'<b style="font-size:13px;min-width:150px">{esc(a.get("name") or "")}</b>'
                f'<span style="font-family:ui-monospace,monospace;font-size:12px;color:#9fd3ff;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{esc(a.get("url") or "")}</span>'
                f'<span style="font-size:11.5px;color:var(--mut)">{esc(a.get("version") or "")} · {esc(a.get("region") or "")} · {esc(a.get("state") or "")}</span>'
                f'</a>' for a in (w.get("apps") or []))
            wbody = f'<div class="tool-grid" style="grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">{wc}</div><div style="display:grid;gap:8px;margin-top:12px">{rows}</div>'
            wpanel = f'<div class="panel" style="margin-bottom:16px"><div class="panel-head"><div class="ttl">Wasmer 托管应用<span style="color:var(--mut);font-weight:400;font-size:12px;margin-left:6px">wasmer.io · 边缘托管</span></div>{wchip}</div><div class="panel-body">{wbody}</div></div>'
        else:
            wpanel = f'<div class="panel" style="margin-bottom:16px"><div class="panel-head"><div class="ttl">Wasmer 托管应用</div><span style="color:#fca5a5;font-size:12px">● 检测失败：{esc(w.get("error") or "")}</span></div></div>'
        fr_rows = "".join(
            f'<div style="display:flex;align-items:center;gap:12px;padding:10px 12px;border:1px solid #182437;border-radius:10px;background:#0c1420">'
            f'<span style="font-size:16px">{esc(h["icon"])}</span>'
            f'<b style="font-size:13px;min-width:90px">{esc(h["name"])}</b>'
            f'<span style="font-family:ui-monospace,monospace;font-size:12px;color:#9fd3ff;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{esc(h["user"] + "@" + h["host"] + ":" + h["port"])}</span>'
            f'<span style="font-size:11.5px;color:var(--mut)">{esc(h["country"])} · {esc(h["ip"])}{(" · " + esc(h["note"])) if h.get("note") else ""}</span>'
            f'<a href="{esc(EDGESSH_URL)}" target="_blank" rel="noopener" style="font-size:11.5px;color:#5fe59b;text-decoration:none;white-space:nowrap">在 EdgeSSH 连接 →</a>'
            f'</div>' for h in FR_SERVERS)
        frpanel = (
            f'<div class="panel" style="margin-bottom:16px"><div class="panel-head"><div class="ttl">EdgeSSH 服务器'
            f'<span style="color:var(--mut);font-weight:400;font-size:12px;margin-left:6px">Cloudflare 账户 · EdgeSSH（talay.cc.cd）· 已接入 4 台</span></div>'
            f'<a href="{esc(EDGESSH_URL)}" target="_blank" rel="noopener" style="font-size:12px;color:#5fe59b;text-decoration:none">打开 EdgeSSH 工作台 ↗</a></div>'
            f'<div class="panel-body"><div style="display:grid;gap:8px">{fr_rows}</div>'
            f'<div class="tool-tip" style="margin:10px 0 0">主机清单来自 talay.cc.cd 区域的 edgessh Worker（D1 加密存储，共 5 台；面板已接入 4 台：法国 lxi2 / LXI、荷兰 Altare、中国香港 f4h4g）。法国两台均指向 panel.lxi.be 的 Webmin 服务器，有效期余 6 个月以上。SSH 凭据留在 EdgeSSH 保险箱内，点击「在 EdgeSSH 连接」用 GitHub 管理员账号一键打开终端。</div></div></div>')
        ui.html(f'<div class="page-head"><div><h1>平台外链</h1><p>外链备用 · 仅注册 / 充值 / 发票 / 桌面 VNC 等面板无法代理的账号操作；日常管理用「资源总览 / Web 终端 / 沙盒 / 工具箱」· EdgeSSH 服务器</p></div></div>{frpanel}{wpanel}<div class="svc-grid">{cards}</div>', sanitize=False)


    # ======================================================== Cloudflare view
    def render_cloudflare():
        """Cloudflare 多账号管理：读取 ~/.config/cloudflare/accounts.ini，调 API 拉真实数据。"""
        cf_state = {"ov": None, "busy": False}
        acc_names = [a["name"] for a in cloudflare.ACCOUNTS]

        ui.html('<div class="page-head"><div><h1>Cloudflare</h1><p>多账号统一管理 · 数据源 <code style="color:#9fd3ff">~/.config/cloudflare/accounts.ini</code>（600 权限，不随代码提交）· zones / DNS / Workers / R2 / D1 实时读取 · 令牌不回显</p></div></div>', sanitize=False)

        @ui.refreshable
        def cf_area():
            if not acc_names:
                ui.html('<div class="panel"><div class="panel-body" style="color:#fca5a5">未找到 accounts.ini 或文件为空。请在容器内放置 <code>~/.config/cloudflare/accounts.ini</code>。</div></div>', sanitize=False)
                return
            ov = cf_state["ov"]
            # 汇总 KPI
            if ov:
                tot_zones = sum((x.get("zones") or 0) for x in ov)
                tot_ws = sum((x.get("workers") or 0) for x in ov)
                tot_r2 = sum((x.get("r2_buckets") or 0) for x in ov)
                tot_d1 = sum((x.get("d1_databases") or 0) for x in ov)
                kpis = (f'<div class="kpis">'
                        f'<div class="kpi"><div class="kl">账号</div><div class="kv">{len(ov)}</div></div>'
                        f'<div class="kpi"><div class="kl">域名 Zones</div><div class="kv">{tot_zones}</div></div>'
                        f'<div class="kpi"><div class="kl">Workers</div><div class="kv">{tot_ws}</div></div>'
                        f'<div class="kpi"><div class="kl">R2 存储桶</div><div class="kv">{tot_r2}</div></div>'
                        f'<div class="kpi"><div class="kl">D1 数据库</div><div class="kv">{tot_d1}</div></div>'
                        f'</div>')
            else:
                kpis = ''
            # 账号卡片
            cards = ""
            for x in (ov or []):
                if not x.get("ok"):
                    cards += (f'<div class="acct-card" style="--ac:#f87171"><div class="an">{esc(x.get("name") or "")}</div>'
                              f'<div class="tool-tip" style="color:#fca5a5;margin-top:8px">读取失败：{esc(x.get("error") or "未知")}</div></div>')
                    continue
                a = cloudflare._acc(x["name"]) or {}
                m = cloudflare.mask_account(a)
                badge = '<span style="color:#5fe59b;font-size:11px">● 已接入</span>'
                cards += (f'<div class="acct-card" style="--ac:#f6821f">'
                          f'<div class="an">{esc(x["name"])} {badge}</div>'
                          f'<div class="am">{esc(x.get("email") or "—")}</div>'
                          f'<div class="aid" style="font-family:ui-monospace,monospace;font-size:11px;color:#7f93ab">{esc(x.get("account_id") or "")}</div>'
                          f'<div class="alloc-row" style="margin-top:10px">'
                          f'<div>Zones <b>{x.get("zones",0)}</b> · Workers <b>{x.get("workers",0)}</b> · R2 <b>{x.get("r2_buckets",0)}</b> · D1 <b>{x.get("d1_databases",0)}</b></div>'
                          f'<div style="color:#62748c;font-size:11px">令牌 {esc(m.get("token",""))}{(" · R2 S3 已配" if m.get("has_r2") else "")}</div>'
                          f'{(("<div style=color:#8aa0b8;font-size:11px;margin-top:4px>"+esc(x.get("note") or "")+"</div>") if x.get("note") else "")}'
                          f'</div></div>')
            ui.html(kpis + f'<div class="acct-grid">{cards}</div>', sanitize=False)

            # 明细：选中账号的 zones 与 DNS
            sel = cf_state.get("sel")
            if sel and ov:
                ui.html(f'<div style="margin:16px 0 8px;font-size:14px;color:#e7edf5;font-weight:600">📁 {esc(sel)} · 域名与 DNS</div>', sanitize=False)
                zones = cf_state.get("zones", [])
                if not zones:
                    ui.html('<div class="tool-tip">该账号暂无域名或读取失败。</div>', sanitize=False)
                for z in zones:
                    zid = z.get("id"); paused = z.get("paused")
                    zcol = "#fbbf24" if paused else ("#5fe59b" if z.get("status") == "active" else "#f87171")
                    ns = ", ".join((z.get("ns") or [])[:2])
                    with ui.element("div").style("border:1px solid #1e2b3d;border-radius:12px;background:#0f1723;padding:12px 14px;margin-bottom:10px"):
                        ui.html(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">'
                                f'<span style="color:{zcol};font-size:12px">● {esc(z.get("status") or "")}</span>'
                                f'<b style="color:#e7edf5;font-size:14px">{esc(z.get("name") or "")}</b>'
                                f'<span style="color:#62748c;font-size:11px">{esc(z.get("plan") or "")} · NS {esc(ns)}</span>'
                                f'</div>', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2").style("margin-top:8px"):
                            ui.button("查看 DNS", icon="dns", on_click=lambda zid=zid: show_dns(sel, zid)).props("flat no-caps dense").classes("ghost-btn")
                            ui.button("清缓存", icon="delete_sweep", on_click=lambda zid=zid: do_purge(sel, zid)).props("flat no-caps dense").classes("ghost-btn")
                            ui.link("打开控制台 ↗", f"https://dash.cloudflare.com/{cloudflare._acc(sel).get('account_id','')}/", new_tab=True).classes("tool-link").style("font-size:12px;color:#60a5fa")

        async def load_all():
            cf_state["ov"] = None
            cf_area.refresh()
            def _load():
                return cloudflare.all_overview(True)
            cf_state["ov"] = await run.io_bound(_load)
            cf_area.refresh()

        def pick_account(name):
            cf_state["sel"] = name
            cf_state["zones"] = None
            view_area.refresh()
            def _z():
                return cloudflare.zones(name)
            ui.timer(0.05, lambda: None, once=True)  # noop
            async def _laz():
                cf_state["zones"] = await run.io_bound(_z)
                cf_area.refresh()
            # 直接调度
            ui.timer(0.1, _laz, once=True)

        async def show_dns(name, zid):
            def _d():
                return cloudflare.dns_records(name, zid)
            recs = await run.io_bound(_d)
            with ui.dialog() as dlg, ui.card().style("background:#101825;border:1px solid #24344b;border-radius:14px;min-width:680px;max-width:92vw;max-height:86vh"):
                ui.html(f'<div style="font-size:15px;color:#e7edf5;font-weight:600;margin-bottom:6px">DNS 记录 · {esc(name)}</div>'
                        f'<div style="font-family:ui-monospace,monospace;font-size:11px;color:#7f93ab;margin-bottom:10px">{esc(zid)}</div>', sanitize=False)
                rows = "".join(
                    f'<div style="display:flex;gap:10px;padding:7px 4px;border-bottom:1px solid #1e2b3d;font-size:12px;align-items:center">'
                    f'<span style="color:#9fd3ff;width:52px">{esc(r.get("type") or "")}</span>'
                    f'<span style="color:#e7edf5;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{esc(r.get("name") or "")}</span>'
                    f'<span style="color:#8aa0b8;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{esc(r.get("content") or "")}</span>'
                    f'<span style="color:#62748c;width:70px">TTL {esc(str(r.get("ttl")))}</span>'
                    f'<span style="color:{"#5fe59b" if r.get("proxied") else "#62748c"};width:60px">{"代理" if r.get("proxied") else "直连"}</span>'
                    f'</div>' for r in recs)
                ui.html(f'<div style="max-height:46vh;overflow:auto">{rows or "<div style=color:#62748c>暂无记录</div>"}</div>', sanitize=False)
                # 添加记录表单
                ui.html('<div style="font-size:13px;color:#cfdaea;margin-top:12px;font-weight:600">＋ 添加记录</div>', sanitize=False)
                with ui.row().classes("items-center gap-2"):
                    typ = ui.select(["A", "AAAA", "CNAME", "MX", "TXT", "NS"], value="A").props("dark outlined dense").classes("w-24")
                    nm = ui.input("名称").props("dark outlined dense").classes("w-40")
                    ct = ui.input("内容").props("dark outlined dense").classes("w-48")
                    prox = ui.checkbox("代理").props("dark dense")
                async def do_add():
                    if not (nm.value and ct.value):
                        ui.notify("名称和内容必填", type="warning", position="bottom-right"); return
                    res = await run.io_bound(cloudflare.dns_add, name, zid, typ.value, nm.value, ct.value, 1, prox.value)
                    if res.get("ok"):
                        logstore.add("Cloudflare", "INFO", f"{name}/{zid} 新增 DNS {typ.value} {nm.value} → {ct.value}")
                        ui.notify("已添加", type="positive", position="bottom-right"); dlg.close(); show_dns(name, zid)
                    else:
                        ui.notify(f"失败：{res.get('error')}", type="negative", position="bottom-right")
                ui.button("添加", icon="add", on_click=do_add).props("unelevated no-caps dense").classes("btn-green")
                ui.button("关闭", on_click=dlg.close).props("flat no-caps dense").classes("ghost-btn")
            await dlg

        async def do_purge(name, zid):
            with ui.dialog() as confirm, ui.card().style("background:#101825;border:1px solid #3a2a2a;border-radius:12px"):
                ui.label(f"确认清除 {name} 该域名的全部缓存？")
                with ui.row():
                    async def yes():
                        res = await run.io_bound(cloudflare.purge_cache, name, zid)
                        confirm.close()
                        if res.get("ok"):
                            logstore.add("Cloudflare", "INFO", f"{name}/{zid} 清除缓存")
                            ui.notify("缓存已清除", type="positive", position="bottom-right")
                        else:
                            ui.notify(f"失败：{res.get('error')}", type="negative", position="bottom-right")
                    ui.button("确认", on_click=yes).props("unelevated no-caps dense").classes("btn-green")
                    ui.button("取消", on_click=confirm.close).props("flat no-caps dense").classes("ghost-btn")
            await confirm

        with ui.element("div").classes("panel").style("margin-bottom:14px"):
            with ui.element("div").classes("panel-head"):
                ui.html('<div class="ttl">Cloudflare 账户<span style="color:var(--mut);font-weight:400;font-size:12px;margin-left:6px">5 个账号 · 凭据本地加密存放</span></div>', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2"):
                    sel = ui.select({n: n for n in acc_names}, value=acc_names[0] if acc_names else None, label="选择账号").props("dark outlined dense options-dense").classes("w-40")
                    ui.button("加载数据", icon="refresh", on_click=load_all).props("unelevated no-caps dense").classes("btn-green")
                    ui.button("查看该账号域名", icon="dns", on_click=lambda: pick_account(sel.value)).props("flat no-caps dense").classes("ghost-btn")
                    def verify():
                        async def _v():
                            r = await run.io_bound(cloudflare.verify_token, sel.value)
                            ui.notify(f"{sel.value}: {r.get('status') or r.get('error')}", type="positive" if r.get("ok") else "negative", position="bottom-right")
                        return _v()
                    ui.button("验证令牌", icon="verified_user", on_click=verify).props("flat no-caps dense").classes("ghost-btn")
            with ui.element("div").classes("panel-body"):
                cf_area()

        # 首次自动加载
        ui.timer(0.1, load_all, once=True)


    # ======================================================== security view
    def render_security():
        conf = load_conf()
        secret = conf["totp_secret"]; uri = otpauth_uri(conf)
        try:
            qr = qr_data_uri(uri)
        except Exception:
            qr = ""
        ui.html('<div class="page-head"><div><h1>安全设置</h1><p>Microsoft Authenticator 动态码 · Google / GitHub / Gitee 账号登录 · 登录密码</p></div></div>', sanitize=False)
        with ui.element("div").classes("panel"):
            ui.html('<div class="panel-head"><div class="ttl">Microsoft Authenticator 动态码<span style="color:#5fe59b;margin-left:10px;font-size:12px">● 已启用</span></div></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").style("display:flex;gap:24px;flex-wrap:wrap;align-items:flex-start"):
                    if qr:
                        ui.html(f'<div class="qr-box"><img src="{qr}" alt="TOTP QR"></div>', sanitize=False)
                    with ui.element("div").style("flex:1;min-width:280px;display:grid;gap:10px"):
                        ui.html('<div style="color:#8494ab;font-size:12.5px">在 Microsoft Authenticator 中选择「其他账户」→「输入设置密钥」，添加以下密钥（TOTP / SHA1 / 6 位 / 30 秒）：</div>', sanitize=False)
                        with ui.element("div").classes("flex items-center gap-2 flex-wrap"):
                            ui.html(f'<div class="secret">{esc(secret)}</div>', sanitize=False)
                            async def copy_secret(s=secret):
                                try:
                                    await ui.clipboard.write(s)
                                except Exception:
                                    pass
                                ui.notify("已复制密钥", position="bottom-right")
                            ui.button("复制密钥", icon="content_copy", on_click=copy_secret).props("flat no-caps dense").classes("ghost-btn")
                        ui.html('<div style="color:#8494ab;font-size:12px;margin-top:6px">otpauth 链接：</div>', sanitize=False)
                        ui.html(f'<div class="secret" style="font-size:11px">{esc(uri)}</div>', sanitize=False)
                        ui.html('<div style="color:#5d6b80;font-size:12px;margin-top:6px">每次登录需输入当前 6 位动态码；同一动态码不可重复使用。</div>', sanitize=False)
        _g = google_settings(conf)
        _gchip = ('<span style="color:#5fe59b;font-size:12px;margin-left:10px">● 已启用</span>' if _g["active"] else
                  '<span style="color:#fcd34d;font-size:12px;margin-left:10px">● 已配置 · 未启用</span>' if _g["configured"] else
                  '<span style="color:#fcd34d;font-size:12px;margin-left:10px">● 未配置</span>')
        _redir = google_redirect_uri()
        with ui.element("div").classes("panel"):
            ui.html(f'<div class="panel-head"><div class="ttl">Google 账号登录<span style="font-weight:400;font-size:12px;color:var(--mut);margin-left:6px">OAuth 2.0 · OpenID Connect</span>{_gchip}</div></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                ui.html(f'<div class="tool-tip" style="margin-top:0;margin-bottom:12px">在 Google Cloud Console → <b>API 和服务 → 凭据</b> 创建 <b>OAuth 客户端 ID（Web 应用）</b>，在「已获授权的重定向 URI」中填入下方回调地址；OAuth 同意屏幕用 External + Testing 时，需把允许登录的 Google 邮箱加为测试用户。登录流程：跳转 Google 授权 → 回调校验 state → 用 code 换取 id_token → 通过 tokeninfo 校验 aud / email_verified / exp → 比对允许邮箱列表 → 建立 8 小时会话。</div>', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2 flex-wrap"):
                    ui.html(f'<div class="secret" style="font-size:11.5px">{esc(_redir)}</div>', sanitize=False)
                    async def copy_redir(s=_redir):
                        try:
                            await ui.clipboard.write(s)
                        except Exception:
                            pass
                        ui.notify("已复制回调地址", position="bottom-right")
                    ui.button("复制回调地址", icon="content_copy", on_click=copy_redir).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("grid grid-cols-1 md:grid-cols-2 gap-4 mt-3"):
                    gid_i = ui.input(label="Google OAuth Client ID", value=_g["client_id"]).props("outlined dense dark").classes("w-full")
                    gsec_i = ui.input(label="Google OAuth Client Secret", value=_g["client_secret"], password=True, password_toggle_button=True).props("outlined dense dark").classes("w-full")
                gmail_i = ui.input(label="允许登录的 Google 邮箱（逗号分隔）", value=", ".join(_g["allowed"])).props("outlined dense dark").classes("w-full mt-3")
                with ui.element("div").classes("mt-2"):
                    gen_i = ui.switch("启用 Google 账号登录", value=_g["enabled"]).props("dark color=green-5 dense")
                def save_google():
                    c = load_conf()
                    c["google_client_id"] = (gid_i.value or "").strip()
                    c["google_client_secret"] = (gsec_i.value or "").strip()
                    c["google_allowed"] = ",".join(x.strip().lower() for x in (gmail_i.value or "").replace(";", ",").split(",") if x.strip())
                    c["google_enabled"] = bool(gen_i.value)
                    save_conf(c)
                    gg = google_settings(c)
                    logstore.add("安全", "INFO", f"Google 账号登录配置已更新：{'已启用' if gg['active'] else '未启用/未配置'}，允许邮箱 {len(gg['allowed'])} 个")
                    push_notify("Google 账号登录配置已更新", f"状态：{'已启用' if gg['active'] else '未启用/未配置'}，允许邮箱：{', '.join(gg['allowed']) or '无'}。", "INFO", "安全")
                    ui.notify("Google 登录配置已保存" + ("，登录页已启用 Google 按钮" if gg["active"] else "（未启用：需同时填写 Client ID/Secret 与允许邮箱）"), type="positive")
                    view_area.refresh()
                ui.button("保存 Google 登录配置", icon="save", on_click=save_google).props("unelevated no-caps").classes("btn-green mt-4")

        _gh = github_settings(conf)
        _ghchip = ('<span style="color:#5fe59b;font-size:12px;margin-left:10px">● 已启用</span>' if _gh["active"] else
                   '<span style="color:#fcd34d;font-size:12px;margin-left:10px">● 已配置 · 未启用</span>' if _gh["configured"] else
                   '<span style="color:#fcd34d;font-size:12px;margin-left:10px">● 未配置</span>')
        _ghredir = github_redirect_uri()
        with ui.element("div").classes("panel"):
            ui.html(f'<div class="panel-head"><div class="ttl">GitHub 账号登录<span style="font-weight:400;font-size:12px;color:var(--mut);margin-left:6px">OAuth 2.0 · OAuth App</span>{_ghchip}</div></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                ui.html(f'<div class="tool-tip" style="margin-top:0;margin-bottom:12px">在 GitHub → <b>Settings → Developer settings → OAuth Apps → New OAuth App</b> 创建应用：Homepage URL 填 <b>{esc(PANEL_PUBLIC_URL)}</b>，Authorization callback URL 填下方回调地址。允许列表可填 <b>GitHub 用户名</b>（不带 @）或 <b>已验证邮箱</b>。登录流程：跳转 GitHub 授权 → 回调校验 state → 用 code 换取 access_token → 调用 /user 与 /user/emails 获取用户名及已验证邮箱 → 比对允许列表 → 建立 8 小时会话。</div>', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2 flex-wrap"):
                    ui.html(f'<div class="secret" style="font-size:11.5px">{esc(_ghredir)}</div>', sanitize=False)
                    async def copy_ghredir(s=_ghredir):
                        try:
                            await ui.clipboard.write(s)
                        except Exception:
                            pass
                        ui.notify("已复制回调地址", position="bottom-right")
                    ui.button("复制回调地址", icon="content_copy", on_click=copy_ghredir).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("grid grid-cols-1 md:grid-cols-2 gap-4 mt-3"):
                    ghid_i = ui.input(label="GitHub OAuth Client ID", value=_gh["client_id"]).props("outlined dense dark").classes("w-full")
                    ghsec_i = ui.input(label="GitHub OAuth Client Secret", value=_gh["client_secret"], password=True, password_toggle_button=True).props("outlined dense dark").classes("w-full")
                ghallow_i = ui.input(label="允许登录的 GitHub 用户名或已验证邮箱（逗号分隔）", value=", ".join(_gh["allowed"])).props("outlined dense dark").classes("w-full mt-3")
                with ui.element("div").classes("mt-2"):
                    ghen_i = ui.switch("启用 GitHub 账号登录", value=_gh["enabled"]).props("dark color=green-5 dense")
                def save_github():
                    c = load_conf()
                    c["github_client_id"] = (ghid_i.value or "").strip()
                    c["github_client_secret"] = (ghsec_i.value or "").strip()
                    c["github_allowed"] = ",".join(x.strip().lower().lstrip("@") for x in (ghallow_i.value or "").replace(";", ",").split(",") if x.strip())
                    c["github_enabled"] = bool(ghen_i.value)
                    save_conf(c)
                    gg = github_settings(c)
                    logstore.add("安全", "INFO", f"GitHub 账号登录配置已更新：{'已启用' if gg['active'] else '未启用/未配置'}，允许账号 {len(gg['allowed'])} 个")
                    push_notify("GitHub 账号登录配置已更新", f"状态：{'已启用' if gg['active'] else '未启用/未配置'}，允许账号：{', '.join(gg['allowed']) or '无'}。", "INFO", "安全")
                    ui.notify("GitHub 登录配置已保存" + ("，登录页已启用 GitHub 按钮" if gg["active"] else "（未启用：需同时填写 Client ID/Secret 与允许账号）"), type="positive")
                    view_area.refresh()
                ui.button("保存 GitHub 登录配置", icon="save", on_click=save_github).props("unelevated no-caps").classes("btn-green mt-4")

        _gt = gitee_settings(conf)
        _gtchip = ('<span style="color:#5fe59b;font-size:12px;margin-left:10px">● 已启用</span>' if _gt["active"] else
                   '<span style="color:#fcd34d;font-size:12px;margin-left:10px">● 已配置 · 未启用</span>' if _gt["configured"] else
                   '<span style="color:#fcd34d;font-size:12px;margin-left:10px">● 未配置</span>')
        _gtredir = gitee_redirect_uri()
        with ui.element("div").classes("panel"):
            ui.html(f'<div class="panel-head"><div class="ttl">Gitee 账号登录<span style="font-weight:400;font-size:12px;color:var(--mut);margin-left:6px">OAuth 2.0 · 码云第三方应用</span>{_gtchip}</div></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                ui.html(f'<div class="tool-tip" style="margin-top:0;margin-bottom:12px">在 Gitee → <b>设置 → 安全设置 → 第三方应用</b> 创建应用（或 <b>gitee.com/oauth/applications/new</b>）：应用主页填 <b>{esc(PANEL_PUBLIC_URL)}</b>，授权回调地址填下方回调地址。允许列表可填 <b>Gitee 用户名</b>（不带 @）或 <b>邮箱</b>。登录流程：跳转 Gitee 授权 → 回调校验 state → 用 code 换取 access_token → 调用 /api/v5/user 获取用户名与邮箱 → 比对允许列表 → 建立 8 小时会话。</div>', sanitize=False)
                with ui.element("div").classes("flex items-center gap-2 flex-wrap"):
                    ui.html(f'<div class="secret" style="font-size:11.5px">{esc(_gtredir)}</div>', sanitize=False)
                    async def copy_gtredir(s=_gtredir):
                        try:
                            await ui.clipboard.write(s)
                        except Exception:
                            pass
                        ui.notify("已复制回调地址", position="bottom-right")
                    ui.button("复制回调地址", icon="content_copy", on_click=copy_gtredir).props("flat no-caps dense").classes("ghost-btn")
                with ui.element("div").classes("grid grid-cols-1 md:grid-cols-2 gap-4 mt-3"):
                    gtid_i = ui.input(label="Gitee OAuth Client ID", value=_gt["client_id"]).props("outlined dense dark").classes("w-full")
                    gtsec_i = ui.input(label="Gitee OAuth Client Secret", value=_gt["client_secret"], password=True, password_toggle_button=True).props("outlined dense dark").classes("w-full")
                gtallow_i = ui.input(label="允许登录的 Gitee 用户名或邮箱（逗号分隔）", value=", ".join(_gt["allowed"])).props("outlined dense dark").classes("w-full mt-3")
                with ui.element("div").classes("mt-2"):
                    gten_i = ui.switch("启用 Gitee 账号登录", value=_gt["enabled"]).props("dark color=green-5 dense")
                def save_gitee():
                    c = load_conf()
                    c["gitee_client_id"] = (gtid_i.value or "").strip()
                    c["gitee_client_secret"] = (gtsec_i.value or "").strip()
                    c["gitee_allowed"] = ",".join(x.strip().lower().lstrip("@") for x in (gtallow_i.value or "").replace(";", ",").split(",") if x.strip())
                    c["gitee_enabled"] = bool(gten_i.value)
                    save_conf(c)
                    gg = gitee_settings(c)
                    logstore.add("安全", "INFO", f"Gitee 账号登录配置已更新：{'已启用' if gg['active'] else '未启用/未配置'}，允许账号 {len(gg['allowed'])} 个")
                    push_notify("Gitee 账号登录配置已更新", f"状态：{'已启用' if gg['active'] else '未启用/未配置'}，允许账号：{', '.join(gg['allowed']) or '无'}。", "INFO", "安全")
                    ui.notify("Gitee 登录配置已保存" + ("，登录页已启用 Gitee 按钮" if gg["active"] else "（未启用：需同时填写 Client ID/Secret 与允许账号）"), type="positive")
                    view_area.refresh()
                ui.button("保存 Gitee 登录配置", icon="save", on_click=save_gitee).props("unelevated no-caps").classes("btn-green mt-4")

        with ui.element("div").classes("panel"):
            ui.html('<div class="panel-head"><div class="ttl">修改登录密码<span>需验证当前密码与动态码</span></div></div>', sanitize=False)
            with ui.element("div").classes("panel-body"):
                with ui.element("div").classes("grid grid-cols-1 md:grid-cols-3 gap-4"):
                    old_i = ui.input(label="当前密码", password=True).props("outlined dense dark").classes("w-full")
                    new_i = ui.input(label="新密码（至少 10 位）", password=True).props("outlined dense dark").classes("w-full")
                    code_i = ui.input(label="动态验证码").props("outlined dense dark inputmode=numeric maxlength=6").classes("w-full")
                def chpw():
                    c = load_conf()
                    if not check_password(c, old_i.value or ""):
                        ui.notify("当前密码错误", type="negative"); return
                    if len(new_i.value or "") < 10:
                        ui.notify("新密码至少 10 位", type="negative"); return
                    cc = verify_totp(c["totp_secret"], (code_i.value or "").strip(), c.get("last_totp_counter", 0))
                    if cc is None:
                        ui.notify("动态验证码无效", type="negative"); return
                    c["last_totp_counter"] = cc
                    conf2 = load_conf()
                    import secrets as _s
                    c["pass_salt"] = _s.token_hex(16); c["pass_hash"] = pbkdf2(new_i.value, c["pass_salt"])
                    save_conf(c)
                    open(os.path.join(BASE_DIR, ".panel", "INITIAL_PASSWORD.txt"), "w").write(new_i.value + "\n")
                    old_i.value = new_i.value = code_i.value = ""
                    logstore.add("安全", "INFO", "登录密码已修改")
                    push_notify("登录密码已修改", "面板登录密码已被修改，动态验证码保持不变。如非本人操作请立即重置。", "WARN", "安全")
                    ui.notify("密码已更新", type="positive")
                ui.button("更新密码", icon="key", on_click=chpw).props("unelevated no-caps").classes("btn-green mt-4")

# ============================================================ ops endpoint (for px.py remote ops)
from fastapi.responses import JSONResponse

async def _px_exec(request: Request):
    try:
        if request.headers.get("x-px-key") != load_conf().get("session_key"):
            return JSONResponse({"error": "forbidden"}, status_code=403)
        body = await request.json()
        res = await run.io_bound(exec_local, str(body.get("cmd", "")))
        return JSONResponse(res)
    except Exception as e:
        return JSONResponse({"rc": 1, "output": "", "stderr": str(e)})

app.add_api_route("/_px_exec", _px_exec, methods=["POST"])

# ============================================================ gpu worker endpoints (for Google Colab runtime)
from fastapi.responses import PlainTextResponse

async def _gpu_bootstrap(request: Request):
    if request.query_params.get("key", "") != gpu.token():
        return JSONResponse({"error": "forbidden"}, status_code=403)
    node = request.query_params.get("node", "colab")
    return PlainTextResponse(gpu.bootstrap_script(node), media_type="text/x-shellscript; charset=utf-8")


async def _gpu_worker_src(request: Request):
    if request.query_params.get("key", "") != gpu.token():
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        with open(gpu.WORKER_SRC, "r", encoding="utf-8") as f:
            src = f.read()
    except Exception as e:
        return PlainTextResponse("# missing worker source: %s" % e, status_code=500)
    return PlainTextResponse(src, media_type="text/x-python; charset=utf-8")


async def _gpu_register(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    b = body if isinstance(body, dict) else {}
    res = gpu.register(b)
    if res.get("ok") and res.get("changed"):
        try:
            nid = res.get("node") or "colab"
            dflt = gpu.DEFAULT_NODES.get(nid) or {}
            label = b.get("label") or dflt.get("label") or nid
            platform = b.get("platform") or dflt.get("platform") or ""
            gname = (b.get("gpu") or {}).get("name") or ""
            logstore.add("算力卡", "INFO", f"GPU Worker 已注册：{label}（{platform}）· {b.get('host', '')} · {gname} · {b.get('url', '')}")
            push_notify(f"{label} 算力已接入", f"{platform} 节点已上线：{gname or 'GPU'}（{b.get('host', '')}）", "INFO", "算力卡")
        except Exception:
            pass
    return JSONResponse(res)


async def _gpu_sync(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    return JSONResponse(gpu.sync_jobs(body if isinstance(body, dict) else {}))


app.add_api_route("/api/gpu/bootstrap", _gpu_bootstrap, methods=["GET"])
app.add_api_route("/api/gpu/worker.py", _gpu_worker_src, methods=["GET"])
app.add_api_route("/api/gpu/register", _gpu_register, methods=["POST"])
app.add_api_route("/api/gpu/sync", _gpu_sync, methods=["POST"])

# ============================================================ run
if __name__ in {"__main__", "__mp_main__"}:
    _conf = load_conf()
    try:
        logstore.add("系统", "INFO", f"面板进程启动（pid {os.getpid()}）")
        logstore.start(auto_backup=run_borg_backup)
        push_notify("面板已启动", f"Solare 面板进程已启动（pid {os.getpid()}），访问地址 https://panel.caiyun.work。", "INFO", "系统")
    except Exception as _e:
        print("[panel] logstore start failed:", _e, flush=True)
    ui.run(host="127.0.0.1", port=8080, title="Solare 面板", favicon="🛡", dark=True,
           language="zh-CN", reload=False, show=False, storage_secret=_conf["session_key"], uvicorn_logging_level="warning")
