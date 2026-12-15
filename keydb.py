#!/usr/bin/env python3
"""keydb — 临时密钥库（Turso / libSQL），用于从容器配置中收集并集中保存敏感键值。

用法:
  keydb sync                 # 从本机配置收集密钥并 upsert 到 Turso 表 app_secrets
  keydb list                 # 列出条目（仅显示名称/来源/更新时间，不显示值）
  keydb get <name>           # 显示单个值
  keydb set <name> <value>   # 手动写入/更新
  keydb del <name>           # 删除
环境变量: TURSO_DB_URL, TURSO_DB_TOKEN（默认读取 ~/.config/turso/keydb.json）
"""
import json, os, re, sys, time, urllib.request

HOME = os.path.expanduser("~")
CFG = os.path.join(HOME, ".config/turso/keydb.json")


def _cfg():
    url = os.environ.get("TURSO_DB_URL")
    tok = os.environ.get("TURSO_DB_TOKEN")
    if not (url and tok):
        try:
            d = json.load(open(CFG))
            url = url or d.get("url")
            tok = tok or d.get("token")
        except Exception:
            pass
    if not (url and tok):
        raise SystemExit("missing TURSO_DB_URL/TURSO_DB_TOKEN")
    return url.rstrip("/"), tok


def sql(stmts):
    """stmts: list of (sql, args) where args are python values (str/int/None)."""
    url, tok = _cfg()
    reqs = []
    for s, args in stmts:
        stmt = {"sql": s}
        if args:
            stmt["args"] = [{"type": "null" if a is None else "text", "value": None if a is None else str(a)} for a in args]
        reqs.append({"type": "execute", "stmt": stmt})
    body = json.dumps({"requests": reqs}).encode()
    req = urllib.request.Request(url + "/v2/pipeline", data=body,
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode())
    out = []
    for res in d.get("results", []):
        if res.get("type") == "error":
            raise RuntimeError(str(res.get("error")))
        rr = res.get("response", {}).get("result", {})
        cols = [c.get("name") for c in rr.get("cols", [])]
        rows = [[c.get("value") for c in row] for row in rr.get("rows", [])]
        out.append((cols, rows))
    return out


DDL = ("CREATE TABLE IF NOT EXISTS app_secrets ("
       "name TEXT PRIMARY KEY, value TEXT NOT NULL, source TEXT, note TEXT, updated_at TEXT)")


def _load_env(path):
    d = {}
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return d


def collect():
    items = []  # (name, value, source, note)
    # 1) panel config
    cfg_path = os.path.join(HOME, ".panel/config.json")
    try:
        cfg = json.load(open(cfg_path, encoding="utf-8"))
    except Exception:
        cfg = {}
    secret_fields = {
        "github_client_secret": "GitHub OAuth Client Secret",
        "gitee_client_secret": "Gitee OAuth Client Secret",
        "google_client_secret": "Google OAuth Client Secret",
        "github_client_id": "GitHub OAuth Client ID",
        "gitee_client_id": "Gitee OAuth Client ID",
        "google_client_id": "Google OAuth Client ID",
        "pass_hash": "面板登录密码哈希",
        "pass_salt": "面板登录密码盐",
        "session_key": "面板会话签名密钥",
        "totp_secret": "面板两步验证 TOTP 密钥",
        "gpu_token": "GPU 队列访问令牌",
    }
    for k, note in secret_fields.items():
        v = cfg.get(k)
        if isinstance(v, str) and v:
            items.append(("panel." + k, v, "~/.panel/config.json", note))
    # 2) ~/.env
    env = _load_env(os.path.join(HOME, ".env"))
    for k, v in env.items():
        if v:
            items.append(("env." + k, v, "~/.env", ""))
    # 3) gh cli token
    try:
        txt = open(os.path.join(HOME, ".config/gh/hosts.yml"), encoding="utf-8").read()
        m = re.search(r"oauth_token:\s*(\S+)", txt)
        if m:
            items.append(("gh.oauth_token", m.group(1), "~/.config/gh/hosts.yml", "GitHub CLI (talay0998)"))
    except Exception:
        pass
    # 4) optional extra env keys
    for k in ("GITEE_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(k):
            items.append(("env." + k, os.environ[k], "process env", ""))
    return items


def cmd_sync():
    items = collect()
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    stmts = [(DDL, None)]
    for name, val, src, note in items:
        stmts.append(("INSERT INTO app_secrets(name,value,source,note,updated_at) VALUES(?,?,?,?,?) "
                      "ON CONFLICT(name) DO UPDATE SET value=excluded.value, source=excluded.source, "
                      "note=excluded.note, updated_at=excluded.updated_at",
                      [name, val, src, note, now]))
    sql(stmts)
    print("synced", len(items), "secrets")
    for c, rows in sql([("SELECT name, source, updated_at FROM app_secrets ORDER BY name", None)]):
        for r in rows:
            print(" ", r[0], "|", r[1], "|", r[2])


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else "list"
    if cmd == "sync":
        cmd_sync()
    elif cmd == "list":
        for c, rows in sql([("SELECT name, source, note, updated_at, length(value) FROM app_secrets ORDER BY name", None)]):
            for r in rows:
                print(f"{r[0]:34s} len={r[4]:<4} {r[1]:26s} {r[3]}  {r[2] or ''}")
    elif cmd == "get":
        for c, rows in sql([("SELECT value FROM app_secrets WHERE name=?", [a[1]])]):
            print(rows[0][0] if rows else "NOT_FOUND")
    elif cmd == "set":
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        sql([(DDL, None),
             ("INSERT INTO app_secrets(name,value,source,note,updated_at) VALUES(?,?,?,?,?) "
              "ON CONFLICT(name) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
              [a[1], a[2], "manual", "", now])])
        print("set", a[1])
    elif cmd == "del":
        sql([("DELETE FROM app_secrets WHERE name=?", [a[1]])])
        print("deleted", a[1])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
