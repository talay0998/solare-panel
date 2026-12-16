#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tools.py —— Solare 面板「工具箱」后端：FreeTTS / Reducto / Supabase.

统一用容器内 /usr/bin/curl 发请求（避免 Python urllib 被 CDN 拦截的问题）：
  - FreeTTS:  x-api-key 调 https://freetts.org/api/v1/tts 生成语音，落盘 .panel/tools/tts/
  - Reducto:  Bearer 调 https://platform.reducto.ai/upload + /parse（r-1 模型）
  - Supabase: 仅持有 publishable key，需要项目 URL（面板内填写后存 .panel/tools.json）
"""
import json
import os
import subprocess
import sys
import time

if "/home/container/pylib" not in sys.path:
    sys.path.insert(0, "/home/container/pylib")

BASE_DIR = os.environ.get("SOLARE_BASE_DIR", "/home/container")
TOOLS_DIR = os.path.join(BASE_DIR, ".panel", "tools")
TTS_DIR = os.path.join(TOOLS_DIR, "tts")
TOOLS_CONF = os.path.join(BASE_DIR, ".panel", "tools.json")

SUPABASE_KEY = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
SUPABASE_URL_DEFAULT = os.environ.get("SUPABASE_URL", "https://mhofgvuzozqypmvfsbag.supabase.co")
REDUCTO_KEY = os.environ.get("REDUCTO_API_KEY", "")
FREETTS_KEY = os.environ.get("FREETTS_API_KEY", "")
WASMER_TOKEN = os.environ.get("WASMER_TOKEN", "")
WASMER_GQL = "https://registry.wasmer.io/graphql"

REDUCTO_API = "https://platform.reducto.ai"
FREETTS_API = "https://freetts.org/api"

_status_cache = {}
_voices_cache = None


def _ensure_dirs():
    os.makedirs(TTS_DIR, exist_ok=True)


def _curl(args, stdin_bytes=None, timeout=60):
    """返回 (http_code, body_bytes, err_text)。"""
    cmd = ["curl", "-sS", "-m", str(timeout), "-w", "\n%{http_code}"] + list(args)
    try:
        p = subprocess.run(cmd, input=stdin_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout + 10)
    except Exception as e:
        return 0, b"", str(e)[:200]
    out = p.stdout or b""
    err = (p.stderr or b"").decode("utf-8", "replace").strip()
    if out.endswith(b"\n000"):
        return 0, out[:-4], err
    if b"\n" in out:
        body, _, code = out.rpartition(b"\n")
        try:
            return int(code.strip()), body, err
        except Exception:
            return 0, out, err
    return 0, out, err


def _jget(body):
    try:
        return json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return None


def _cached(key, ttl, fn):
    now = time.time()
    hit = _status_cache.get(key)
    if hit and now - hit[0] < ttl:
        return hit[1]
    val = fn()
    _status_cache[key] = (now, val)
    return val


# ============================================================ Supabase
def tools_conf():
    try:
        with open(TOOLS_CONF, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def sb_set_url(url):
    u = (url or "").strip().rstrip("/")
    if u and not u.startswith("http"):
        u = "https://" + u
    c = tools_conf()
    c["supabase_url"] = u
    os.makedirs(os.path.dirname(TOOLS_CONF), exist_ok=True)
    with open(TOOLS_CONF, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    _status_cache.pop("supabase", None)
    return u


def sb_url():
    return (tools_conf().get("supabase_url") or "").strip().rstrip("/") or SUPABASE_URL_DEFAULT


def supabase_status(force=False):
    def probe():
        base = sb_url()
        ref = base.replace("https://", "").replace("http://", "").split(".")[0]
        # 1) REST 表探测：publishable key 允许访问 PostgREST；查询不存在的表返回 PGRST205（说明 key 被接受）
        code, body, err = _curl([
            base + "/rest/v1/_solare_probe?select=*",
            "-H", "apikey: " + SUPABASE_KEY,
            "-H", "Authorization: Bearer " + SUPABASE_KEY,
        ], timeout=20)
        j = _jget(body)
        jcode = j.get("code") if isinstance(j, dict) else ""
        rest_ok = code == 200 or jcode in ("PGRST205", "PGRST106", "42P01")
        # 2) Auth 健康检查（publishable key 可直接访问）
        acode, abody, _ = _curl([base + "/auth/v1/health", "-H", "apikey: " + SUPABASE_KEY], timeout=15)
        aj = _jget(abody) or {}
        auth_ok = acode == 200
        if not (rest_ok or auth_ok):
            msg = ""
            if isinstance(j, dict):
                msg = j.get("message") or j.get("msg") or ""
            return {"ok": False, "configured": True, "url": base, "ref": ref,
                    "auth_ok": auth_ok, "rest_ok": rest_ok, "auth_version": "",
                    "error": f"HTTP {code} {msg or err or ''}".strip()[:160]}
        return {"ok": True, "configured": True, "url": base, "ref": ref,
                "auth_ok": auth_ok, "rest_ok": rest_ok,
                "auth_version": str(aj.get("version") or ""), "error": ""}
    if force:
        _status_cache.pop("supabase", None)
    return _cached("supabase", 60, probe)


# ============================================================ Reducto
def _reducto_headers():
    return ["-H", "Authorization: Bearer " + REDUCTO_KEY]


def reducto_status(force=False):
    def probe():
        code, body, err = _curl([REDUCTO_API + "/jobs?limit=1"] + _reducto_headers(), timeout=20)
        if code != 200:
            return {"ok": False, "error": f"HTTP {code} {err or body[:120].decode('utf-8', 'replace')}".strip()[:160],
                    "version": "", "jobs": 0}
        j = _jget(body) or {}
        vcode, vbody, _ = _curl([REDUCTO_API + "/version"] + _reducto_headers(), timeout=15)
        ver = _jget(vbody)
        ver = ver.strip('"') if isinstance(ver, str) else (str(ver or ""))
        return {"ok": True, "error": "", "version": ver[:40], "jobs": len(j.get("jobs") or [])}
    if force:
        _status_cache.pop("reducto", None)
    return _cached("reducto", 60, probe)


def _reducto_parse_input(inp):
    body = json.dumps({"input": inp, "settings": {"model": "r-1"}}).encode("utf-8")
    code, rb, err = _curl([REDUCTO_API + "/parse", "-X", "POST", "-H", "Content-Type: application/json",
                           "--data-binary", "@-"] + _reducto_headers(), stdin_bytes=body, timeout=240)
    j = _jget(rb)
    if code != 200 or not isinstance(j, dict):
        msg = ""
        if isinstance(j, dict):
            msg = j.get("message") or j.get("detail") or ""
        return {"ok": False, "error": f"HTTP {code} {msg or err or rb[:140].decode('utf-8', 'replace')}".strip()[:200]}
    res = j.get("result") or {}
    if res.get("type") == "url" and res.get("url"):
        c2, b2, _ = _curl([res["url"]], timeout=60)
        chunks = _jget(b2) if c2 == 200 else []
        if isinstance(chunks, dict):
            chunks = chunks.get("chunks") or []
    else:
        chunks = res.get("chunks") or []
    texts = [str(c.get("content") or "") for c in chunks if isinstance(c, dict)]
    text = "\n\n".join(t for t in texts if t.strip())
    usage = j.get("usage") or {}
    return {
        "ok": True, "text": text, "chars": len(text), "chunks": len(chunks),
        "pages": usage.get("num_pages"), "job_id": j.get("job_id", ""),
        "duration": round(float(j.get("duration") or 0), 2), "studio_link": j.get("studio_link", ""),
        "error": "",
    }


def reducto_parse_url(url):
    url = (url or "").strip()
    if not url:
        return {"ok": False, "error": "请输入文档链接"}
    return _reducto_parse_input(url)


def reducto_parse_file(data, filename):
    """上传本地文件（multipart /upload）后解析。"""
    _ensure_dirs()
    ext = os.path.splitext(filename or "doc")[1] or ".pdf"
    safe = "up_" + str(int(time.time() * 1000)) + "".join(ch for ch in ext if ch.isalnum() or ch == ".")[:12]
    path = os.path.join(TOOLS_DIR, safe)
    try:
        with open(path, "wb") as f:
            f.write(data)
        code, body, err = _curl([
            REDUCTO_API + "/upload", "-X", "POST",
            "-F", "file=@" + path + ";filename=" + (filename or ("upload" + ext)),
        ] + _reducto_headers(), timeout=180)
        j = _jget(body)
        if code != 200 or not isinstance(j, dict) or not j.get("file_id"):
            msg = (j or {}).get("message") if isinstance(j, dict) else ""
            return {"ok": False, "error": f"上传失败 HTTP {code} {msg or err or body[:120].decode('utf-8', 'replace')}".strip()[:200]}
        return _reducto_parse_input(j["file_id"])
    finally:
        try:
            os.remove(path)
        except Exception:
            pass


# ============================================================ Wasmer (托管类)
def wasmer_status(force=False):
    def probe():
        q = {"query": "{ viewer { username email isPro dateJoined apps(first:20) { totalCount edges { node { name url state region { name city country } createdAt activeVersion { version } } } } } }"}
        code, body, err = _curl([
            WASMER_GQL, "-X", "POST",
            "-H", "Content-Type: application/json",
            "-H", "Authorization: Bearer " + WASMER_TOKEN,
            "--data-binary", "@-",
        ], stdin_bytes=json.dumps(q).encode("utf-8"), timeout=25)
        j = _jget(body)
        if code != 200 or not isinstance(j, dict) or not j.get("data"):
            msg = ""
            if isinstance(j, dict):
                errs = j.get("errors") or []
                msg = (errs[0].get("message") if errs and isinstance(errs[0], dict) else "") or ""
            return {"ok": False, "error": f"HTTP {code} {msg or err or body[:120].decode('utf-8', 'replace')}".strip()[:160],
                    "username": "", "email": "", "is_pro": False, "apps": [], "total": 0}
        v = j["data"].get("viewer") or {}
        apps = []
        for e in ((v.get("apps") or {}).get("edges") or []):
            n = e.get("node") or {}
            r = n.get("region") or {}
            apps.append({
                "name": n.get("name") or "", "url": n.get("url") or "",
                "state": n.get("state") or "", "region": " ".join(x for x in [r.get("name"), r.get("city"), r.get("country")] if x),
                "version": (n.get("activeVersion") or {}).get("version") or "",
                "created": (n.get("createdAt") or "")[:10],
            })
        return {"ok": True, "error": "", "username": v.get("username") or "", "email": v.get("email") or "",
                "is_pro": bool(v.get("isPro")), "joined": (v.get("dateJoined") or "")[:10],
                "apps": apps, "total": int((v.get("apps") or {}).get("totalCount") or len(apps))}
    if force:
        _status_cache.pop("wasmer", None)
    return _cached("wasmer", 120, probe)


# ============================================================ FreeTTS
def freetts_usage(force=False):
    """GET /api/v1/usage：套餐、月/日字符额度与剩余。"""
    def probe():
        code, body, err = _curl([FREETTS_API + "/v1/usage", "-H", "x-api-key: " + FREETTS_KEY], timeout=20)
        j = _jget(body)
        if code != 200 or not isinstance(j, dict):
            return {"ok": False, "error": f"HTTP {code} {err or body[:120].decode('utf-8', 'replace')}".strip()[:160]}
        j["ok"] = True
        j["error"] = ""
        return j
    if force:
        _status_cache.pop("freetts", None)
    return _cached("freetts", 30, probe)


def freetts_voices(refresh=False):
    """返回普通话常规音色列表 [{id, name, gender}]，结果缓存 12 小时。"""
    global _voices_cache
    _ensure_dirs()
    cache_path = os.path.join(TOOLS_DIR, "voices.json")
    if _voices_cache is not None and not refresh:
        return _voices_cache
    data = None
    try:
        if not refresh and os.path.exists(cache_path) and time.time() - os.path.getmtime(cache_path) < 12 * 3600:
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
    except Exception:
        data = None
    if not data:
        code, body, _ = _curl([FREETTS_API + "/voices", "-H", "User-Agent: Mozilla/5.0"], timeout=40)
        if code == 200:
            data = _jget(body)
        if isinstance(data, list) and data:
            try:
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
            except Exception:
                pass
    out = []
    if isinstance(data, list):
        for v in data:
            if not isinstance(v, dict):
                continue
            sn = str(v.get("ShortName") or "")
            loc = str(v.get("Locale") or "")
            if loc == "zh-CN" and sn.startswith("zh-CN-") and ":" not in sn and "Multilingual" not in sn:
                gender = "女" if str(v.get("Gender")) == "Female" else "男"
                out.append({"id": sn, "name": f"{sn} · {gender}", "gender": gender})
    out.sort(key=lambda x: x["id"])
    if out:
        _voices_cache = out
    return out or [{"id": "zh-CN-XiaoxiaoNeural", "name": "zh-CN-XiaoxiaoNeural · 女", "gender": "女"},
                   {"id": "zh-CN-YunxiNeural", "name": "zh-CN-YunxiNeural · 男", "gender": "男"}]


def freetts_tts(text, voice="zh-CN-XiaoxiaoNeural", rate="+0%", pitch="+0Hz"):
    text = (text or "").strip()
    if not text:
        return {"ok": False, "error": "请输入要转换的文本"}
    if len(text) > 5000:
        return {"ok": False, "error": "单次最多 5000 字符（免费版）"}
    payload = json.dumps({"text": text, "voice": voice, "rate": rate, "pitch": pitch}, ensure_ascii=False).encode("utf-8")
    code, body, err = _curl([
        FREETTS_API + "/v1/tts", "-X", "POST",
        "-H", "Content-Type: application/json",
        "-H", "x-api-key: " + FREETTS_KEY,
        "--data-binary", "@-",
    ], stdin_bytes=payload, timeout=90)
    j = _jget(body)
    if code != 200 or not isinstance(j, dict) or not j.get("file_id"):
        msg = (j or {}).get("detail") or (j or {}).get("error") or (j or {}).get("message") or "" if isinstance(j, dict) else ""
        return {"ok": False, "error": f"合成失败 HTTP {code} {msg or err or body[:120].decode('utf-8', 'replace')}".strip()[:200]}
    fid = j["file_id"]
    _ensure_dirs()
    mp3 = os.path.join(TTS_DIR, fid + ".mp3")
    acode, audio, _ = _curl([FREETTS_API + "/audio/" + fid], timeout=60)
    if acode == 200 and audio:
        with open(mp3, "wb") as f:
            f.write(audio)
    return {
        "ok": True, "error": "", "file_id": fid, "audio_url": j.get("audio_url") or (FREETTS_API + "/audio/" + fid),
        "voice": j.get("voice") or voice, "chars_used": j.get("chars_used"), "chars_limit": j.get("chars_limit"),
        "downgraded": bool(j.get("downgraded")), "watermark": j.get("watermark") or "",
        "mp3_path": mp3 if os.path.exists(mp3) and os.path.getsize(mp3) > 0 else "", "bytes": len(audio or b""),
        "srt_url": FREETTS_API + "/srt/" + fid,
    }


def freetts_audio_b64(file_id):
    try:
        fid = "".join(ch for ch in str(file_id) if ch.isalnum() or ch == "-")
        p = os.path.join(TTS_DIR, fid + ".mp3")
        if os.path.exists(p):
            import base64
            with open(p, "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
    except Exception:
        pass
    return ""


# ============================================================ Render (PaaS)
RENDER_KEY = os.environ.get("RENDER_API_KEY", "")
RENDER_API = "https://api.render.com/v1"


def render_status(force=False):
    """Render 账号 / 服务列表（Bearer API Key）。"""
    def probe():
        h = ["-H", "Authorization: Bearer " + RENDER_KEY, "-H", "Accept: application/json"]
        code, body, err = _curl([RENDER_API + "/owners?limit=20"] + h, timeout=20)
        j = _jget(body)
        if code != 200 or not isinstance(j, list):
            msg = body[:120].decode("utf-8", "replace") if body else (err or "")
            return {"ok": False, "error": f"HTTP {code} {msg}".strip()[:160], "owners": [], "owner": "",
                    "email": "", "owner_id": "", "type": "", "services": [], "total": 0}
        owners = []
        for it in j:
            o = (it or {}).get("owner") or (it or {})
            owners.append({"id": o.get("id") or "", "name": o.get("name") or "",
                           "email": o.get("email") or "", "type": o.get("type") or ""})
        o = owners[0] if owners else {}
        c2, b2, _ = _curl([RENDER_API + "/services?limit=100"] + h, timeout=25)
        j2 = _jget(b2)
        services = []
        if c2 == 200 and isinstance(j2, list):
            for it in j2:
                it = it or {}
                s = it.get("service") or it
                d = it.get("serviceDetails") or {}
                detail = (d.get("serviceDetails") if isinstance(d.get("serviceDetails"), dict) else d) or {}
                services.append({
                    "id": s.get("id") or "", "name": s.get("name") or "", "type": s.get("type") or "",
                    "region": d.get("region") or s.get("region") or "",
                    "plan": d.get("plan") or s.get("plan") or "",
                    "url": d.get("url") or s.get("url") or detail.get("url") or "",
                    "suspended": bool(s.get("suspended")),
                    "created": (s.get("createdAt") or "")[:10],
                    "branch": s.get("branch") or "",
                })
        return {"ok": True, "error": "", "owners": owners, "owner": o.get("name") or "",
                "email": o.get("email") or "", "owner_id": o.get("id") or "", "type": o.get("type") or "",
                "services": services, "total": len(services)}
    if force:
        _status_cache.pop("render", None)
    return _cached("render", 120, probe)


# ============================================================ Upstash (Serverless Redis / Vector / QStash)
UPSTASH_API = "https://api.upstash.com"
UPSTASH_EMAIL = os.environ.get("UPSTASH_EMAIL", "a16699944436@hotmail.com")
UPSTASH_KEY = os.environ.get("UPSTASH_API_KEY", "")


def upstash_status(force=False):
    """Upstash Developer API（HTTP Basic: email:api_key）查询 Redis 数据库列表。"""
    def probe():
        code, body, err = _curl([UPSTASH_API + "/v2/redis/databases", "-u", f"{UPSTASH_EMAIL}:{UPSTASH_KEY}"], timeout=20)
        j = _jget(body)
        if code != 200 or not isinstance(j, list):
            msg = body[:120].decode("utf-8", "replace") if body else (err or "")
            return {"ok": False, "error": f"HTTP {code} {msg}".strip()[:160], "email": UPSTASH_EMAIL,
                    "databases": [], "total": 0}
        dbs = []
        for d in j:
            d = d or {}
            dbs.append({
                "name": d.get("database_name") or "", "id": d.get("database_id") or "",
                "region": d.get("region") or "", "type": d.get("type") or "",
                "state": d.get("state") or "", "endpoint": d.get("endpoint") or "",
                "port": d.get("port") or "", "tls": bool(d.get("tls")),
                "created": (d.get("created_at") or "")[:10],
            })
        return {"ok": True, "error": "", "email": UPSTASH_EMAIL, "databases": dbs, "total": len(dbs)}
    if force:
        _status_cache.pop("upstash", None)
    return _cached("upstash", 120, probe)


# ============================================================ CockroachDB Cloud (somber-meerkat)
COCKROACH = {
    "cluster": "somber-meerkat",
    "cluster_id": "e689d50e-c406-42b6-93f9-97b322b977f9",
    "user": "talay",
    "password": os.environ.get("COCKROACH_PASSWORD", ""),
    "host": "somber-meerkat-23811.jxf.gcp-europe-west1.cockroachlabs.cloud",
    "port": 26257,
    "database": "defaultdb",
    "cloud": "Google Cloud",
    "region": "St. Ghislain (europe-west1)",
    "edition": "Standard",
    "vcpu": 2,
}


def cockroach_dsn(with_password=True, sslmode="require"):
    pw = COCKROACH["password"] if with_password else "********"
    return (f"postgresql://{COCKROACH['user']}:{pw}@{COCKROACH['host']}:{COCKROACH['port']}"
            f"/{COCKROACH['database']}?sslmode={sslmode}")


def cockroach_status(force=False):
    """用 pg8000（容器 pylib 已装）直连 CockroachDB Cloud，执行只读探测查询。"""
    def probe():
        base = {"ok": False, "error": "", "version": "", "database": COCKROACH["database"],
                "user": COCKROACH["user"], "tables": 0, "databases": [],
                "dsn": cockroach_dsn(True), "dsn_mask": cockroach_dsn(False),
                "cluster": COCKROACH["cluster"], "cluster_id": COCKROACH["cluster_id"],
                "host": COCKROACH["host"], "port": COCKROACH["port"],
                "cloud": COCKROACH["cloud"], "region": COCKROACH["region"],
                "edition": COCKROACH["edition"], "vcpu": COCKROACH["vcpu"]}
        try:
            import ssl as _ssl
            import pg8000.dbapi
            ctx = _ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = _ssl.CERT_NONE
            conn = pg8000.dbapi.connect(user=COCKROACH["user"], password=COCKROACH["password"],
                                        host=COCKROACH["host"], port=COCKROACH["port"],
                                        database=COCKROACH["database"], ssl_context=ctx, timeout=12)
            cur = conn.cursor()
            cur.execute("select version(), current_database(), current_user")
            row = cur.fetchone() or ("", "", "")
            base["version"] = str(row[0]).split(" (")[0]
            base["database"] = str(row[1])
            base["user"] = str(row[2])
            try:
                cur.execute("select count(*) from information_schema.tables where table_schema not in "
                            "('crdb_internal','pg_catalog','information_schema') and table_type = 'BASE TABLE'")
                base["tables"] = int((cur.fetchone() or [0])[0])
            except Exception:
                pass
            try:
                cur.execute("show databases")
                base["databases"] = [str(r[0]) for r in cur.fetchall()]
            except Exception:
                pass
            conn.close()
            base["ok"] = True
            return base
        except Exception as e:
            base["error"] = str(e)[:180]
            return base
    if force:
        _status_cache.pop("cockroach", None)
    return _cached("cockroach", 60, probe)


# ============================================================ Turso (libSQL / SQLite Cloud)
TURSO_DB = {
    "org": "alimjan5800",
    "database": "solare",
    "url": os.environ.get("TURSO_DATABASE_URL", "libsql://solare-alimjan5800.aws-ap-northeast-1.turso.io"),
    "region": "AWS AP NorthEast (Tokyo)",
    "token": os.environ.get("TURSO_AUTH_TOKEN", ""),
}


def turso_query(sql, args=None):
    """通过 Turso HTTP pipeline API 执行单条 SQL（只读或写均可）。返回 (ok, rows, error)。"""
    req = {"type": "execute", "stmt": {"sql": sql}}
    if args:
        req["stmt"]["args"] = args
    payload = json.dumps({"requests": [req]}).encode("utf-8")
    code, body, err = _curl([
        "-X", "POST", TURSO_DB["url"].replace("libsql://", "https://") + "/v2/pipeline",
        "-H", "Authorization: Bearer " + TURSO_DB["token"],
        "-H", "Content-Type: application/json",
        "--data-binary", "@-",
    ], stdin_bytes=payload, timeout=20)
    j = _jget(body)
    if code != 200 or not isinstance(j, dict):
        msg = (body or b"")[:160].decode("utf-8", "replace") if body else (err or "")
        return False, [], f"HTTP {code} {msg}".strip()[:180]
    try:
        res = j["results"][0]
        if res.get("type") != "ok":
            return False, [], str(res.get("error") or res)[:180]
        result = res["response"]["result"]
        rows = [[c.get("value") for c in r] for r in (result.get("rows") or [])]
        return True, rows, ""
    except Exception as e:
        return False, [], f"parse: {e}"[:180]


def turso_status(force=False):
    """Turso Cloud 数据库状态：版本 / 表数量 / 表名列表。"""
    def probe():
        base = {"ok": False, "error": "", "version": "", "tables": [], "table_count": 0,
                "url": TURSO_DB["url"], "token": TURSO_DB["token"],
                "token_mask": TURSO_DB["token"][:12] + "…" + TURSO_DB["token"][-6:],
                "org": TURSO_DB["org"], "database": TURSO_DB["database"], "region": TURSO_DB["region"]}
        ok, rows, err = turso_query("select sqlite_version()")
        if not ok:
            base["error"] = err
            return base
        base["version"] = str(rows[0][0]) if rows and rows[0] else ""
        ok2, rows2, _ = turso_query("select name from sqlite_master where type='table' and name not like 'sqlite_%' order by name limit 50")
        if ok2:
            base["tables"] = [str(r[0]) for r in rows2 if r and r[0]]
            base["table_count"] = len(base["tables"])
        base["ok"] = True
        return base
    if force:
        _status_cache.pop("turso", None)
    return _cached("turso", 60, probe)


# ============================================================ n8n Cloud (workflow automation)
N8N_CLOUD = {
    "name": "solare-panel",
    "url": os.environ.get("N8N_CLOUD_URL", ""),
    "email": os.environ.get("N8N_EMAIL", ""),
    "password": os.environ.get("N8N_PASSWORD", ""),
    "plan": "Free 14-day trial",
    "region": "Cloud (EU · Amsterdam)",
}


def n8n_status(force=False):
    """n8n Cloud 实例健康检查（公开 /healthz + /rest/settings）。"""
    def probe():
        base = {"ok": False, "error": "", "url": N8N_CLOUD["url"], "name": N8N_CLOUD["name"],
                "email": N8N_CLOUD["email"], "password": N8N_CLOUD["password"],
                "plan": N8N_CLOUD["plan"], "locale": "", "status": "",
                "auth_method": "", "smtp": False}
        code, body, err = _curl([N8N_CLOUD["url"] + "/healthz", "-H", "Accept: application/json"], timeout=15)
        j = _jget(body)
        if code != 200 or not isinstance(j, dict) or j.get("status") != "ok":
            msg = (body or b"")[:120].decode("utf-8", "replace") if body else (err or "")
            base["error"] = f"HTTP {code} {msg}".strip()[:160]
            return base
        base["status"] = "ok"
        c2, b2, _ = _curl([N8N_CLOUD["url"] + "/rest/settings", "-H", "Accept: application/json"], timeout=15)
        j2 = _jget(b2)
        if c2 == 200 and isinstance(j2, dict):
            d = j2.get("data") or {}
            base["locale"] = str(d.get("defaultLocale") or "")
            um = d.get("userManagement") or {}
            base["auth_method"] = str(um.get("authenticationMethod") or "")
            base["smtp"] = bool(um.get("smtpSetup"))
        base["ok"] = True
        return base
    if force:
        _status_cache.pop("n8n", None)
    return _cached("n8n", 60, probe)


# ============================================================ Freestyle 云沙盒 (v5 API)
FREESTYLE_API = os.environ.get("FREESTYLE_API_BASE", "https://api.freestyle.sh/v5")
FREESTYLE_KEY = os.environ.get("FREESTYLE_API_KEY", "")


def freestyle_key_mask():
    k = FREESTYLE_KEY or ""
    return (k[:8] + "…" + k[-6:]) if len(k) > 16 else (k[:4] + "…" if k else "")


def _fs_request(method, path, body=None, timeout=45):
    """调用 Freestyle v5 REST API，返回 (http_code, json_or_None, raw_text, err)。"""
    args = ["-X", method, FREESTYLE_API + path,
            "-H", "Authorization: Bearer " + FREESTYLE_KEY,
            "-H", "Accept: application/json"]
    stdin = None
    if body is not None:
        args += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        stdin = json.dumps(body).encode("utf-8")
    code, b, err = _curl(args, stdin_bytes=stdin, timeout=timeout)
    txt = (b or b"").decode("utf-8", "replace")
    return code, _jget(b), txt[:400], err


def _fs_vm_norm(v):
    r = v.get("resources") or {}
    return {
        "id": v.get("id") or "",
        "slug": v.get("slug") or "",
        "name": v.get("displayName") or v.get("slug") or v.get("id") or "",
        "state": v.get("state") or "",
        "cpu": r.get("cpu"),
        "memory": r.get("memory"),
        "storage": r.get("storage"),
        "createdAt": v.get("createdAt") or "",
        "egressIpv4": v.get("egressIpv4") or "",
        "autoDeleteSeconds": v.get("autoDeleteSeconds"),
        "cpuTimeSeconds": v.get("cpuTimeSeconds"),
        "idleTimeoutSeconds": v.get("idleTimeoutSeconds"),
    }


def freestyle_status(force=False):
    """Freestyle 账号状态 + VM 列表。"""
    def probe():
        base = {"ok": False, "error": "", "vms": [], "total": 0, "running": 0,
                "paused": 0, "stopped": 0, "starting": 0,
                "key_mask": freestyle_key_mask(), "api": FREESTYLE_API}
        code, j, txt, err = _fs_request("GET", "/vms", timeout=30)
        if code != 200 or not isinstance(j, dict):
            base["error"] = f"HTTP {code} {txt}".strip()[:200]
            return base
        base["vms"] = [_fs_vm_norm(v) for v in (j.get("vms") or [])]
        base["total"] = int(j.get("totalCount") or len(base["vms"]))
        base["running"] = int(j.get("runningCount") or 0)
        base["paused"] = int(j.get("pausedCount") or 0)
        base["stopped"] = int(j.get("stoppedCount") or 0)
        base["starting"] = int(j.get("startingCount") or 0)
        base["ok"] = True
        return base
    if force:
        _status_cache.pop("freestyle", None)
    return _cached("freestyle", 10, probe)


def freestyle_vm(ref):
    """获取单个 VM 详情（ref 可以是 id 或 slug）。"""
    code, j, txt, err = _fs_request("GET", "/vms/" + str(ref), timeout=30)
    if code == 200 and isinstance(j, dict):
        return {"ok": True, "vm": _fs_vm_norm(j), "raw": j}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:200]}


def freestyle_create(name="", slug="", cpu=None, memory=None, storage=None):
    """创建一个可访问公网的 Ubuntu 沙盒 VM。"""
    payload = {
        "firewall": {"rules": [{"action": "allow", "source": {}, "destination": {"public": True}}]},
    }
    s = (slug or name or "").strip().lower()
    s = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in s).strip("-")[:40]
    if s:
        payload["slug"] = s
        payload["displayName"] = (name or s)[:60]
    if cpu or memory or storage:
        res = {}
        if cpu:
            res["cpu"] = int(cpu)
        if memory:
            res["memory"] = int(memory) * 1024
        if storage:
            res["storage"] = int(storage) * 1024
        payload["resources"] = res
    code, j, txt, err = _fs_request("POST", "/vms", body=payload, timeout=60)
    if code in (200, 201) and isinstance(j, dict):
        _status_cache.pop("freestyle", None)
        return {"ok": True, "vm": _fs_vm_norm(j)}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:200]}


def freestyle_action(ref, action):
    """action: start / pause / delete。"""
    if action == "delete":
        code, j, txt, err = _fs_request("DELETE", "/vms/" + str(ref), timeout=40)
        okcodes = (200, 202, 204)
    elif action in ("start", "pause"):
        code, j, txt, err = _fs_request("POST", "/vms/" + str(ref) + "/" + action, timeout=40)
        okcodes = (200, 201, 202)
    else:
        return {"ok": False, "error": "不支持的操作"}
    _status_cache.pop("freestyle", None)
    if code in okcodes:
        return {"ok": True, "state": (j or {}).get("state") if isinstance(j, dict) else ""}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:200]}


def freestyle_exec(ref, command, timeout_ms=30000):
    """在 VM 内执行 shell 命令（同步等待结果，最大 300000ms）。"""
    try:
        tms = max(1000, min(300000, int(timeout_ms)))
    except Exception:
        tms = 30000
    body = {"command": command, "timeoutMs": tms}
    code, j, txt, err = _fs_request("POST", "/vms/" + str(ref) + "/exec-await", body=body, timeout=int(tms / 1000) + 20)
    if code == 200 and isinstance(j, dict):
        return {"ok": True, "stdout": j.get("stdout") or "", "stderr": j.get("stderr") or "",
                "statusCode": j.get("statusCode")}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:240]}


# ============================================================ InstaBox 云沙盒 (REST v1)
INSTABOX_API = os.environ.get("INSTABOX_API_BASE", "https://api.instabox.sh")
INSTABOX_KEY = os.environ.get("INSTABOX_API_KEY", "")


def instabox_key_mask():
    k = INSTABOX_KEY or ""
    return (k[:10] + "…" + k[-6:]) if len(k) > 18 else (k[:4] + "…" if k else "")


def _ib_request(method, path, body=None, timeout=45, headers=None):
    """调用 InstaBox REST v1，返回 (http_code, json_or_None, raw_text, err)。"""
    args = ["-X", method, INSTABOX_API + path,
            "-H", "X-API-Key: " + INSTABOX_KEY,
            "-H", "Accept: application/json"]
    for k, v in (headers or {}).items():
        args += ["-H", f"{k}: {v}"]
    stdin = None
    if body is not None:
        args += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        stdin = json.dumps(body).encode("utf-8")
    code, b, err = _curl(args, stdin_bytes=stdin, timeout=timeout)
    txt = (b or b"").decode("utf-8", "replace")
    return code, _jget(b), txt[:400], err


def _ib_machine_norm(m):
    spec = m.get("spec") or {}
    rt = m.get("runtime") or {}
    st = m.get("storage") or {}
    return {
        "id": m.get("id") or "",
        "name": m.get("name") or "",
        "state": m.get("state") or "",
        "desiredState": m.get("desiredState") or "",
        "template": (m.get("template") or {}).get("id") or "",
        "vcpus": spec.get("vcpus"),
        "memMiB": spec.get("memMiB"),
        "rootDiskGiB": spec.get("rootDiskGiB"),
        "diskGiB": spec.get("persistentDiskGiB"),
        "mountPath": st.get("mountPath") or "/data",
        "ready": bool(rt.get("ready")),
        "maxRunMinutes": m.get("maxRunMinutes"),
        "autoSuspendAfterSeconds": m.get("autoSuspendAfterSeconds"),
        "runStartedAt": m.get("runStartedAt") or "",
        "readyAt": m.get("readyAt") or "",
        "createdAt": m.get("createdAt") or "",
        "updatedAt": m.get("updatedAt") or "",
        "free": bool(m.get("free")),
        "guestUser": m.get("guestUser") or "",
        "operationId": m.get("operationId") or "",
        "lastError": (m.get("lastError") or "") if isinstance(m.get("lastError"), str) else "",
    }


def instabox_status(force=False):
    """InstaBox 账号状态 + 沙盒列表。"""
    def probe():
        base = {"ok": False, "error": "", "machines": [], "total": 0, "running": 0,
                "paused": 0, "stopped": 0, "key_mask": instabox_key_mask(),
                "api": INSTABOX_API + " / v1", "account": "", "plan": "", "limit": 1}
        code, j, txt, err = _ib_request("GET", "/v1/machines", timeout=30)
        if code != 200 or not isinstance(j, dict):
            base["error"] = f"HTTP {code} {txt}".strip()[:200]
            return base
        ms = [_ib_machine_norm(x) for x in (j.get("machines") or [])]
        base["machines"] = ms
        base["total"] = len(ms)
        for x in ms:
            st = x.get("state") or ""
            if st in ("running", "starting", "creating"):
                base["running"] += 1
            elif st in ("suspended", "suspending"):
                base["paused"] += 1
            else:
                base["stopped"] += 1
        mcode, mj, _, _ = _ib_request("GET", "/v1/me", timeout=20)
        if mcode == 200 and isinstance(mj, dict):
            base["account"] = mj.get("email") or mj.get("login") or ""
            org = mj.get("org") or {}
            base["plan"] = str(org.get("tier") or "").upper() if org.get("tier") else ""
        ucode, uj, _, _ = _ib_request("GET", "/v1/usage", timeout=20)
        if ucode == 200 and isinstance(uj, dict):
            base["limit"] = int((uj.get("limits") or {}).get("maxMachines") or 1)
            cost = uj.get("cost") or {}
            base["costUSD"] = float(cost.get("costUSD") or 0)
            base["allocatedDiskGiB"] = int(uj.get("allocatedDiskGiB") or 0)
            base["running"] = base["running"]  # keep derived count
        base["ok"] = True
        return base
    if force:
        _status_cache.pop("instabox", None)
    return _cached("instabox", 10, probe)


def instabox_machine(mid):
    """获取单个沙盒详情。"""
    code, j, txt, err = _ib_request("GET", "/v1/machines/" + str(mid), timeout=30)
    if code == 200 and isinstance(j, dict):
        return {"ok": True, "machine": _ib_machine_norm(j), "raw": j}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:200]}


def instabox_action(mid, action):
    """action: start（stopped）/ resume / suspend / stop / delete。"""
    _status_cache.pop("instabox", None)
    if action == "delete":
        code, j, txt, err = _ib_request("DELETE", "/v1/machines/" + str(mid), timeout=45,
                                        headers={"X-Confirm-Delete": str(mid)})
        okcodes = (200, 202, 204)
    elif action in ("start", "resume", "suspend", "stop", "wake"):
        code, j, txt, err = _ib_request("POST", "/v1/machines/" + str(mid) + "/" + action, body={}, timeout=45)
        okcodes = (200, 201, 202)
    else:
        return {"ok": False, "error": "不支持的操作"}
    if code in okcodes:
        op = ""
        if isinstance(j, dict):
            op = j.get("id") or j.get("operationId") or ""
            if isinstance(j.get("operation"), dict):
                op = j["operation"].get("id") or op
        return {"ok": True, "operation": op}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:220]}


def instabox_create(name, template_id="", vcpus=None, mem_mib=None, auto_suspend_seconds=None):
    """按默认规格（4 vCPU / 8 GiB / 20 GiB 数据盘 · agent-browser 模板）创建一台 InstaBox 沙盒。"""
    nm = (name or "").strip().lower()
    nm = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in nm).strip("-")[:60]
    if not nm or not nm[0].isalnum():
        nm = "solare-" + (nm or "box")
    body = {"name": nm, "desiredState": "running"}
    if template_id:
        body["templateId"] = template_id
    if vcpus:
        body["vcpus"] = int(vcpus)
    if mem_mib:
        body["memMiB"] = int(mem_mib)
    if auto_suspend_seconds:
        body["autoSuspendAfterSeconds"] = int(auto_suspend_seconds)
    code, j, txt, err = _ib_request("POST", "/v1/machines", body=body, timeout=60)
    _status_cache.pop("instabox", None)
    if code in (200, 201, 202) and isinstance(j, dict):
        m = j.get("machine") if isinstance(j.get("machine"), dict) else j
        return {"ok": True, "machine": _ib_machine_norm(m)}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:240]}


def instabox_exec(mid, command, timeout_s=60):
    """在 InstaBox 沙盒内执行 shell 命令（同步返回，timeoutSeconds 1–600）。"""
    try:
        ts = max(1, min(600, int(timeout_s)))
    except Exception:
        ts = 60
    body = {"cmd": command, "timeoutSeconds": ts, "noHistory": True}
    code, j, txt, err = _ib_request("POST", "/v1/machines/" + str(mid) + "/exec", body=body, timeout=ts + 20)
    if code == 200 and isinstance(j, dict):
        return {"ok": True, "stdout": j.get("stdout") or "", "stderr": j.get("stderr") or "",
                "statusCode": j.get("exitCode"), "timedOut": bool(j.get("timedOut"))}
    return {"ok": False, "error": f"HTTP {code} {txt}".strip()[:240]}


# ============================================================ Lightning AI（Studio / Sandbox）
LIGHTNING_KEY = os.environ.get("LIGHTNING_API_KEY", "")
LIGHTNING_ORG = "Talay0998 Org"
LIGHTNING_TEAMSPACE = "general"
LIGHTNING_STUDIO = "hopeful-merkle-765"
LIGHTNING_STUDIO_URL = "https://platform.lightning.ai/talay0998-org/general/studios/hopeful-merkle-765/code"
LIGHTNING_ACCOUNT = {
    "email": "ahsaalem520@foxmail.com / GitHub talay0998",
    "org": LIGHTNING_ORG,
    "plan": "Free · 1 个免费 CPU Studio（4 核 · 16 GB 内存 · 400 GB 磁盘 · 0.33 积分/小时免费）",
    "sa_name": "solare-panel",
    "sa_expires": "2027-03-15",
}


def lightning_key_mask():
    k = LIGHTNING_KEY or ""
    return (k[:11] + "…" + k[-6:]) if len(k) > 20 else (k[:4] + "…" if k else "")


def lightning_studio_url():
    return LIGHTNING_STUDIO_URL


def lightning_status(force=False):
    """Lightning AI 账号 / Studio / Sandbox SDK 状态探测。"""
    def probe():
        base = {
            "ok": False, "error": "", "note": "", "lockdown": False,
            "key_mask": lightning_key_mask(), "org": LIGHTNING_ORG, "teamspace": LIGHTNING_TEAMSPACE,
            "studio": LIGHTNING_STUDIO, "studio_url": LIGHTNING_STUDIO_URL,
            "account": LIGHTNING_ACCOUNT.get("email") or "", "plan": LIGHTNING_ACCOUNT.get("plan") or "",
            "sa_name": LIGHTNING_ACCOUNT.get("sa_name") or "", "sa_expires": LIGHTNING_ACCOUNT.get("sa_expires") or "",
            "sandboxes": 0, "api": "platform.lightning.ai · lightning-sdk",
            "sdk": "",
        }
        try:
            import lightning_sdk
            base["sdk"] = getattr(lightning_sdk, "__version__", "")
            os.environ["LIGHTNING_API_KEY"] = LIGHTNING_KEY
            for kk in ("LIGHTNING_AUTH_TOKEN", "LIGHTNING_AUTH_TOKEN_FILE"):
                os.environ.pop(kk, None)
            from lightning_sdk import Sandbox
            xs = list(Sandbox.list())
            base["sandboxes"] = len(xs)
            base["ok"] = True
        except Exception as e:
            msg = str(e) or type(e).__name__
            if "lockdown" in msg.lower():
                base["lockdown"] = True
                base["ok"] = True
                base["note"] = "密钥有效；Lightning 平台当前 API lockdown，Sandbox API 暂不可用（平台恢复后自动可用）"
            else:
                base["error"] = msg[:240]
        return base
    if force:
        _status_cache.pop("lightning", None)
    return _cached("lightning", 30, probe)


# ============================================================ Modal（Serverless Sandbox / GPU）
MODAL_TOKEN_ID = os.environ.get("MODAL_TOKEN_ID", "")
MODAL_TOKEN_SECRET = os.environ.get("MODAL_TOKEN_SECRET", "")
MODAL_ACCOUNT = {
    "workspace": "ahsaalem520",
    "email": "ahsaalem520@foxmail.com",
    "plan": "Starter / 入门级",
    "free": "每月 $1 免费额度（共 $30 可用，添加付款方式解锁剩余额度）",
    "app": "solare-sandbox",
    "app_id": "ap-tbmfq3JlG5pKArAocWfb0f",
    "token_name": "solare-panel",
    "region": "ap（实测调度到 ap-south 孟买 · GCP）",
    "tested_sandbox": "sb-01M9VN356MYEY5R0Y2FSBPFERZ",
    "gpu_tested": "sb-01M9VN0WJ2YXCM09WX0BEEFSAE（Debian 13 gVisor）",
}


def modal_token_mask():
    tid = MODAL_TOKEN_ID or ""
    sec = MODAL_TOKEN_SECRET or ""
    return ((tid[:8] + "…" + tid[-4:]) if len(tid) > 14 else tid) + " / " + ((sec[:6] + "…" + sec[-4:]) if len(sec) > 12 else sec)


def modal_status(force=False):
    """Modal 账号 / Token 状态探测（SDK EnvironmentList 只读校验，不创建沙盒、不产生费用）。"""
    def probe():
        base = dict(MODAL_ACCOUNT)
        base.update({"ok": False, "error": "", "envs": [], "token_id": MODAL_TOKEN_ID,
                     "token_mask": modal_token_mask(), "sdk": "", "dashboard": "https://modal.com/apps/ahsaalem520/main"})
        try:
            import asyncio, concurrent.futures
            os.environ["MODAL_TOKEN_ID"] = MODAL_TOKEN_ID
            os.environ["MODAL_TOKEN_SECRET"] = MODAL_TOKEN_SECRET
            import modal
            base["sdk"] = getattr(modal, "__version__", "")
            from modal._environments import _list_environments

            def _go():
                return asyncio.run(_list_environments())

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                es = ex.submit(_go).result(timeout=30)
            base["envs"] = [getattr(e, "name", "") or "" for e in es]
            base["ok"] = True
        except Exception as e:
            base["error"] = (str(e) or type(e).__name__)[:240]
        return base
    if force:
        _status_cache.pop("modal", None)
    return _cached("modal", 60, probe)


# ============================================================ Modal 沙盒操作（SDK · 容器 pylib）
def _modal_env():
    os.environ["MODAL_TOKEN_ID"] = MODAL_TOKEN_ID
    os.environ["MODAL_TOKEN_SECRET"] = MODAL_TOKEN_SECRET


def modal_app():
    _modal_env()
    import modal
    return modal.App.lookup(MODAL_ACCOUNT["app"], create_if_missing=True)


def modal_create(name="", timeout=1800, cpu=1, memory=512, image="debian"):
    """创建一个常驻 Modal 沙盒（进程 sleep 保活），返回 object_id。"""
    try:
        _modal_env()
        import modal
        app = modal.App.lookup(MODAL_ACCOUNT["app"], create_if_missing=True)
        img = modal.Image.debian_slim() if image != "python" else modal.Image.debian_slim().pip_install("python3")
        kw = dict(app=app, timeout=int(timeout), region=["ap"], cpu=cpu, memory=int(memory))
        if name:
            kw["name"] = name
        sb = modal.Sandbox.create("sleep", str(int(timeout) + 60), image=img, **kw)
        _status_cache.pop("modal", None)
        return {"ok": True, "id": sb.object_id, "dashboard": _modal_sb_url(sb)}
    except Exception as e:
        return {"ok": False, "error": (str(e) or type(e).__name__)[:260]}


def _modal_sb_url(sb):
    try:
        return sb.get_dashboard_url()
    except Exception:
        return MODAL_ACCOUNT.get("dashboard") or ""


def modal_sandboxes(force=False):
    """列出当前工作区存活的 Modal 沙盒。"""
    def probe():
        base = {"ok": False, "error": "", "sandboxes": []}
        try:
            _modal_env()
            import modal
            try:
                xs = list(modal.Sandbox.list(app_id=MODAL_ACCOUNT.get("app_id") or None))
            except Exception:
                xs = list(modal.Sandbox.list())
            for s in xs[:30]:
                base["sandboxes"].append({
                    "id": getattr(s, "object_id", "") or "",
                    "app_id": getattr(s, "app_id", "") or "",
                    "task_id": getattr(s, "task_id", "") or "",
                    "url": _modal_sb_url(s),
                })
            base["ok"] = True
        except Exception as e:
            base["error"] = (str(e) or type(e).__name__)[:240]
        return base
    if force:
        _status_cache.pop("modal_sbs", None)
    return _cached("modal_sbs", 15, probe)


def modal_exec(sb_id, command, timeout=60):
    """在指定 Modal 沙盒内执行 shell 命令并返回 stdout / stderr / rc。"""
    try:
        _modal_env()
        import modal
        sb = modal.Sandbox.from_id(sb_id)
        p = sb.exec("sh", "-c", command, timeout=int(timeout))
        p.wait()
        out = p.stdout.read()
        err = p.stderr.read()
        return {"ok": True, "stdout": out[-20000:] if isinstance(out, str) else out.decode("utf-8", "replace")[-20000:],
                "stderr": err[-8000:] if isinstance(err, str) else err.decode("utf-8", "replace")[-8000:],
                "statusCode": p.returncode}
    except Exception as e:
        return {"ok": False, "error": (str(e) or type(e).__name__)[:260]}


def modal_terminate(sb_id):
    try:
        _modal_env()
        import modal
        sb = modal.Sandbox.from_id(sb_id)
        sb.terminate()
        _status_cache.pop("modal_sbs", None)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": (str(e) or type(e).__name__)[:260]}


# ============================================================ boxes.dev（dvb CLI · 安装在容器 ~/.devbox）
DVB_BIN = os.path.expanduser("~/bin/dvb")
BOXES_ACCOUNT = {
    "email": "ahsaalem520@foxmail.com",
    "plan": "Trial · 20 box-hours（4 vCPU / 8 GiB 起按小时计）",
    "cli": "1.0.1151",
    "install": "~/.devbox/standalone/1.0.1151-linux-x64（自带 node 22.23.5）· 入口 ~/bin/dvb",
    "dashboard": "https://boxes.dev/app",
}


def _dvb(args, timeout=25):
    try:
        env = dict(os.environ)
        env["HOME"] = os.path.expanduser("~")
        p = subprocess.run([DVB_BIN] + list(args), capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as e:
        return -1, "", str(e) or type(e).__name__


def boxes_status(force=False):
    """boxes.dev CLI（dvb）状态：登录账号 / 版本 / 机器列表。"""
    def probe():
        base = dict(BOXES_ACCOUNT)
        base.update({"ok": False, "error": "", "who": "", "login": "", "cli_ver": "", "node_ver": "",
                     "service": "", "boxes": [], "count": 0})
        if not os.path.exists(DVB_BIN):
            base["error"] = "dvb 未安装（缺少 ~/bin/dvb）"
            return base
        rc, out, err = _dvb(["whoami"])
        if rc == 0 and out and "not signed in" not in out.lower():
            base["who"] = out.splitlines()[0].strip()
            base["ok"] = True
        else:
            base["error"] = (out or err or "未登录").strip()[:200]
            return base
        rc, out, err = _dvb(["version"])
        for line in out.splitlines():
            ln = line.strip()
            if ln.startswith("dvb "):
                base["cli_ver"] = ln.split("(")[0].strip()
            elif ln.startswith("node "):
                base["node_ver"] = ln.strip()
            elif ln.startswith("login:"):
                base["login"] = ln.split(":", 1)[1].strip()
            elif ln.startswith("local service:"):
                base["service"] = ln.split(":", 1)[1].strip()
        rc, out, err = _dvb(["list", "--json"], timeout=25)
        try:
            j = json.loads(out)
            base["boxes"] = j.get("boxes") or []
            base["count"] = len(base["boxes"])
        except Exception:
            pass
        return base
    if force:
        _status_cache.pop("boxes", None)
    return _cached("boxes", 20, probe)


def boxes_exec(project, target, command, timeout=60):
    """在 boxes.dev 机器上执行命令：dvb exec --project <p> --target <t> -- sh -c '<cmd>'。"""
    rc, out, err = _dvb(["exec", "--project", project, "--target", target, "--", "sh", "-c", command], timeout=timeout)
    if rc == 0:
        return {"ok": True, "stdout": out[-20000:], "stderr": err[-8000:], "statusCode": 0}
    return {"ok": False, "error": (err or out or f"rc={rc}")[:260]}


def boxes_op(action, project, target="", extra=None):
    """boxes.dev 机器操作：sleep / wake / reset / destroy（均通过 dvb CLI）。"""
    args = [action]
    if action in ("sleep", "wake", "reset", "destroy"):
        if project:
            args += ["--project", project]
        if target:
            args += ["--target", target]
        if action == "destroy":
            args += ["--yes"]
    else:
        return {"ok": False, "error": "不支持的操作"}
    rc, out, err = _dvb(args, timeout=60)
    _status_cache.pop("boxes", None)
    if rc == 0:
        return {"ok": True, "output": (out or err)[-4000:]}
    return {"ok": False, "error": (err or out or f"rc={rc}")[:260]}


# ============================================================ Solare 控制台 API（me.solare.cc，直接管理容器电源）
SOLARE_API = "https://me.solare.cc/api"
SOLARE_ACCOUNTS = {
    "kscaiyun": {"login": "work@kscaiyun.cv", "password": os.environ.get("SOLARE_KSCAIYUN_PASSWORD", ""),
                 "note": "kscaiyun · tidal-current（本容器）"},
    "alimjan581": {"login": "1094725209@qq.com", "password": os.environ.get("SOLARE_PASSWORD", ""),
                   "note": "alimjan581 · opencode 容器"},
    "alimjan580": {"login": "talayweb@qq.com", "password": os.environ.get("SOLARE_PASSWORD", ""),
                   "note": "alimjan580 · deepseek-harness（dsh）容器"},
    "new": {"login": "a16699944436@hotmail.com", "password": os.environ.get("SOLARE_PASSWORD", ""),
            "note": "新号 · solar-talay（Python）容器 · 164.152.123.70:26873"},
}
_SOLARE_SESS = {}


def _solare_session(acc="kscaiyun", force=False):
    import http.cookiejar, ssl, urllib.request, urllib.error
    c = SOLARE_ACCOUNTS.get(acc)
    if not c:
        return None, "未配置该账号的 Solare API 登录凭据"
    s = _SOLARE_SESS.get(acc)
    if s and not force:
        return s, ""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()),
                                     urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Accept", "application/json"),
                     ("Origin", "https://me.solare.cc"), ("Referer", "https://me.solare.cc/")]

    def call(method, path, body=None, csrf=None, timeout=25):
        h = {}
        if csrf:
            h["X-CSRF-Token"] = csrf
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(SOLARE_API + path, data=data, headers=h, method=method)
        try:
            with op.open(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception as e:
            return 0, str(e)

    st, t = call("GET", "/session")
    if st != 200:
        return None, f"session HTTP {st} {t[:100]}"
    csrf = (_jget(t.encode()) or {}).get("csrf") or ""
    st, t = call("POST", "/auth/login", {"login": c["login"], "password": c["password"]}, csrf)
    if st != 200 or '"user"' not in t:
        return None, f"登录失败 HTTP {st} {t[:120]}"
    st, t = call("GET", "/session")
    csrf = (_jget(t.encode()) or {}).get("csrf") or csrf
    s = {"op": op, "csrf": csrf, "call": call}
    _SOLARE_SESS[acc] = s
    return s, ""


def solare_overview(acc="kscaiyun", force=False):
    """Solare 账号 / 容器列表（me.solare.cc /overview，含实时 CPU / 内存 / 磁盘 / 运行时长）。"""
    def probe():
        base = {"ok": False, "error": "", "servers": [], "usage": {}, "limits": {}, "plan": "", "sun": 0}
        s, err = _solare_session(acc)
        if not s:
            base["error"] = err
            return base
        st, t = s["call"]("GET", "/overview", csrf=s["csrf"])
        if st in (401, 419):
            s, err = _solare_session(acc, force=True)
            if not s:
                base["error"] = err
                return base
            st, t = s["call"]("GET", "/overview", csrf=s["csrf"])
        j = _jget(t.encode())
        if st != 200 or not isinstance(j, dict):
            base["error"] = f"HTTP {st} {t[:120]}"
            return base
        base["plan"] = j.get("plan") or ""
        base["sun"] = j.get("sun") or 0
        base["usage"] = j.get("usage") or {}
        base["limits"] = j.get("limits") or {}
        base["online"] = j.get("online")
        out = []
        for x in (j.get("servers") or []):
            lv = x.get("live") or {}
            out.append({
                "id": x.get("id"), "name": x.get("name") or "", "identifier": x.get("identifier") or "",
                "egg": x.get("egg") or "", "kind": x.get("kind") or "",
                "cpu": x.get("cpu"), "ram": x.get("ram"), "disk": x.get("disk"),
                "suspended": bool(x.get("suspended")),
                "state": lv.get("state") or "",
                "liveCpu": lv.get("cpu"), "liveRam": lv.get("ram"), "liveDisk": lv.get("disk"),
                "uptime": lv.get("uptime"),
            })
        base["servers"] = out
        base["ok"] = True
        return base
    _key = "solare:" + acc
    if force:
        _status_cache.pop(_key, None)
    return _cached(_key, 8, probe)


def solare_power(acc, server, signal):
    """对 Solare 容器发送电源信号：start / restart / stop / kill。server 可为 id、identifier 或名称。"""
    if signal not in ("start", "restart", "stop", "kill"):
        return {"ok": False, "error": "不支持的信号"}
    ov = solare_overview(acc, force=True)
    if not ov.get("ok"):
        return {"ok": False, "error": ov.get("error") or "无法获取容器列表"}
    sid = None
    for x in ov.get("servers") or []:
        if str(x.get("id")) == str(server) or x.get("identifier") == str(server) or x.get("name") == str(server):
            sid = x.get("id")
            break
    if sid is None:
        return {"ok": False, "error": "未找到该容器"}
    s, err = _solare_session(acc)
    if not s:
        return {"ok": False, "error": err}
    st, t = s["call"]("POST", f"/servers/{sid}/power", {"signal": signal}, csrf=s["csrf"])
    if st in (401, 419):
        s, err = _solare_session(acc, force=True)
        if not s:
            return {"ok": False, "error": err}
        st, t = s["call"]("POST", f"/servers/{sid}/power", {"signal": signal}, csrf=s["csrf"])
    _status_cache.pop("solare:" + acc, None)
    j = _jget(t.encode())
    if st == 200 and isinstance(j, dict) and j.get("ok"):
        return {"ok": True, "id": sid, "signal": signal}
    return {"ok": False, "error": f"HTTP {st} {t[:160]}"}


# ============================================================ Simular Box（MCP HTTP JSON-RPC · 沙盒 shell，不经过 AI）
SIMULAR_MCP = "https://mcp.box.simular.ai/mcp"
SIMULAR_CRED = os.path.expanduser("~/.simular-box/credentials.json")


def _simular_token():
    tok = os.environ.get("SIMULAR_TOKEN", "").strip()
    if tok:
        return tok
    try:
        d = json.load(open(SIMULAR_CRED, encoding="utf-8"))
        for v in d.values():
            if isinstance(v, dict) and v.get("token"):
                return v["token"]
    except Exception:
        pass
    return ""


def _simular_rpc(method, params=None, timeout=45):
    tok = _simular_token()
    if not tok:
        return {"error": "未找到 Simular token（~/.simular-box/credentials.json）"}
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    cmd = ["curl", "-sS", "-m", str(int(timeout)), "-X", "POST", SIMULAR_MCP,
           "-H", "Authorization: Bearer " + tok,
           "-H", "Content-Type: application/json",
           "-H", "Accept: application/json, text/event-stream",
           "-H", "User-Agent: Mozilla/5.0", "--data-binary", "@-"]
    try:
        p = subprocess.run(cmd, input=payload.encode("utf-8"), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=timeout + 10)
    except Exception as e:
        return {"error": "请求失败：%s" % e}
    raw = (p.stdout or b"").decode("utf-8", "replace").strip()
    err = (p.stderr or b"").decode("utf-8", "replace").strip()
    if not raw:
        return {"error": err or "空响应"}
    obj = None
    if raw.startswith("{") or raw.startswith("["):
        try:
            obj = json.loads(raw)
        except Exception:
            obj = None
    if obj is None:
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith("data:"):
                frag = line[5:].strip()
                try:
                    cand = json.loads(frag)
                    if isinstance(cand, dict) and ("result" in cand or "error" in cand):
                        obj = cand
                except Exception:
                    pass
    if not isinstance(obj, dict):
        return {"error": "无法解析响应：" + raw[:160]}
    if obj.get("error"):
        return {"error": str(obj["error"])[:300]}
    return {"result": obj.get("result") or {}}


def _simular_tool(name, args=None, timeout=45):
    r = _simular_rpc("tools/call", {"name": name, "arguments": args or {}}, timeout=timeout)
    if r.get("error"):
        return {"ok": False, "error": r["error"], "text": "", "data": None}
    res = r.get("result") or {}
    text = ""
    for c in (res.get("content") or []):
        if isinstance(c, dict) and c.get("type") == "text":
            text += c.get("text") or ""
    data = res.get("structuredContent")
    is_err = bool(res.get("isError"))
    if is_err:
        return {"ok": False, "error": (text or "Simular 调用失败")[:400], "text": text, "data": data}
    if data is None and text:
        try:
            data = json.loads(text)
        except Exception:
            data = None
    return {"ok": True, "error": "", "text": text, "data": data}


def simular_billing():
    r = _simular_tool("billing", {}, timeout=30)
    d = r.get("data") or {}
    return {"ok": r.get("ok"), "error": r.get("error", ""), "plan": d.get("plan") or "",
            "credits": d.get("balance_credits"), "billing_url": d.get("billing_url") or "https://box.simular.ai/billing"}


def simular_list(force=False):
    def probe():
        r = _simular_tool("box_list", {}, timeout=30)
        if not r.get("ok"):
            return {"ok": False, "error": r.get("error") or "box_list 失败", "boxes": []}
        d = r.get("data") or {}
        boxes = []
        for b in (d.get("boxes") or []):
            boxes.append({
                "id": b.get("box_id") or "", "name": b.get("name") or "",
                "state": b.get("state") or "", "image": b.get("image") or "",
                "mcp_url": b.get("mcp_url") or "", "view_url": b.get("view_url") or "",
                "last_saved_at_ms": b.get("last_saved_at_ms"),
            })
        return {"ok": True, "error": "", "boxes": boxes}
    if force:
        _status_cache.pop("simular", None)
    return _cached("simular", 15, probe)


def simular_status(force=False):
    def probe():
        base = {"ok": False, "error": "", "boxes": [], "plan": "", "credits": None,
                "billing_url": "https://box.simular.ai/billing", "token_mask": ""}
        tok = _simular_token()
        base["token_mask"] = (tok[:6] + "…" + tok[-4:]) if tok else "未配置"
        lst = simular_list(True)
        if not lst.get("ok"):
            base["error"] = lst.get("error") or "无法获取方框列表"
            return base
        bl = simular_billing()
        base["boxes"] = lst.get("boxes") or []
        base["plan"] = bl.get("plan") or ""
        base["credits"] = bl.get("credits")
        base["billing_url"] = bl.get("billing_url") or base["billing_url"]
        base["ok"] = True
        return base
    if force:
        _status_cache.pop("simular:st", None)
    return _cached("simular:st", 15, probe)


def simular_wake(box="main", wait=True, timeout=120):
    r = _simular_tool("box_wake", {"box": box, "wait": bool(wait)}, timeout=timeout)
    _status_cache.pop("simular", None); _status_cache.pop("simular:st", None)
    return {"ok": r.get("ok"), "error": r.get("error", ""), "text": r.get("text", "")}


def simular_hibernate(box="main"):
    r = _simular_tool("box_hibernate", {"box": box}, timeout=60)
    _status_cache.pop("simular", None); _status_cache.pop("simular:st", None)
    return {"ok": r.get("ok"), "error": r.get("error", ""), "text": r.get("text", "")}


def simular_shell(box, command, timeout_s=60):
    r = _simular_tool("shell", {"box": box, "command": command, "timeout_s": int(timeout_s)}, timeout=int(timeout_s) + 25)
    if not r.get("ok"):
        return {"ok": False, "error": r.get("error") or "Simular shell 失败", "output": "", "rc": None}
    d = r.get("data") or {}
    out = d.get("stdout")
    if out is None:
        out = d.get("output")
    if out is None:
        out = r.get("text") or ""
    err = d.get("stderr") or ""
    rc = d.get("exit_code", d.get("returncode", d.get("rc")))
    return {"ok": True, "error": "", "output": out or "", "stderr": err, "rc": rc if rc is not None else 0}


# ============================================================ Cloady 云应用（REST API，colday1 / colday2）
CLODAY_API = "https://cloady.com/api"
CLODAY_ACCOUNTS = {
    "colday1": {"token": os.environ.get("CLOADY_TOKEN_COLDAY1", ""),
                 "label": "colday1 · talay0998 / Lunar Canyon（u/ahsaalem520@foxmail）"},
    "colday2": {"token": os.environ.get("CLOADY_TOKEN_COLDAY2", ""),
                 "label": "colday2 · ahsaalem520-foxmail-com"},
}


def cloady_mask(acc):
    t = (CLODAY_ACCOUNTS.get(acc) or {}).get("token") or ""
    return (t[:13] + "…" + t[-4:]) if len(t) > 18 else "—"


def _cloady_req(acc, method, path, body=None, timeout=40):
    tok = (CLODAY_ACCOUNTS.get(acc) or {}).get("token") or ""
    if not tok:
        return 0, {"error": {"code": "no_token", "message": "未知 Cloady 账号"}}, "no token"
    args = ["-sS", "-m", str(timeout), "-X", method, CLODAY_API + path,
            "-H", "Authorization: Bearer " + tok, "-H", "Accept: application/json"]
    if body is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    code, out, err = _curl(args, timeout=timeout + 10)
    try:
        j = json.loads(out) if out else {}
    except Exception:
        j = {"raw": (out or "")[:500]}
    return code, j, err


def cloady_status(force=False):
    """Cloady 两个账号的工作区 / 应用状态（REST API，Bearer token）。"""
    def probe():
        base = {"ok": False, "error": "", "accounts": []}
        any_ok = False
        for acc, meta in CLODAY_ACCOUNTS.items():
            item = {"acc": acc, "label": meta.get("label", acc), "token_mask": cloady_mask(acc),
                    "ok": False, "error": "", "workspaces": [], "apps": []}
            code, j, err = _cloady_req(acc, "GET", "/workspaces", timeout=30)
            if code == 200 and isinstance(j, dict) and "workspaces" in j:
                item["ok"] = True; any_ok = True
                for w in j.get("workspaces") or []:
                    ws = {
                        "slug": w.get("slug") or "", "name": w.get("name") or w.get("slug") or "",
                        "plan": w.get("plan") or "", "paywall": bool(w.get("paywall")),
                        "monthlyCents": w.get("monthlyCents") or 0,
                        "usage": w.get("usage") or {},
                        "services": [],
                    }
                    for s in w.get("services") or []:
                        svc = {
                            "slug": s.get("slug") or s.get("name") or "",
                            "name": s.get("name") or s.get("slug") or "",
                            "env": s.get("env") or "production",
                            "region": s.get("region") or "",
                            "status": s.get("status") or "—",
                            "uptime": s.get("uptime") or "—",
                            "type": s.get("type") or "",
                            "blocked": s.get("blocked"),
                            "source": s.get("source") or {},
                            "endpoints": s.get("endpoints") or [],
                            "sub_services": [{"name": x.get("name") or "", "status": x.get("status") or "",
                                              "image": x.get("image") or "", "port": x.get("port")}
                                             for x in (s.get("subServices") or [])],
                            "limits": s.get("limits") or {},
                        }
                        ws["services"].append(svc)
                        item["apps"].append(dict(svc, ws=ws["slug"]))
                    item["workspaces"].append(ws)
            else:
                em = (j.get("error") or {}) if isinstance(j, dict) else {}
                item["error"] = em.get("message") or (err or f"HTTP {code}")
            base["accounts"].append(item)
        base["ok"] = any_ok
        if not any_ok:
            base["error"] = "Cloady API 不可用"
        return base
    if force:
        _status_cache.pop("cloady", None)
    return _cached("cloady", 20, probe)


def cloady_op(acc, ws, app, action, env="production", region=""):
    """Cloady 应用操作：start / stop / restart(=redeploy)。"""
    q = "?env=" + (env or "production")
    if region:
        q += "&region=" + region
    path = "/workspaces/%s/apps/%s" % (ws, app)
    if action == "start":
        code, j, err = _cloady_req(acc, "PATCH", path + q, {"status": "running"}, timeout=45)
    elif action == "stop":
        code, j, err = _cloady_req(acc, "PATCH", path + q, {"status": "stopped"}, timeout=45)
    elif action in ("restart", "redeploy"):
        code, j, err = _cloady_req(acc, "POST", path + "/redeploy" + q, None, timeout=60)
    else:
        return {"ok": False, "error": "不支持的操作：" + str(action)}
    _status_cache.pop("cloady", None)
    if code in (200, 201, 202):
        st = ""
        if isinstance(j, dict):
            a = j.get("app") or j
            st = a.get("status") or ""
        return {"ok": True, "status": st or "已提交", "raw": j}
    em = (j.get("error") or {}) if isinstance(j, dict) else {}
    return {"ok": False, "error": em.get("message") or (err or f"HTTP {code}")}


def cloady_logs(acc, ws, app, svc, env="production", region="", tail=200):
    q = "?env=" + (env or "production")
    if region:
        q += "&region=" + region
    code, j, err = _cloady_req(acc, "GET", "/workspaces/%s/apps/%s/services/%s/logs%s" % (ws, app, svc, q), timeout=40)
    if code == 200 and isinstance(j, dict):
        txt = j.get("logs") or ""
        lines = txt.splitlines()
        if tail and len(lines) > tail:
            txt = "\n".join(lines[-tail:])
        return {"ok": True, "container": j.get("container") or svc, "state": j.get("state") or "", "logs": txt}
    em = (j.get("error") or {}) if isinstance(j, dict) else {}
    return {"ok": False, "error": em.get("message") or (err or f"HTTP {code}"), "logs": ""}


def cloady_exec(acc, ws, app, component, command, timeout_s=30, env="production", region=""):
    q = "?env=" + (env or "production")
    if region:
        q += "&region=" + region
    ms = min(300000, max(1000, int(timeout_s or 30) * 1000))
    code, j, err = _cloady_req(acc, "POST", "/workspaces/%s/apps/%s/exec%s" % (ws, app, q),
                               {"component": component, "command": command, "timeoutMs": ms}, timeout=int(timeout_s or 30) + 20)
    if code == 200 and isinstance(j, dict):
        return {"ok": True, "error": "", "output": j.get("output") or "", "rc": j.get("exit"),
                "timed_out": bool(j.get("timedOut")), "truncated": bool(j.get("truncated")), "stderr": ""}
    em = (j.get("error") or {}) if isinstance(j, dict) else {}
    return {"ok": False, "error": em.get("message") or (err or f"HTTP {code}"), "output": "", "stderr": "", "rc": None}
