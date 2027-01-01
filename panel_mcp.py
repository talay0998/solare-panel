#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""panel_mcp.py —— Solare 面板 MCP 服务（Streamable HTTP，127.0.0.1:8765，公网 https://mcp.example.com/mcp）。

鉴权：Authorization: Bearer <token> 或 X-MCP-Token: <token> 或 ?token=<token>
配置：/home/container/.panel/mcp.json  → {"token": "...", "port": 8765}
"""
import json
import os
import sys

HOME = "/home/container"
sys.path.insert(0, HOME)
sys.path.insert(0, os.path.join(HOME, "pylib"))
sys.path.insert(0, os.path.join(HOME, ".local", "pylib_mcp"))

import notify  # noqa: E402
from mcp.server.fastmcp import FastMCP  # noqa: E402

CONF_PATH = os.path.join(HOME, ".panel", "mcp.json")
SSH_HOSTS_PATH = os.path.join(HOME, ".panel", "ssh_hosts.json")
CONTAINERS = {
    "xxxxxxxx": "solar-account3",
    "xxxxxxxx": "tidal-current",
}


def _conf():
    try:
        with open(CONF_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _targets():
    out = {}
    try:
        with open(SSH_HOSTS_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        raw = {}
    for sid, cfg in raw.items():
        out[sid] = {"id": sid, "name": CONTAINERS.get(sid, sid), "host": cfg.get("host"), "port": int(cfg.get("port") or 22), "user": cfg.get("user")}
        out[CONTAINERS.get(sid, sid)] = sid
    return out, raw


def _resolve(target):
    idx, raw = _targets()
    sid = idx.get(target) or idx.get(str(target).lower())
    if not sid or sid not in raw:
        raise ValueError("未知目标 %r，可用：%s" % (target, ", ".join(sorted({v["name"] for k, v in idx.items() if isinstance(v, dict)}))))
    return sid, raw[sid], CONTAINERS.get(sid, sid)


def _ssh(target):
    import paramiko
    sid, cfg, name = _resolve(target)
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(cfg["host"], port=int(cfg["port"]), username=cfg["user"], password=cfg["password"],
              timeout=15, banner_timeout=15, auth_timeout=15, allow_agent=False, look_for_keys=False)
    return c, sid, cfg, name


mcp = FastMCP("solare-panel")
try:
    mcp.settings.transport_security.enable_dns_rebinding_protection = False
except Exception:
    pass


@mcp.tool()
def list_targets() -> dict:
    """列出可管理的容器（SSH 直连目标）与通知通道状态。"""
    _, raw = _targets()
    items = []
    for sid, cfg in raw.items():
        items.append({"target": CONTAINERS.get(sid, sid), "id": sid, "ssh": "%s@%s:%s" % (cfg.get("user"), cfg.get("host"), cfg.get("port"))})
    return {"containers": items, "notify": notify.status()}


@mcp.tool()
def container_exec(target: str, command: str, timeout: int = 45) -> dict:
    """在指定容器内执行 shell 命令（target: tidal-current / solar-account3），返回退出码与输出。"""
    c = None
    try:
        c, sid, cfg, name = _ssh(target)
        _in, out, err = c.exec_command(command, timeout=max(5, min(300, int(timeout))))
        o = out.read().decode("utf-8", "replace")
        e = err.read().decode("utf-8", "replace")
        rc = out.channel.recv_exit_status()
        return {"ok": True, "target": name, "rc": rc, "stdout": o[-12000:], "stderr": e[-4000:]}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


@mcp.tool()
def list_files(target: str, path: str = "/") -> dict:
    """列出容器内某个目录（经 SFTP）。"""
    c = None
    try:
        c, sid, cfg, name = _ssh(target)
        sf = c.open_sftp()
        import stat as st
        rows = []
        for a in sf.listdir_attr(path or "/"):
            rows.append({"name": a.filename, "dir": st.S_ISDIR(a.st_mode or 0), "size": a.st_size or 0})
        rows.sort(key=lambda x: (not x["dir"], x["name"].lower()))
        sf.close()
        return {"ok": True, "target": name, "path": path, "entries": rows[:300]}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


@mcp.tool()
def read_file(target: str, path: str, max_chars: int = 20000) -> dict:
    """读取容器内文本文件内容（经 SFTP，默认最多 20000 字符）。"""
    c = None
    try:
        c, sid, cfg, name = _ssh(target)
        sf = c.open_sftp()
        with sf.open(path, "rb") as f:
            data = f.read(max(1024, min(400000, int(max_chars) * 4)))
        sf.close()
        binary = b"\x00" in data[:1024]
        txt = "" if binary else data.decode("utf-8", "replace")[:int(max_chars)]
        return {"ok": True, "target": name, "path": path, "binary": binary, "content": txt}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


@mcp.tool()
def send_notification(title: str, message: str, level: str = "info") -> dict:
    """通过已配置的通知通道（企业微信 / 飞书 / Gotify）发送一条通知。"""
    return {"ok": True, "results": notify.send_all(title, message, level=level)}


@mcp.tool()
def gotify_recent(limit: int = 5) -> dict:
    """读取 Gotify 最近收到的通知。"""
    return notify.gotify_messages(limit)


@mcp.tool()
def sandbox_exec(platform: str, ref: str, command: str, timeout: int = 60) -> dict:
    """在沙盒平台执行命令（platform: instabox 或 freestyle；ref: 机器 ID / VM slug）。"""
    try:
        import tools
    except Exception as ex:
        return {"ok": False, "error": "加载 tools.py 失败：%s" % ex}
    p = (platform or "").lower()
    if p in ("instabox", "ib"):
        r = tools.instabox_exec(ref, command, timeout_s=max(5, min(600, int(timeout))))
    elif p in ("freestyle", "fs"):
        r = tools.freestyle_exec(ref, command, timeout_ms=max(5000, min(600000, int(timeout) * 1000)))
    else:
        return {"ok": False, "error": "platform 只支持 instabox / freestyle"}
    if not r.get("ok"):
        return {"ok": False, "error": r.get("error") or "执行失败"}
    return {"ok": True, "rc": r.get("statusCode"), "stdout": (r.get("stdout") or "")[-8000:], "stderr": (r.get("stderr") or "")[-2000:]}


@mcp.tool()
def write_file(target: str, path: str, content: str, append: bool = False) -> dict:
    """写入/追加文本文件到容器（经 SFTP，UTF-8）。自动创建缺失的父目录。"""
    c = None
    try:
        c, sid, cfg, name = _ssh(target)
        sf = c.open_sftp()
        p = "/" + str(path or "").lstrip("/")
        parts = [x for x in p.split("/") if x]
        cur = ""
        for d in parts[:-1]:
            cur += "/" + d
            try:
                sf.stat(cur)
            except IOError:
                sf.mkdir(cur)
        data = (content or "").encode("utf-8")
        with sf.open(p, "ab" if append else "wb") as f:
            f.write(data)
        st = sf.stat(p)
        sf.close()
        return {"ok": True, "target": name, "path": p, "bytes": len(data), "size": st.st_size}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


@mcp.tool()
def make_dir(target: str, path: str) -> dict:
    """在容器内创建目录（递归，经 SFTP）。"""
    c = None
    try:
        c, sid, cfg, name = _ssh(target)
        sf = c.open_sftp()
        p = "/" + str(path or "").lstrip("/")
        cur = ""
        for d in [x for x in p.split("/") if x]:
            cur += "/" + d
            try:
                sf.stat(cur)
            except IOError:
                sf.mkdir(cur)
        sf.close()
        return {"ok": True, "target": name, "path": p}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


@mcp.tool()
def move_path(target: str, src: str, dst: str) -> dict:
    """移动或重命名容器内的文件/目录（经 SFTP rename）。"""
    c = None
    try:
        c, sid, cfg, name = _ssh(target)
        sf = c.open_sftp()
        s = "/" + str(src or "").lstrip("/")
        d = "/" + str(dst or "").lstrip("/")
        sf.rename(s, d)
        sf.close()
        return {"ok": True, "target": name, "from": s, "to": d}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


@mcp.tool()
def delete_path(target: str, path: str) -> dict:
    """删除容器内的单个文件或空目录（路径不能是根目录）。"""
    c = None
    try:
        p = "/" + str(path or "").lstrip("/")
        if p in ("/", ""):
            return {"ok": False, "error": "拒绝删除根目录"}
        c, sid, cfg, name = _ssh(target)
        sf = c.open_sftp()
        import stat as st
        attr = sf.stat(p)
        if st.S_ISDIR(attr.st_mode or 0):
            sf.rmdir(p)
            kind = "dir"
        else:
            sf.remove(p)
            kind = "file"
        sf.close()
        return {"ok": True, "target": name, "path": p, "kind": kind}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}
    finally:
        try:
            c and c.close()
        except Exception:
            pass


def _local(cmd, timeout=60):
    import subprocess
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return {"rc": r.returncode, "stdout": (r.stdout or "")[-6000:], "stderr": (r.stderr or "")[-2000:]}
    except Exception as ex:
        return {"rc": -1, "stdout": "", "stderr": str(ex)[:300]}


@mcp.tool()
def list_solare(account: str = "") -> dict:
    """查询 Solare 账号下的容器列表（含状态/规格/是否挂起）。account 可留空查全部账号。"""
    try:
        import tools
    except Exception as ex:
        return {"ok": False, "error": "加载 tools.py 失败：%s" % ex}
    accs = [account] if account else list(tools.SOLARE_ACCOUNTS.keys())
    out = {}
    for acc in accs:
        try:
            r = tools.solare_overview(acc, force=True)
        except Exception as ex:
            out[acc] = {"ok": False, "error": str(ex)[:200]}
            continue
        servers = []
        for x in (r.get("servers") or []):
            servers.append({"id": x.get("id"), "name": x.get("name"), "identifier": x.get("identifier"),
                            "state": x.get("state"), "suspended": x.get("suspended"), "egg": x.get("egg"),
                            "cpu": x.get("cpu"), "ram": x.get("ram"), "disk": x.get("disk")})
        out[acc] = {"ok": bool(r.get("ok")), "error": r.get("error") or "", "plan": r.get("plan"),
                    "servers": servers}
    return {"ok": True, "accounts": out}


@mcp.tool()
def solare_power(account: str, server: str, signal: str, confirm: bool = False) -> dict:
    """控制 Solare 容器电源：signal 为 start / restart / stop / kill；server 可填容器 id、identifier 或名称。必须传 confirm=True 才执行。"""
    if confirm is not True:
        return {"ok": False, "need_confirm": True,
                "error": "电源操作需要确认：请传 confirm=True 后再执行"}
    try:
        import tools
    except Exception as ex:
        return {"ok": False, "error": "加载 tools.py 失败：%s" % ex}
    if signal not in ("start", "restart", "stop", "kill"):
        return {"ok": False, "error": "signal 仅支持 start / restart / stop / kill"}
    return tools.solare_power(account, server, signal)


@mcp.tool()
def panel_status() -> dict:
    """查看 tidal-current 上面板/MCP/Gotify/SSH/隧道进程和本地端口健康状态。"""
    import socket
    procs = {}
    for key, pat in (("panel", "panel_v[2].py"), ("mcp", "panel_mcp[.]py"),
                     ("gotify", "bin/gotify"), ("ssh", "ssh_server[.]py"),
                     ("cloudflared", "cloudflared")):
        r = _local("pgrep -f '%s' | wc -l" % pat, timeout=10)
        try:
            procs[key] = int((r.get("stdout") or "0").strip() or 0)
        except Exception:
            procs[key] = 0
    ports = {}
    for name, port in (("panel", 8080), ("mcp", 8765), ("gotify", 8090), ("ssh_local", 26000)):
        s = socket.socket()
        s.settimeout(2)
        ports[name] = s.connect_ex(("127.0.0.1", port)) == 0
        s.close()
    return {"ok": True, "processes": procs, "ports": ports}


@mcp.tool()
def read_logs(name: str = "panel", lines: int = 80) -> dict:
    """读取容器内服务日志尾部。name: panel / mcp / gotify / boot / services。"""
    files = {
        "panel": "/home/container/.cloudflared/panel.log",
        "mcp": "/home/container/.panel/mcp.log",
        "gotify": "/home/container/.gotify/gotify.log",
        "boot": "/home/container/.ts/boot.log",
        "services": "/home/container/.panel/services.log",
    }
    p = files.get((name or "panel").lower())
    if not p:
        return {"ok": False, "error": "name 仅支持 panel / mcp / gotify / boot / services"}
    try:
        n = max(1, min(500, int(lines)))
    except Exception:
        n = 80
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            buf = f.readlines()[-n:]
        return {"ok": True, "name": name, "path": p, "lines": len(buf), "content": "".join(buf)[-20000:]}
    except Exception as ex:
        return {"ok": False, "error": str(ex)[:300]}


@mcp.tool()
def restart_service(name: str) -> dict:
    """重启容器内服务。name: panel / gotify / mcp。"""
    n = (name or "").strip().lower()
    if n == "panel":
        return _local("bash /home/container/.ts/restart_panel.sh", timeout=60)
    if n == "gotify":
        r = _local("for p in $(pgrep -x gotify); do kill $p; done; sleep 2; setsid nohup /home/container/.panel/start_services.sh >> /home/container/.panel/services.log 2>&1 < /dev/null & sleep 3; pgrep -x gotify | head -1", timeout=30)
        return r
    if n == "mcp":
        return _local("setsid nohup bash -c 'sleep 2; for p in $(pgrep -f \"panel_mcp[.]py\"); do kill $p; done; sleep 1; cd /home/container; setsid nohup python3 /home/container/panel_mcp.py >> /home/container/.panel/mcp.log 2>&1 < /dev/null &' >> /home/container/.panel/services.log 2>&1 < /dev/null & echo scheduled", timeout=15)
    return {"ok": False, "error": "name 仅支持 panel / gotify / mcp"}


@mcp.tool()
def sandbox_list(platform: str = "") -> dict:
    """列出沙盒（platform: instabox / freestyle，留空则两者都列）。"""
    try:
        import tools
    except Exception as ex:
        return {"ok": False, "error": "加载 tools.py 失败：%s" % ex}
    p = (platform or "").lower()
    out = {}
    if p in ("", "instabox", "ib"):
        try:
            r = tools.instabox_status(force=True)
            ms = []
            for m in (r.get("machines") or []):
                ms.append({k: m.get(k) for k in ("id", "name", "state", "vcpus", "memMib", "diskGib") if k in m})
            out["instabox"] = {"ok": bool(r.get("ok")), "error": r.get("error") or "", "machines": ms}
        except Exception as ex:
            out["instabox"] = {"ok": False, "error": str(ex)[:200]}
    if p in ("", "freestyle", "fs"):
        try:
            r = tools.freestyle_status(force=True)
            vms = []
            for v in (r.get("vms") or []):
                vms.append({k: v.get(k) for k in ("id", "slug", "name", "state", "cpu", "memory", "storage") if k in v})
            out["freestyle"] = {"ok": bool(r.get("ok")), "error": r.get("error") or "", "vms": vms}
        except Exception as ex:
            out["freestyle"] = {"ok": False, "error": str(ex)[:200]}
    return {"ok": True, "platforms": out}


@mcp.tool()
def sandbox_action(platform: str, ref: str, action: str) -> dict:
    """控制沙盒：platform=instabox 支持 start/resume/suspend/stop/delete；platform=freestyle 支持 start/pause/delete。"""
    try:
        import tools
    except Exception as ex:
        return {"ok": False, "error": "加载 tools.py 失败：%s" % ex}
    p = (platform or "").lower()
    if p in ("instabox", "ib"):
        return tools.instabox_action(ref, action)
    if p in ("freestyle", "fs"):
        return tools.freestyle_action(ref, action)
    return {"ok": False, "error": "platform 只支持 instabox / freestyle"}



# ============================================================ 面板目标机 / Solare 服务器（与 panel_v3 对齐）
# targets 与 panel_v3 固定清单一致：local 本机 enabled；远程默认 disabled 并说明原因；
# ~/.panel/targets.json（600）填 {id:{host,port,user,key_path}} 或 password_enc
# （panel_v3 encrypt_pw 同机制）后启用走 paramiko。明文 password 不支持。
# 密钥文件保护与面板一致：只显示名字，禁止列密钥目录内容之外的读取类操作。
import posixpath as _posixpath
import re as _re
import shlex as _shlex

_PANEL_FIXED_TARGETS = [
    {"id": "local", "label": "本机 tidal-current", "kind": "local",
     "reason": "", "note": "当前容器（account4 账号），终端/文件直接操作本机"},
    {"id": "solare-deepseek-harness", "label": "Solare deepseek-harness", "kind": "ssh",
     "reason": "SSH 未授权/端口拒绝",
     "note": "account1 容器，SSH 22 端口拒绝连接；配好 SSH 后在 targets.json 填 host/port/user/key_path 启用"},
    {"id": "solare-opencode", "label": "Solare opencode", "kind": "ssh",
     "reason": "容器钥匙未授权",
     "note": "account2 容器，容器内钥匙未被授权；授权后在 targets.json 填 host/port/user/key_path 启用"},
    {"id": "solare-account3", "label": "Solare account3", "kind": "ssh",
     "reason": "账号密码待填写且 SSH 不可达",
     "note": "account3 账号密码还没填（账号页编辑填写），且 SSH 不可达；配好后在 targets.json 填 key_path 启用"},
    {"id": "shanghai", "label": "上海服务器", "kind": "ssh",
     "reason": "Tailscale SSH 需额外认证",
     "note": "经 Tailscale 可达，但 Tailscale SSH 要求额外 check 认证；改用普通 SSH key 后在 targets.json 配置启用"},
    {"id": "hongkong", "label": "香港服务器", "kind": "ssh",
     "reason": "Tailscale SSH 需额外认证",
     "note": "经 Tailscale 可达，但 Tailscale SSH 要求额外 check 认证；改用普通 SSH key 后在 targets.json 配置启用"},
    {"id": "windows", "label": "Windows 电脑", "kind": "ssh",
     "reason": "钥匙不在容器需配置",
     "note": "Windows 私钥只在 Muse 本机，不复制进容器；如需启用，请在容器内生成专用 key 并授权到 Windows，再在 targets.json 填 key_path"},
]
_PANEL_SECRET_RE = _re.compile(
    r"(^\.env($|\.)|config\.json$|credentials|secret|token|\.pem$|\.key$|id_rsa|id_ed25519|"
    r"authorized_keys|cert\.pem$|passw|INITIAL_PASSWORD|\.p12$|\.pfx$)", _re.I)
_PANEL_SECRET_DIRS = {".ssh", ".cloudflared", ".ts", ".gnupg", ".aws"}
_PANEL_TERM_COMMANDS = {
    "ps": ["ps", "-eo", "pid,etimes,%cpu,%mem,args"],
    "df": ["df", "-h"], "free": ["free", "-m"], "uptime": ["uptime"],
    "whoami": ["whoami"], "date": ["date"], "hostname": ["hostname"],
    "ss": ["ss", "-tlnp"], "ls": None,
}


def _panel_decrypt_pw(enc):
    """与 panel_v3 decrypt_pw 同机制（config session_key 派生），仅服务端内存使用。"""
    if not enc:
        return ""
    try:
        import base64, hashlib, hmac
        with open(os.path.join(HOME, ".panel", "config.json"), encoding="utf-8") as f:
            conf = json.load(f)
        key = hashlib.sha256(
            ("solare-accounts:" + str(conf.get("session_key", ""))).encode()).digest()
        raw = base64.urlsafe_b64decode(str(enc).encode())
        nonce, cipher, tag = raw[:16], raw[16:-16], raw[-16:]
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


def _panel_targets_conf():
    try:
        with open(os.path.join(HOME, ".panel", "targets.json"), encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return {}
    if isinstance(d, dict) and isinstance(d.get("targets"), dict):
        d = d["targets"]
    if not isinstance(d, dict):
        return {}
    return {str(k): v for k, v in d.items() if isinstance(v, dict)}


def _panel_target_cfg(tid, conf):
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
    password = _panel_decrypt_pw(raw.get("password_enc")) if raw.get("password_enc") else ""
    if not host or not user:
        return None, "targets.json 配置不完整（需 host 和 user）"
    if key_path and os.path.isfile(key_path):
        return {"host": host, "port": port, "user": user, "key_path": key_path,
                "password": ""}, ""
    if password:
        return {"host": host, "port": port, "user": user, "key_path": "",
                "password": password}, ""
    if raw.get("password"):
        return None, "targets.json 不支持明文 password，请改用 key_path 或 password_enc"
    if key_path:
        return None, "targets.json 已配置但 key 文件不存在：%s" % key_path
    return None, "targets.json 已配置但缺少 key_path（或 password_enc）"


def _panel_targets():
    conf = _panel_targets_conf()
    out, seen = [], set()
    for t in _PANEL_FIXED_TARGETS:
        seen.add(t["id"])
        item = dict(t)
        item["enabled"] = t["id"] == "local"
        if t["id"] != "local":
            cfg, problem = _panel_target_cfg(t["id"], conf)
            if cfg:
                item["enabled"], item["reason"] = True, ""
                item["note"] = "已通过 targets.json 配置 SSH：%s@%s:%s" % (
                    cfg["user"], cfg["host"], cfg["port"])
            elif problem:
                item["reason"] = problem
        out.append(item)
    for tid, raw in conf.items():
        if tid in seen or tid == "local":
            continue
        cfg, problem = _panel_target_cfg(tid, conf)
        out.append({"id": tid, "label": str(raw.get("label") or tid)[:60], "kind": "ssh",
                    "enabled": bool(cfg),
                    "reason": "" if cfg else (problem or "targets.json 配置不完整"),
                    "note": ("已通过 targets.json 配置 SSH：%s@%s:%s"
                             % (cfg["user"], cfg["host"], cfg["port"])) if cfg
                            else "在 targets.json 填 host/port/user/key_path 后启用"})
    return out


def _panel_resolve_target(target):
    """返回 (tid, cfg, error_dict)。local 时 cfg=None；disabled/未知给明确 error。"""
    tid = str(target or "local").strip() or "local"
    if tid == "local":
        return tid, None, None
    for item in _panel_targets():
        if item["id"] == tid:
            if not item["enabled"]:
                return tid, None, {"ok": False, "target": tid, "enabled": False,
                                   "error": item["reason"] or "该目标未启用"}
            cfg, _ = _panel_target_cfg(tid, _panel_targets_conf())
            if not cfg:
                return tid, None, {"ok": False, "target": tid, "enabled": False,
                                   "error": "该目标配置已失效，请检查 targets.json"}
            return tid, cfg, None
    return tid, None, {"ok": False, "target": tid,
                       "error": "未知目标：%s，可用：%s" % (
                           tid, ", ".join(t["id"] for t in _panel_targets()))}


def _panel_rel(path):
    p = str(path or "").strip()
    if "\x00" in p:
        return None
    if p in ("", ".", "~"):
        return ""
    if p.startswith("~/"):
        p = p[2:]
    elif p.startswith("~") or p.startswith("/"):
        return None
    norm = _posixpath.normpath(p)
    if norm == ".":
        return ""
    if norm == ".." or norm.startswith("../") or "/../" in ("/" + norm + "/"):
        return None
    return norm


def _panel_is_secret_rel(rel):
    if not rel:
        return False
    parts = rel.split("/")
    return any(p in _PANEL_SECRET_DIRS for p in parts) or \
        bool(_PANEL_SECRET_RE.search(parts[-1]))


def _panel_redact(text):
    text = _re.sub(r"(--token\s+)\S+", r"\1***", str(text or ""))
    text = _re.sub(r"(Bearer\s+)[A-Za-z0-9._\-]{8,}", r"\1***", text)
    return text


def _panel_connect(cfg):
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
    client.connect(**kwargs)
    return client


def _panel_alloc_address(alloc):
    items = []
    if isinstance(alloc, list):
        items = [x for x in alloc if isinstance(x, dict)]
    elif isinstance(alloc, dict):
        items = [alloc] if (alloc.get("ip") or alloc.get("port")) else \
            [x for x in alloc.values() if isinstance(x, dict)]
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
    return "%s:%s" % (ip, chosen.get("port")) if ip and chosen.get("port") else ""


@mcp.tool()
def solare_servers(account: str = "") -> dict:
    """查询 Solare 三账号（account1/account2/account4）服务器状态，account3 返回 pending。account 留空查全部，也可填单个账号名。"""
    try:
        import tools
    except Exception as ex:
        return {"ok": False, "error": "加载 tools.py 失败：%s" % ex}
    acc = str(account or "").strip()
    if acc == "account3":
        return {"ok": True, "accounts": {"account3": {
            "ok": False, "pending": True, "servers": [],
            "error": "还没填密码，请在账号页编辑填写"}}}
    if acc and acc not in tools.SOLARE_ACCOUNTS:
        return {"ok": False, "error": "未知账号：%s，可用 account1 / account2 / account4 / account3" % acc}
    accs = [acc] if acc else ["account1", "account2", "account4"]
    out = {}
    for name in accs:
        try:
            r = tools.solare_overview(name, force=True)
        except Exception as ex:
            out[name] = {"ok": False, "error": str(ex)[:200], "servers": []}
            continue
        servers = []
        for x in (r.get("servers") or []):
            entry = {k: x.get(k) for k in
                     ("id", "name", "identifier", "state", "egg", "cpu", "ram", "disk",
                      "liveCpu", "liveRam", "liveDisk", "uptime", "suspended")}
            entry["address"], entry["node"], entry["panel_link"] = "", "", ""
            # 尽力补详情（allocations/node/panel_link），失败不影响状态返回
            try:
                sess, _err = tools._solare_session(name)
                if sess and x.get("id") is not None:
                    st, t = sess["call"]("GET", "/servers/%s" % x["id"],
                                         csrf=sess["csrf"])
                    if st == 200:
                        d = json.loads(t)
                        if isinstance(d, dict):
                            for key in ("server", "data"):
                                if isinstance(d.get(key), dict) and (
                                        "allocations" in d[key] or "panel_link" in d[key]):
                                    merged = dict(d)
                                    merged.update(d[key])
                                    d = merged
                                    break
                            entry["address"] = _panel_alloc_address(d.get("allocations"))
                            node = d.get("node")
                            entry["node"] = str(node.get("name") or node.get("id") or "") \
                                if isinstance(node, dict) else str(node or "")
                            entry["panel_link"] = d.get("panel_link") or d.get("panel_url") or ""
            except Exception:
                pass
            servers.append(entry)
        out[name] = {"ok": bool(r.get("ok")), "error": r.get("error") or "",
                     "plan": r.get("plan") or "", "usage": r.get("usage") or {},
                     "limits": r.get("limits") or {}, "servers": servers}
    if not acc:
        out["account3"] = {"ok": False, "pending": True, "servers": [],
                        "error": "还没填密码，请在账号页编辑填写"}
    return {"ok": True, "accounts": out}


@mcp.tool()
def targets_list() -> dict:
    """列出面板终端/文件目标机（local 本机 + 远程目标 enabled 状态与 disabled 原因）。"""
    return {"ok": True, "targets": _panel_targets()}


@mcp.tool()
def terminal_exec(target: str, command: str) -> dict:
    """在目标机执行只读白名单命令（ps/df/free/uptime/whoami/date/hostname/ss/ls，ls 限 home 相对路径）。target 见 targets_list；disabled 目标明确报错。"""
    tid, cfg, err = _panel_resolve_target(target)
    if err:
        return err
    cmdline = str(command or "").strip()
    if not cmdline or len(cmdline) > 200 or _re.search(r"[;&|<>`$\\\n\r]", cmdline):
        return {"ok": False, "target": tid,
                "error": "命令不允许（白名单只读命令，无管道/重定向）"}
    try:
        parts = _shlex.split(cmdline)
    except Exception:
        return {"ok": False, "target": tid, "error": "命令解析失败"}
    name = parts[0] if parts else ""
    if name not in _PANEL_TERM_COMMANDS:
        return {"ok": False, "target": tid,
                "error": "不在白名单内。可用: %s（ls 可带 home 内相对路径）"
                         % ", ".join(sorted(_PANEL_TERM_COMMANDS))}
    ls_rel = None
    if name == "ls":
        ls_rel = _panel_rel(parts[1] if len(parts) > 1 else "")
        if ls_rel is None:
            return {"ok": False, "target": tid, "error": "ls 路径只能在 home 内（相对路径）"}
        if any(p in _PANEL_SECRET_DIRS for p in ls_rel.split("/") if p):
            return {"ok": False, "target": tid, "error": "密钥目录不允许列出"}
    elif len(parts) > 1:
        return {"ok": False, "target": tid, "error": "该命令不接受参数"}
    if cfg is None:  # local
        import subprocess
        argv = ["ls", "-la", os.path.join(HOME, ls_rel) if ls_rel else HOME] \
            if name == "ls" else list(_PANEL_TERM_COMMANDS[name])
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=15, cwd=HOME)
            text = (r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")
            return {"ok": True, "target": tid, "cmd": cmdline, "rc": r.returncode,
                    "output": _panel_redact(text)[:20000]}
        except Exception as ex:
            return {"ok": False, "target": tid, "error": str(ex)[:300]}
    client = sftp = None
    try:
        client = _panel_connect(cfg)
        sftp = client.open_sftp()
        home = sftp.normalize(".")
        argv = ["ls", "-la", (home.rstrip("/") + ("/" + ls_rel if ls_rel else "")) or "/"] \
            if name == "ls" else list(_PANEL_TERM_COMMANDS[name])
        _in, out, errf = client.exec_command(_shlex.join(argv), timeout=15)
        text = out.read().decode("utf-8", "replace")
        etext = errf.read().decode("utf-8", "replace")
        rc = out.channel.recv_exit_status()
        if etext:
            text += "\n" + etext
        return {"ok": True, "target": tid, "cmd": cmdline, "rc": rc,
                "output": _panel_redact(text)[:20000]}
    except Exception as ex:
        return {"ok": False, "target": tid,
                "error": "远程命令失败：%s: %s" % (type(ex).__name__, str(ex)[:240])}
    finally:
        for c in (sftp, client):
            try:
                c and c.close()
            except Exception:
                pass


@mcp.tool()
def files_list(target: str, path: str = "") -> dict:
    """列出目标机 home 内相对路径目录（密钥文件只显示名字并标 secret）。target 见 targets_list；disabled 目标明确报错。"""
    tid, cfg, err = _panel_resolve_target(target)
    if err:
        return err
    rel = _panel_rel(path)
    if rel is None:
        return {"ok": False, "target": tid,
                "error": "路径不允许（只能浏览 home 内相对路径）"}
    import stat as _stat
    import time as _time
    if cfg is None:  # local
        target_dir = os.path.join(HOME, rel) if rel else HOME
        if not os.path.isdir(target_dir):
            return {"ok": False, "target": tid, "error": "不是目录或不存在"}
        entries = []
        try:
            names = sorted(os.listdir(target_dir),
                           key=lambda n: (not os.path.isdir(os.path.join(target_dir, n)),
                                          n.lower()))
        except Exception as ex:
            return {"ok": False, "target": tid, "error": str(ex)[:300]}
        for name in names[:500]:
            child = (rel + "/" + name) if rel else name
            p = os.path.join(target_dir, name)
            try:
                st = os.lstat(p)
                is_dir = os.path.isdir(p)
                entries.append({"name": name, "dir": is_dir, "path": child,
                                "size": None if is_dir else st.st_size,
                                "mtime": _time.strftime("%Y-%m-%d %H:%M",
                                                        _time.localtime(st.st_mtime)),
                                "secret": _panel_is_secret_rel(child)})
            except Exception:
                entries.append({"name": name, "dir": False, "path": child, "size": None,
                                "mtime": "", "secret": True})
        parent = (_posixpath.dirname(rel) or ".") if rel else None
        return {"ok": True, "target": tid, "path": rel or ".", "parent": parent,
                "entries": entries}
    client = sftp = None
    try:
        client = _panel_connect(cfg)
        sftp = client.open_sftp()
        home = sftp.normalize(".")
        target_dir = (home.rstrip("/") + ("/" + rel if rel else "")) or "/"
        try:
            st = sftp.stat(target_dir)
        except Exception:
            return {"ok": False, "target": tid, "error": "目录不存在"}
        if not _stat.S_ISDIR(st.st_mode or 0):
            return {"ok": False, "target": tid, "error": "不是目录"}
        entries = []
        for a in sftp.listdir_attr(target_dir):
            child = (rel + "/" + a.filename) if rel else a.filename
            is_dir = _stat.S_ISDIR(a.st_mode or 0)
            entries.append({"name": a.filename, "dir": is_dir, "path": child,
                            "size": None if is_dir else a.st_size,
                            "mtime": _time.strftime("%Y-%m-%d %H:%M",
                                                    _time.localtime(a.st_mtime))
                                     if a.st_mtime else "",
                            "secret": _panel_is_secret_rel(child)})
        entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
        parent = (_posixpath.dirname(rel) or ".") if rel else None
        return {"ok": True, "target": tid, "path": rel or ".", "parent": parent,
                "entries": entries[:500]}
    except Exception as ex:
        return {"ok": False, "target": tid,
                "error": "远程列目录失败：%s: %s" % (type(ex).__name__, str(ex)[:240])}
    finally:
        for c in (sftp, client):
            try:
                c and c.close()
            except Exception:
                pass


@mcp.tool()
def openhands_status() -> dict:
    """OpenHands 状态：Cloud 免费沙盒入口（app.all-hands.dev，GitHub 登录，默认 DeepSeek 免费模型，不耗自有网关）+ 本地 CLI（次要，会用自有网关）。"""
    import os, subprocess
    home = os.path.expanduser("~")
    bin_path = os.path.join(home, ".local", "bin", "openhands")
    version = ""
    if os.path.isfile(bin_path):
        try:
            env = dict(os.environ, OPENHANDS_SUPPRESS_BANNER="1")
            r = subprocess.run([bin_path, "--version"], capture_output=True,
                               text=True, timeout=60, cwd=home, env=env)
            for line in ((r.stdout or "") + (r.stderr or "")).splitlines():
                if "OpenHands" in line:
                    version = line.strip()[:120]
                    break
        except Exception:
            pass
    return {"ok": os.path.isfile(bin_path), "installed": os.path.isfile(bin_path),
            "version": version, "model": "openai/free-agent",
            "base_url": "https://llm.example.com/v1",
            "cloud": {"url": "https://app.all-hands.dev",
                      "login": "GitHub github-user",
                      "model": "openhands/deepseek-v4.1-flash (free)",
                      "note": "平台免费沙盒，余额 $0 可用，不耗自有网关；"
                              "本地 CLI 为次要，会用自有网关"},
            "default_workdir": "openhands-workspace"}


@mcp.tool()
def openhands_run(task: str, workdir: str = "openhands-workspace",
                  confirm: bool = False) -> dict:
    """用 OpenHands headless 在 home 内目录执行任务（自动批准，可能改文件）。
    必须 confirm=true；workdir 只限 home 内非隐藏目录名，默认 openhands-workspace。
    模型走免费网关 openai/free-agent，最长 600 秒。"""
    import os, subprocess, time
    if not confirm:
        return {"ok": False, "need_confirm": True,
                "error": "OpenHands headless 会自动批准并可能修改文件，请带 confirm=true"}
    task = str(task or "").strip()[:4000]
    if not task:
        return {"ok": False, "error": "任务不能为空"}
    home = os.path.expanduser("~")
    workdir = str(workdir or "openhands-workspace").strip()
    allowed = [n for n in os.listdir(home)
               if os.path.isdir(os.path.join(home, n)) and not n.startswith(".")]
    if workdir not in allowed and workdir != "openhands-workspace":
        return {"ok": False, "error": "工作目录不在允许列表内"}
    bin_path = os.path.join(home, ".local", "bin", "openhands")
    if not os.path.isfile(bin_path):
        return {"ok": False, "error": "容器里没有安装 OpenHands CLI"}
    try:
        with open(os.path.join(home, ".panel", "llm-gateway.key"),
                  encoding="utf-8") as f:
            key = f.read().strip()
    except Exception:
        key = ""
    if not key:
        return {"ok": False, "error": "免费网关 key 未设置"}
    cwd = os.path.join(home, workdir)
    os.makedirs(cwd, exist_ok=True)
    env = dict(os.environ, OPENHANDS_SUPPRESS_BANNER="1",
               LLM_MODEL="openai/free-agent",
               LLM_BASE_URL="https://llm.example.com/v1", LLM_API_KEY=key)
    started = int(time.time())
    try:
        r = subprocess.run([bin_path, "--headless", "--json",
                            "--override-with-envs", "-t", task],
                           capture_output=True, text=True, timeout=600,
                           cwd=cwd, env=env)
        out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip().replace(key, "***")
        return {"ok": r.returncode == 0, "exit_code": r.returncode,
                "workdir": workdir, "task": task, "output": out[-16000:],
                "seconds": int(time.time()) - started}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "执行超时（600 秒上限）",
                "workdir": workdir, "task": task,
                "seconds": int(time.time()) - started}
    except Exception as ex:
        return {"ok": False, "error": "执行失败：%s" % str(ex)[:300]}



# ---------------------------------------------------------------- Instabox
# 两账号 key 存 ~/.panel/instabox-{google,github}.key（600），运行时读文件
# 注入 INSTABOX_API_KEY 调 CLI，绝不回传 key。exec 只读白名单同面板终端。
_IB_ACCOUNTS = {
    "google": ("Google", "user@example.com", "instabox-google.key"),
    "github": ("GitHub", "github-user", "instabox-github.key"),
}
_IB_TERM = {
    "ps": ["ps", "-eo", "pid,etimes,%cpu,%mem,args"],
    "df": ["df", "-h"], "free": ["free", "-m"], "uptime": ["uptime"],
    "whoami": ["whoami"], "date": ["date"], "hostname": ["hostname"],
    "ss": ["ss", "-tlnp"],
}

def _ib_run(account, args, timeout=60):
    import os, subprocess
    info = _IB_ACCOUNTS.get(str(account or ""))
    if not info:
        return None, "", "未知 instabox 账号（google/github）"
    home = os.path.expanduser("~")
    try:
        with open(os.path.join(home, ".panel", info[2]), encoding="utf-8") as f:
            key = f.read().strip()
    except Exception:
        key = ""
    if not key:
        return None, "", "instabox key 未设置"
    bin_path = os.path.join(home, "bin", "instabox")
    if not os.path.isfile(bin_path):
        return None, "", "容器里没有 instabox CLI"
    env = dict(os.environ)
    env["INSTABOX_API_KEY"] = key
    try:
        r = subprocess.run([bin_path] + list(args), capture_output=True,
                           text=True, timeout=timeout, cwd=home, env=env)
    except subprocess.TimeoutExpired:
        return None, "", "instabox 命令超时（%s 秒）" % timeout
    except Exception as ex:
        return None, "", "运行 instabox 失败：%s" % str(ex)[:300]
    return (r.returncode, (r.stdout or "").replace(key, "***"),
            (r.stderr or "").replace(key, "***"))

def _ib_boxes(account):
    import json
    rc, out, err = _ib_run(account, ["ls", "--json"], timeout=45)
    if rc is None:
        return None, err
    if rc != 0:
        return None, (err or out).strip()[:500] or "退出码 %s" % rc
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
        boxes.append({"id": b.get("id") or "", "name": b.get("name") or "",
                      "state": b.get("state") or "",
                      "vcpus": spec.get("vcpus"),
                      "mem_mib": spec.get("memMiB"),
                      "disk_gib": storage.get("sizeGiB") or spec.get("persistentDiskGiB")})
    return boxes, ""

@mcp.tool()
def instabox_status() -> dict:
    """Instabox 两账号（Google/GitHub）状态与各自 box 列表（名称/状态/规格/磁盘）。"""
    import os
    home = os.path.expanduser("~")
    accounts = []
    for aid, (provider, login, key_file) in _IB_ACCOUNTS.items():
        boxes, err = _ib_boxes(aid)
        accounts.append({
            "id": aid, "provider": provider, "login": login,
            "key_set": os.path.isfile(os.path.join(home, ".panel", key_file)),
            "boxes": boxes or [], "error": err or ""})
    return {"ok": True, "accounts": accounts}

@mcp.tool()
def instabox_exec(account: str, box: str, command: str,
                  confirm: bool = False) -> dict:
    """在 instabox box 里执行只读白名单命令（ps/df/free/uptime/whoami/date/
    hostname/ss/ls [home 内路径]）。account: google/github。必须 confirm=true。"""
    import json, re, shlex
    if not confirm:
        return {"ok": False, "need_confirm": True,
                "error": "instabox exec 需带 confirm=true"}
    if str(account or "") not in _IB_ACCOUNTS:
        return {"ok": False, "error": "未知 instabox 账号（google/github）"}
    boxes, err = _ib_boxes(account)
    if boxes is None:
        return {"ok": False, "error": err}
    found = next((b for b in boxes if box in (b["name"], b["id"])), None)
    if not found:
        return {"ok": False, "error": "该账号下没有 box：%s" % box}
    cmdline = str(command or "").strip()
    if not cmdline or len(cmdline) > 200 or re.search(r"[;&|<>`$\\\n\r]", cmdline):
        return {"ok": False, "error": "命令不允许（白名单只读，无管道/重定向）"}
    try:
        parts = shlex.split(cmdline)
    except Exception:
        return {"ok": False, "error": "命令解析失败"}
    name = parts[0] if parts else ""
    if name == "ls":
        rel = parts[1] if len(parts) > 1 else ""
        if rel.startswith("~/"):
            rel = rel[2:]
        if rel in ("~", "."):
            rel = ""
        if (rel.startswith("/") or ".." in rel.split("/")
                or not re.fullmatch(r"[A-Za-z0-9._/-]*", rel)
                or any(p in (".ssh", ".cloudflared", ".ts", ".gnupg", ".aws")
                       for p in rel.split("/") if p)):
            return {"ok": False, "error": "ls 路径只能在 home 内相对路径"}
        shell = "ls -la " + (("~/" + rel) if rel else "~")
        args = ["exec", found["name"], "--timeout", "20", "--json", "--", shell]
    elif name in _IB_TERM:
        if len(parts) > 1:
            return {"ok": False, "error": "该命令不接受参数"}
        args = (["exec", found["name"], "--timeout", "20", "--json", "--"]
                + _IB_TERM[name])
    else:
        return {"ok": False,
                "error": "不在白名单内。可用: ps, df, free, uptime, whoami, date, hostname, ss, ls"}
    rc, out, err = _ib_run(account, args, timeout=60)
    if rc is None:
        return {"ok": False, "error": err}
    text, exit_code = out, rc
    try:
        d = json.loads(out)
        if isinstance(d, dict) and "stdout" in d:
            text = (d.get("stdout") or "") + (
                ("\n" + d["stderr"]) if d.get("stderr") else "")
            exit_code = d.get("exitCode", rc)
    except Exception:
        text = out + (("\n" + err) if err else "")
    return {"ok": exit_code == 0, "account": account, "box": found["name"],
            "cmd": cmdline, "rc": exit_code, "output": text[:20000]}



# ---------------------------------------------------------------- Kaggle / Colab
# Kaggle token 在 ~/bin/kaggle 包装脚本内，MCP 不读不回传；Colab token 存
# keyring（keyrings.alt 明文后端），子进程强制该后端、stdin 关闭防等 code。
def _kg_run(args, timeout=60):
    import os, subprocess
    home = os.path.expanduser("~")
    bin_path = os.path.join(home, "bin", "kaggle")
    if not os.path.isfile(bin_path):
        bin_path = os.path.join(home, ".local", "bin", "kaggle")
    if not os.path.isfile(bin_path):
        return None, "", "容器里没有 Kaggle CLI"
    try:
        r = subprocess.run([bin_path] + list(args), capture_output=True,
                           text=True, timeout=timeout, cwd=home,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "", "Kaggle 命令超时（%s 秒）" % timeout
    except Exception as ex:
        return None, "", "运行 Kaggle 失败：%s" % str(ex)[:300]
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()

@mcp.tool()
def kaggle_status() -> dict:
    """Kaggle 状态：账号 your-kaggle-user、GPU/TPU 每周额度（已用/剩余/刷新时间）、
    我的 kernels 最近 10 条。只读。"""
    import json
    out = {"ok": True, "account": "your-kaggle-user", "quota": [], "kernels": [],
           "error": ""}
    rc, so, se = _kg_run(["quota", "--format", "json"], timeout=60)
    if rc is None or rc != 0:
        out["ok"] = False
        out["error"] = (se or so)[:500] or "kaggle quota 退出码 %s" % rc
        return out
    try:
        for q in json.loads(so):
            def _h(v):
                try:
                    return float(str(v).rstrip("h"))
                except Exception:
                    return None
            out["quota"].append({"resource": q.get("resource", ""),
                                 "used_h": _h(q.get("used")),
                                 "remaining_h": _h(q.get("remaining")),
                                 "total_h": _h(q.get("total")),
                                 "refresh_at": q.get("refreshAt", "")})
    except Exception:
        out["ok"] = False
        out["error"] = "kaggle quota 返回的不是有效 JSON"
        return out
    rc, so, se = _kg_run(["kernels", "list", "--mine", "--format", "json"],
                          timeout=60)
    if rc == 0:
        try:
            for k in json.loads(so)[:10]:
                out["kernels"].append({"ref": k.get("ref", ""),
                                       "title": k.get("title", ""),
                                       "last_run": k.get("lastRunTime", "")})
        except Exception:
            out["error"] = "kaggle kernels list 返回的不是有效 JSON"
    elif not out["error"]:
        out["error"] = (se or so)[:500] or "kaggle kernels list 退出码 %s" % rc
    return out

@mcp.tool()
def kaggle_push(slug: str, code: str, accelerator: str = "NvidiaTeslaT4",
                title: str = "", confirm: bool = False) -> dict:
    """提交私有 Kaggle script kernel 并运行。slug 小写字母/数字/-；
    accelerator: NvidiaTeslaT4（GPU T4x2）或 cpu。必须 confirm=true，
    GPU 任务消耗每周额度。不联网。"""
    import json, os, re
    if not confirm:
        return {"ok": False, "need_confirm": True,
                "error": "提交 Kaggle kernel 需带 confirm=true（GPU 消耗每周额度）"}
    slug = str(slug or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", slug):
        return {"ok": False, "error": "slug 只能是小写字母/数字/连字符，3-61 位"}
    if accelerator not in ("cpu", "NvidiaTeslaT4"):
        return {"ok": False, "error": "accelerator 只支持 cpu / NvidiaTeslaT4"}
    code = str(code or "")
    if not code.strip() or len(code) > 512 * 1024:
        return {"ok": False, "error": "代码不能为空且不超过 512KB"}
    home = os.path.expanduser("~")
    job_dir = os.path.join(home, ".panel", "kaggle-jobs", slug)
    os.makedirs(job_dir, exist_ok=True)
    with open(os.path.join(job_dir, "script.py"), "w", encoding="utf-8") as f:
        f.write(code)
    meta = {"id": "your-kaggle-user/" + slug, "title": (title or slug)[:80],
            "code_file": "script.py", "language": "python",
            "kernel_type": "script", "is_private": True,
            "enable_gpu": accelerator == "NvidiaTeslaT4",
            "enable_internet": False, "dataset_sources": [],
            "competition_sources": [], "kernel_sources": []}
    with open(os.path.join(job_dir, "kernel-metadata.json"), "w",
              encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    args = ["kernels", "push", "-p", job_dir]
    if accelerator != "cpu":
        args += ["--accelerator", accelerator]
    rc, so, se = _kg_run(args, timeout=180)
    if rc is None or rc != 0:
        return {"ok": False,
                "error": (se or so)[:800] or "kaggle kernels push 退出码 %s" % rc}
    return {"ok": True, "ref": "your-kaggle-user/" + slug,
            "accelerator": accelerator, "output": (so or se)[:4000]}

def _colab_run(args, timeout=60):
    import os, re, subprocess
    home = os.path.expanduser("~")
    bin_path = os.path.join(home, ".local", "bin", "colab")
    if not os.path.isfile(bin_path):
        return None, "", "容器里没有 Colab CLI", False
    env = dict(os.environ,
               PYTHON_KEYRING_BACKEND="keyrings.alt.file.PlaintextKeyring")
    env["PATH"] = os.path.join(home, ".local", "bin") + ":" + env.get("PATH", "")
    try:
        r = subprocess.run([bin_path] + list(args), capture_output=True,
                           text=True, timeout=timeout, cwd=home, env=env,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, "", "Colab 命令超时（%s 秒）" % timeout, False
    except Exception as ex:
        return None, "", "运行 Colab 失败：%s" % str(ex)[:300], False
    raw = (r.stdout or "") + "\n" + (r.stderr or "")
    unauth = ("To authorize colab-cli" in raw
              or "Enter the authorization code" in raw
              or "Could not read the OAuth token" in raw)
    def clean(t):
        t = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", t or "")
        return "\n".join(ln for ln in t.splitlines()
                         if "accounts.google.com" not in ln
                         and "oauth2/auth" not in ln
                         and "Could not read the OAuth token" not in ln).strip()
    return r.returncode, clean(r.stdout), clean(r.stderr), unauth

@mcp.tool()
def colab_status() -> dict:
    """Colab 状态：是否已授权、账号、compute-unit 用量、活跃会话列表。
    未授权返回 authorized=false 与说明，不报错。只读。"""
    import re
    out = {"ok": True, "authorized": False, "account": "", "usage": "",
           "sessions": [], "sessions_text": "", "error": "",
           "note": "未授权时在容器运行 colab usage，按提示浏览器批准 Google "
                   "授权并粘贴 code；token 存 keyring，面板/MCP 不回传。"}
    rc, so, se, unauth = _colab_run(["usage"], timeout=60)
    if unauth:
        return out
    if rc is None:
        out["ok"] = False
        out["error"] = se
        return out
    out["authorized"] = True
    out["usage"] = (so or se)[:3000]
    rc, so, se, unauth = _colab_run(["whoami"], timeout=60)
    if not unauth and rc == 0:
        m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", so)
        if m:
            out["account"] = m.group(0)
    rc, so, se, unauth = _colab_run(["sessions"], timeout=60)
    if unauth:
        out["authorized"] = False
        return out
    text = (so or se)[:4000]
    out["sessions_text"] = text
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.lower().startswith(("name", "session", "-", "no ")):
            continue
        name = ln.split()[0]
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
            out["sessions"].append({"name": name, "detail": ln[:200]})
    return out

@mcp.tool()
def colab_exec(session: str, code: str, confirm: bool = False) -> dict:
    """在 Colab 会话里执行 Python 代码。必须 confirm=true；session 为已有
    会话名（先 colab_status 看）。最长约 180 秒。"""
    import os, re
    if not confirm:
        return {"ok": False, "need_confirm": True,
                "error": "Colab exec 需带 confirm=true"}
    session = str(session or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", session):
        return {"ok": False, "error": "session 名只能是字母/数字/-/_"}
    code = str(code or "")
    if not code.strip() or len(code) > 256 * 1024:
        return {"ok": False, "error": "代码不能为空且不超过 256KB"}
    home = os.path.expanduser("~")
    tmp = os.path.join(home, ".panel", "colab-exec.py")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(code)
    os.chmod(tmp, 0o600)
    rc, so, se, unauth = _colab_run(
        ["exec", "-s", session, "-f", tmp, "--timeout", "120"], timeout=180)
    if unauth:
        return {"ok": False, "error": "Colab 未授权，先完成 Google 授权"}
    if rc is None:
        return {"ok": False, "error": se}
    return {"ok": rc == 0, "session": session, "rc": rc,
            "output": ((so or "") + (("\n" + se) if se else ""))[:16000]}


class AuthMiddleware:
    def __init__(self, app, token):
        self.app = app
        self.token = token

    def _ok(self, scope):
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers") or []}
        auth = headers.get("authorization", "")
        if auth.lower().startswith("bearer ") and auth[7:].strip() == self.token:
            return True
        if auth.strip() == self.token:
            return True
        for hk in ("x-mcp-token", "x-api-key", "api-key", "apikey"):
            if headers.get(hk, "").strip() == self.token:
                return True
        qs = scope.get("query_string", b"").decode()
        for part in qs.split("&"):
            k, _, v = part.partition("=")
            if k in ("token", "api_key", "key") and v == self.token:
                return True
        return False

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        if path in ("/", "/healthz"):
            body = b'{"ok":true,"service":"solare-panel-mcp"}'
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
            await send({"type": "http.response.body", "body": body})
            return
        if not self._ok(scope):
            body = b'{"error":"unauthorized"}'
            await send({"type": "http.response.start", "status": 401, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), (b"www-authenticate", b"Bearer")]})
            await send({"type": "http.response.body", "body": body})
            return
        return await self.app(scope, receive, send)


def build_app():
    conf = _conf()
    token = conf.get("token") or ""
    if not token:
        raise SystemExit("missing token in %s" % CONF_PATH)
    base = mcp.streamable_http_app()
    return AuthMiddleware(base, token)


if __name__ == "__main__":
    import uvicorn
    conf = _conf()
    port = int(os.environ.get("MCP_PORT") or conf.get("port") or 8765)
    uvicorn.run(build_app(), host="127.0.0.1", port=port, log_level="info")
