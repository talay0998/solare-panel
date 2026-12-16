#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cloudflare.py —— Solare 面板 Cloudflare 多账号管理后端。

数据来源：~/.config/cloudflare/accounts.ini（600 权限，不随代码提交）。
所有请求走容器内 /usr/bin/curl（与 tools.py 一致，避免 urllib 被 CDN 拦截）。
只读账户资料 + zones / DNS / Workers / R2 / D1 概览；DNS 增删改需显式调用。
"""
import configparser
import json
import os
import subprocess
import time

BASE_DIR = os.environ.get("SOLARE_BASE_DIR", "/home/container")
CF_CONF = os.environ.get("CF_ACCOUNTS_INI", os.path.join(BASE_DIR, ".config", "cloudflare", "accounts.ini"))
CF_API = "https://api.cloudflare.com/client/v4"

_cache = {}


def _load_accounts():
    """返回 [{name,email,account_id,api_token,global_key,note,r2...}]，token 仅内存使用不回显。"""
    cp = configparser.ConfigParser()
    out = []
    try:
        cp.read(CF_CONF, encoding="utf-8")
    except Exception:
        return out
    for sec in cp.sections():
        d = dict(cp.items(sec))
        out.append({
            "name": sec,
            "email": d.get("email", ""),
            "account_id": d.get("account_id", ""),
            "api_token": d.get("api_token", ""),
            "global_key": d.get("global_key", ""),
            "note": d.get("note", ""),
            "r2_access_key_id": d.get("r2_access_key_id", ""),
            "r2_secret": d.get("r2_secret_access_key", ""),
            "r2_endpoint": d.get("r2_endpoint", ""),
        })
    return out


ACCOUNTS = _load_accounts()


def _curl(path, token, method="GET", body=None, timeout=30):
    args = ["curl", "-sS", "-m", str(timeout), "-w", "\n%{http_code}",
            "-X", method, CF_API + path,
            "-H", "Authorization: Bearer " + token,
            "-H", "Content-Type: application/json"]
    if body is not None:
        args += ["--data", json.dumps(body, ensure_ascii=False)]
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout + 8)
    except Exception as e:
        return 0, None, str(e)[:200]
    out = p.stdout or b""
    err = (p.stderr or b"").decode("utf-8", "replace").strip()
    if out.endswith(b"\n000"):
        return 0, None, err or "curl http 000"
    body_b, _, code_b = out.rpartition(b"\n")
    try:
        code = int(code_b.strip())
    except Exception:
        return 0, None, (out[:200]).decode("utf-8", "replace")
    try:
        return code, json.loads(body_b.decode("utf-8", "replace")), err
    except Exception:
        return code, None, err or "non-json response"


def _acc(name):
    for a in ACCOUNTS:
        if a["name"] == name:
            return a
    return None


def _cached(key, ttl, fn):
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < ttl:
        return hit[1]
    val = fn()
    _cache[key] = (now, val)
    return val


def verify_token(name):
    """验证 token 有效性，返回账号身份与权限。"""
    a = _acc(name)
    if not a or not a["api_token"]:
        return {"ok": False, "error": "账号或 token 不存在"}
    code, data, err = _curl("/user/tokens/verify", a["api_token"], timeout=20)
    if code == 200 and data and data.get("success"):
        r = data.get("result") or {}
        return {"ok": True, "status": r.get("status"), "expires": r.get("expires_on"),
                "permissions": r.get("permissions", [])}
    return {"ok": False, "error": (data or {}).get("errors", [{}])[0].get("message") if data else err}


def overview(name, force=False):
    """单账号概览：zones 数、workers 数、R2 bucket 数、D1 库数。"""
    a = _acc(name)
    if not a:
        return {"ok": False, "error": "账号不存在"}
    if not force:
        hit = _cache.get("ov:" + name)
        if hit and time.time() - hit[0] < 120:
            return hit[1]

    def load():
        tok = a["api_token"]
        aid = a["account_id"]
        res = {"ok": True, "name": name, "email": a["email"], "account_id": aid, "note": a["note"]}
        # zones
        code, d, _ = _curl("/zones?per_page=50", tok, timeout=25)
        zones = (d or {}).get("result") or [] if code == 200 else []
        res["zones"] = len(zones)
        res["zone_list"] = [{"id": z.get("id"), "name": z.get("name"), "status": z.get("status"),
                             "paused": z.get("paused"), "plan": ((z.get("plan") or {}).get("name"))} for z in zones]
        # workers
        code, d, _ = _curl(f"/accounts/{aid}/workers/scripts", tok, timeout=25)
        ws = (d or {}).get("result") or [] if code == 200 else []
        res["workers"] = len(ws)
        res["worker_list"] = [{"id": w.get("id"), "name": w.get("name"),
                               "modified": w.get("modified_on")} for w in ws]
        # R2 buckets
        code, d, _ = _curl(f"/accounts/{aid}/r2/buckets", tok, timeout=25)
        bk = (d or {}).get("result", {}).get("buckets") or [] if code == 200 else []
        res["r2_buckets"] = len(bk)
        # D1 databases
        code, d, _ = _curl(f"/accounts/{aid}/d1/database", tok, timeout=25)
        d1 = (d or {}).get("result") or [] if code == 200 else []
        res["d1_databases"] = len(d1)
        return res

    res = load()
    _cache["ov:" + name] = (time.time(), res)
    return res


def all_overview(force=False):
    return [overview(a["name"], force) for a in ACCOUNTS]


def zones(name):
    a = _acc(name)
    if not a:
        return []
    code, d, _ = _curl("/zones?per_page=50", a["api_token"], timeout=25)
    if code != 200 or not d:
        return []
    return [{"id": z.get("id"), "name": z.get("name"), "status": z.get("status"),
             "paused": z.get("paused"), "plan": ((z.get("plan") or {}).get("name")),
             "ns": z.get("name_servers") or [], "original": z.get("original_name_servers") or []}
            for z in (d.get("result") or [])]


def dns_records(name, zone_id):
    a = _acc(name)
    if not a:
        return []
    code, d, _ = _curl(f"/zones/{zone_id}/dns_records?per_page=100", a["api_token"], timeout=25)
    if code != 200 or not d:
        return []
    return [{"id": r.get("id"), "type": r.get("type"), "name": r.get("name"),
             "content": r.get("content"), "ttl": r.get("ttl"), "proxied": r.get("proxied"),
             "priority": r.get("priority")} for r in (d.get("result") or [])]


def dns_add(name, zone_id, rtype, rname, content, ttl=1, proxied=False, priority=None):
    a = _acc(name)
    if not a:
        return {"ok": False, "error": "账号不存在"}
    body = {"type": rtype, "name": rname, "content": content, "ttl": ttl, "proxied": bool(proxied)}
    if rtype.upper() == "MX" and priority is not None:
        body["priority"] = int(priority)
    code, d, err = _curl(f"/zones/{zone_id}/dns_records", a["api_token"], method="POST", body=body, timeout=25)
    if code in (200, 201) and d and d.get("success"):
        return {"ok": True, "id": (d.get("result") or {}).get("id")}
    return {"ok": False, "error": ((d or {}).get("errors") or [{}])[0].get("message") if d else err}


def dns_delete(name, zone_id, record_id):
    a = _acc(name)
    if not a:
        return {"ok": False, "error": "账号不存在"}
    code, d, err = _curl(f"/zones/{zone_id}/dns_records/{record_id}", a["api_token"], method="DELETE", timeout=25)
    if code == 200 and d and d.get("success"):
        return {"ok": True}
    return {"ok": False, "error": ((d or {}).get("errors") or [{}])[0].get("message") if d else err}


def purge_cache(name, zone_id):
    a = _acc(name)
    if not a:
        return {"ok": False, "error": "账号不存在"}
    code, d, err = _curl(f"/zones/{zone_id}/purge_cache", a["api_token"], method="POST",
                         body={"purge_everything": True}, timeout=25)
    if code == 200 and d and d.get("success"):
        return {"ok": True}
    return {"ok": False, "error": ((d or {}).get("errors") or [{}])[0].get("message") if d else err}


def mask_account(a):
    """给前端展示用，永不包含 token。"""
    tok = a.get("api_token", "")
    masked = (tok[:6] + "••••" + tok[-4:]) if len(tok) > 12 else ("••••" if tok else "")
    return {"name": a["name"], "email": a["email"], "account_id": a["account_id"],
            "note": a["note"], "token": masked, "has_r2": bool(a.get("r2_access_key_id"))}
