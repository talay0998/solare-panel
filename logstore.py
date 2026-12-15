#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""logstore.py —— Solare 面板日志中心.

统一日志存储（SQLite: /home/container/.panel/logs.db）与文件采集：
  - 面板/终端/安全事件：由 panel_v2.py 通过 add() 直接写入
  - 备份日志：采集 .panel/logs/borg.log（二进制 borg_backup.sh 输出，带 [时间] LEVEL 前缀）
  - 隧道日志：采集 .cloudflared/tunnel.log（cloudflared 输出）
  - 系统日志：采集 .panel/logs/system.log（init.sh / 系统事件，带 [时间] [LEVEL] 前缀）
"""
import os
import re
import json
import time
import sqlite3
import threading

BASE = "/home/container"
PANEL_DIR = os.path.join(BASE, ".panel")
DB_PATH = os.path.join(PANEL_DIR, "logs.db")
LOG_DIR = os.path.join(PANEL_DIR, "logs")
TAIL_STATE = os.path.join(PANEL_DIR, "log_tail.json")

SOURCES = ["面板", "终端", "安全", "备份", "隧道", "系统", "工具"]
LEVELS = ["INFO", "WARN", "ERROR"]

_init_done = False
_init_lock = threading.Lock()


def _connect():
    return sqlite3.connect(DB_PATH, timeout=15)


def init():
    global _init_done
    if _init_done:
        return
    with _init_lock:
        if _init_done:
            return
        os.makedirs(PANEL_DIR, exist_ok=True)
        os.makedirs(LOG_DIR, exist_ok=True)
        with _connect() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("""CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                level TEXT NOT NULL,
                source TEXT NOT NULL,
                message TEXT NOT NULL,
                meta TEXT DEFAULT ''
            )""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_logs_ts ON logs(ts)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_logs_src ON logs(source, level)")
        _init_done = True


def add(source, level, message, meta=""):
    """写入一条日志。source 见 SOURCES，level 见 LEVELS。"""
    try:
        init()
        level = (level or "INFO").upper()
        if level not in LEVELS:
            level = "WARN" if level in ("WARNING", "WRN") else "ERROR" if level in ("ERR", "FATAL") else "INFO"
        msg = str(message).replace("\r", "").strip()
        if len(msg) > 4000:
            msg = msg[:4000] + " …"
        meta_s = json.dumps(meta, ensure_ascii=False) if meta else ""
        with _connect() as c:
            c.execute("INSERT INTO logs(ts, level, source, message, meta) VALUES (?,?,?,?,?)",
                      (time.time(), level, source, msg, meta_s))
    except Exception as e:
        print("[logstore] add failed:", e, flush=True)


def query(keyword="", source="", level="", since=0.0, limit=100, offset=0):
    try:
        init()
    except Exception:
        return [], 0
    where, args = [], []
    if source:
        where.append("source = ?"); args.append(source)
    if level:
        where.append("level = ?"); args.append(level.upper())
    if since:
        where.append("ts >= ?"); args.append(float(since))
    if keyword:
        where.append("(message LIKE ? OR meta LIKE ?)"); k = f"%{keyword}%"; args += [k, k]
    w = (" WHERE " + " AND ".join(where)) if where else ""
    try:
        with _connect() as c:
            total = c.execute("SELECT COUNT(*) FROM logs" + w, args).fetchone()[0]
            rows = c.execute("SELECT id, ts, level, source, message, meta FROM logs" + w +
                             " ORDER BY ts DESC, id DESC LIMIT ? OFFSET ?", args + [int(limit), int(offset)]).fetchall()
        return [{"id": r[0], "ts": r[1], "level": r[2], "source": r[3], "message": r[4], "meta": r[5]} for r in rows], total
    except Exception:
        return [], 0


def stats():
    try:
        init()
        today = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1))
        with _connect() as c:
            total = c.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
            todayn = c.execute("SELECT COUNT(*) FROM logs WHERE ts >= ?", (today,)).fetchone()[0]
            bad = c.execute("SELECT COUNT(*) FROM logs WHERE level IN ('WARN','ERROR')").fetchone()[0]
            by_src = dict(c.execute("SELECT source, COUNT(*) FROM logs GROUP BY source").fetchall())
        size = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
        return {"total": total, "today": todayn, "warn_err": bad, "by_source": by_src, "db_size": size}
    except Exception:
        return {"total": 0, "today": 0, "warn_err": 0, "by_source": {}, "db_size": 0}


def purge(days=30):
    try:
        init()
        cutoff = time.time() - days * 86400
        with _connect() as c:
            n = c.execute("DELETE FROM logs WHERE ts < ?", (cutoff,)).rowcount
        return n
    except Exception:
        return 0


# ============================================================ file tailer
_TS_RE = re.compile(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]\s*(?:\[?(INFO|WARN|ERROR|WARNING|ERR|WRN)\]?\s*)?(.*)")
_CF_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[^\s]*)\s+(INF|WRN|ERR|DBG|FTL)\s+(.*)")


def _parse_ts(s):
    try:
        return time.mktime(time.strptime(s, "%Y-%m-%d %H:%M:%S"))
    except Exception:
        return time.time()


def _load_state():
    try:
        return json.load(open(TAIL_STATE, "r", encoding="utf-8"))
    except Exception:
        return {}


def _save_state(st):
    try:
        tmp = TAIL_STATE + ".tmp"
        json.dump(st, open(tmp, "w", encoding="utf-8"))
        os.replace(tmp, TAIL_STATE)
    except Exception:
        pass


def _tail_one(path, source):
    """按 inode+offset 增量读取，返回 [(ts, level, message), ...]（最多 300 条）。"""
    out = []
    if not os.path.isfile(path):
        return out
    st = _load_state()
    key = os.path.abspath(path)
    info = st.get(key) or {}
    try:
        stat = os.stat(path)
        ino = stat.st_ino
        offset = info.get("offset", 0) if info.get("ino") == ino else 0
        if stat.st_size < offset:
            offset = 0
        if stat.st_size == offset:
            st[key] = {"ino": ino, "offset": offset}
            _save_state(st)
            return out
        with open(path, "rb") as f:
            f.seek(offset)
            chunk = f.read(256 * 1024)
        new_offset = offset + len(chunk)
        text = chunk.decode("utf-8", "replace")
        lines = text.split("\n")
        # 若无换行结尾说明最后一行未写完，保留 offset 在行首
        if not text.endswith("\n"):
            last = lines.pop()
            new_offset -= len(last.encode("utf-8"))
        st[key] = {"ino": ino, "offset": new_offset}
        _save_state(st)
    except Exception:
        return out
    lines = [l for l in lines if l.strip()][-300:]
    for line in lines:
        line = line.rstrip("\r")
        m = _CF_RE.match(line)
        if m:
            lvl = {"INF": "INFO", "WRN": "WARN", "ERR": "ERROR", "DBG": "INFO", "FTL": "ERROR"}.get(m.group(2), "INFO")
            # 过滤 cloudflared 高频无意义行
            msg = m.group(3)
            low = msg.lower()
            if source == "隧道" and ("metrics" in low or "icmp proxy" in low or "docker" in low):
                continue
            out.append((time.time(), lvl, (m.group(1) + " " + msg)[:1500]))
            continue
        m = _TS_RE.match(line)
        if m:
            lvl = (m.group(2) or "INFO").upper()
            lvl = {"WARNING": "WARN", "WRN": "WARN", "ERR": "ERROR"}.get(lvl, lvl)
            if lvl not in LEVELS:
                lvl = "INFO"
            out.append((_parse_ts(m.group(1)), lvl, m.group(3)[:1500]))
            continue
        out.append((time.time(), "INFO", line[:1500]))
    return out


_TAIL_TARGETS = [
    (os.path.join(LOG_DIR, "borg.log"), "备份"),
    (os.path.join(LOG_DIR, "system.log"), "系统"),
    (os.path.join(BASE, ".cloudflared", "tunnel.log"), "隧道"),
]


def collect():
    """采集各日志文件新增内容写入 SQLite。"""
    n = 0
    try:
        init()
    except Exception:
        return 0
    for path, src in _TAIL_TARGETS:
        try:
            for ts, lvl, msg in _tail_one(path, src):
                if not msg.strip():
                    continue
                with _connect() as c:
                    c.execute("INSERT INTO logs(ts, level, source, message, meta) VALUES (?,?,?,?,?)",
                              (ts, lvl, src, msg, ""))
                n += 1
        except Exception:
            pass
    return n


class Collector(threading.Thread):
    """后台线程：周期采集日志文件 + 每日自动备份回调。"""

    def __init__(self, auto_backup=None):
        super().__init__(daemon=True)
        self.auto_backup = auto_backup
        self._last_day = ""

    def run(self):
        time.sleep(1.5)
        while True:
            try:
                collect()
            except Exception as e:
                print("[logstore] collect err:", e, flush=True)
            try:
                if self.auto_backup:
                    # 统一用北京时间（UTC+8）计算日期与时刻，避免进程时区不一致
                    cst = time.gmtime(time.time() + 8 * 3600)
                    today = time.strftime("%Y-%m-%d", cst)
                    mark = os.path.join(PANEL_DIR, "last_auto_backup")
                    done = ""
                    try:
                        done = open(mark).read().strip()
                    except Exception:
                        pass
                    # 每日 03:30 之后当天尚未备份则执行（含重启后的补跑）
                    due = (cst.tm_hour, cst.tm_min) >= (3, 30)
                    if due and done != today and self._last_day != today:
                        self._last_day = today
                        open(mark, "w").write(today)
                        self.auto_backup("每日自动")
            except Exception as e:
                print("[logstore] scheduler err:", e, flush=True)
            time.sleep(20)


def start(auto_backup=None):
    try:
        init()
    except Exception:
        pass
    Collector(auto_backup=auto_backup).start()
