#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gie — GitHub + Gitee 统一上传 / 下载 / CI-CD 工具（纯标准库）

用法:
  gie status
  gie repo list <gh|ge>
  gie repo create <gh|ge> <name> [--private] [--desc 描述]
  gie ls <gh|ge> <owner/repo> [path] [--branch BR]
  gie upload <gh|ge> <owner/repo> <本地文件或目录...> [--remote 远端目录] [--branch BR] [-m 提交信息]
  gie download <gh|ge> <owner/repo> <远端路径> [本地路径] [--branch BR]
  gie rm <gh|ge> <owner/repo> <远端路径> [--branch BR] [-m 提交信息]
  gie sync <gh|ge> <src owner/repo> <gh|ge> <dst owner/repo> [--prefix 子目录] [--branch BR] [-m 提交信息]
  gie ci list <gh|ge> <owner/repo>
  gie ci run <gh|ge> <owner/repo> <workflow|hook_id> [--ref main] [--input k=v ...] [--watch]
  gie ci runs <gh|ge> <owner/repo> [--limit 5]

令牌:
  GitHub : 环境变量 GITHUB_TOKEN，否则 ~/.config/gh/hosts.yml 的 oauth_token
  Gitee  : 环境变量 GITEE_TOKEN，否则 ~/.env 或 ~/gie/.env 里的 GITEE_TOKEN
退出码: 0 成功, 1 失败
"""
import base64, json, mimetypes, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HOME = os.path.expanduser("~")
GH_API = "https://api.github.com"
GE_API = "https://gitee.com/api/v5"
UA = {"User-Agent": "gie/1.0"}


# ---------------- 令牌 / 配置 ----------------
def _load_env_file(path):
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def _env_all():
    d = {}
    d.update(_load_env_file(os.path.join(HOME, "gie", ".env")))
    d.update(_load_env_file(os.path.join(HOME, ".env")))
    d.update(os.environ)
    return d


def gh_token():
    t = _env_all().get("GITHUB_TOKEN")
    if t:
        return t
    try:
        txt = open(os.path.join(HOME, ".config/gh/hosts.yml"), encoding="utf-8").read()
        m = re.search(r"oauth_token:\s*(\S+)", txt)
        if m:
            return m.group(1).strip("'\"")
    except OSError:
        pass
    return ""


def ge_token():
    return _env_all().get("GITEE_TOKEN", "")


def need_token(p):
    t = gh_token() if p == "gh" else ge_token()
    if not t:
        die("未找到 %s 令牌（%s）" % (p, "GITHUB_TOKEN" if p == "gh" else "GITEE_TOKEN（写入 ~/.env 或 ~/gie/.env）"))
    return t


# ---------------- HTTP ----------------
class ApiError(Exception):
    def __init__(self, code, body):
        self.code, self.body = code, body
        super().__init__("HTTP %s: %s" % (code, body[:300]))


def http(method, url, headers=None, data=None, timeout=60):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, r.headers, raw
    except urllib.error.HTTPError as e:
        raw = e.read() or b""
        try:
            msg = json.loads(raw.decode("utf-8", "replace")).get("message") or raw.decode("utf-8", "replace")
        except Exception:
            msg = raw.decode("utf-8", "replace")
        raise ApiError(e.code, str(msg))


def api_json(method, url, token, body=None, extra_headers=None):
    h = {"Accept": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    if body is not None:
        h["Content-Type"] = "application/json"
        body = json.dumps(body).encode("utf-8")
    if extra_headers:
        h.update(extra_headers)
    st, _, raw = http(method, url, h, body)
    if not raw:
        return st, None
    return st, json.loads(raw.decode("utf-8", "replace"))


# ---------------- 提供方适配 ----------------
class Provider:
    key = ""

    def get_user(self):
        raise NotImplementedError

    def list_repos(self):
        raise NotImplementedError

    def create_repo(self, name, private=False, desc=""):
        raise NotImplementedError

    def list_dir(self, repo, path, branch):
        raise NotImplementedError

    def get_file(self, repo, path, branch):
        raise NotImplementedError

    def put_file(self, repo, path, content_bytes, message, branch, sha=None):
        raise NotImplementedError

    def del_file(self, repo, path, message, branch, sha):
        raise NotImplementedError

    def workflows(self, repo):
        return []

    def trigger(self, repo, wf, ref, inputs):
        raise NotImplementedError

    def runs(self, repo, limit=5):
        return []


class GitHub(Provider):
    key = "gh"

    def __init__(self):
        self.tok = need_token("gh")

    def _j(self, method, path, body=None):
        _, d = api_json(method, GH_API + path, self.tok, body)
        return d

    def get_user(self):
        return self._j("GET", "/user")

    def list_repos(self):
        return self._j("GET", "/user/repos?per_page=100&sort=updated")

    def create_repo(self, name, private=False, desc=""):
        return self._j("POST", "/user/repos", {"name": name, "private": bool(private), "description": desc, "auto_init": True})

    def _branch(self, repo, branch):
        if branch:
            return branch
        return self._j("GET", "/repos/" + repo)["default_branch"]

    def list_dir(self, repo, path, branch):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        d = self._j("GET", "/repos/%s/contents/%s?ref=%s" % (repo, p, b)) if path.strip("/") else self._j("GET", "/repos/%s/contents?ref=%s" % (repo, b))
        return d

    def get_file(self, repo, path, branch):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        d = self._j("GET", "/repos/%s/contents/%s?ref=%s" % (repo, p, b))
        if isinstance(d, list):
            raise ApiError(400, "是目录不是文件: " + path)
        if d.get("encoding") == "base64" and d.get("content"):
            return base64.b64decode(d["content"]), d.get("sha")
        st, _, raw = http("GET", d["download_url"], {"Authorization": "Bearer " + self.tok})
        return raw, d.get("sha")

    def _sha(self, repo, path, branch):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        try:
            d = self._j("GET", "/repos/%s/contents/%s?ref=%s" % (repo, p, b))
            return d.get("sha") if isinstance(d, dict) else None
        except ApiError as e:
            if e.code == 404:
                return None
            raise

    def put_file(self, repo, path, content_bytes, message, branch, sha=None):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        if sha is None:
            sha = self._sha(repo, path, b)
        body = {"message": message, "content": base64.b64encode(content_bytes).decode(), "branch": b}
        if sha:
            body["sha"] = sha
        return self._j("PUT", "/repos/%s/contents/%s" % (repo, p), body)

    def del_file(self, repo, path, message, branch, sha):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        return self._j("DELETE", "/repos/%s/contents/%s" % (repo, p), {"message": message, "sha": sha, "branch": b})

    def workflows(self, repo):
        return self._j("GET", "/repos/%s/actions/workflows" % repo).get("workflows", [])

    def trigger(self, repo, wf, ref, inputs):
        self._j("POST", "/repos/%s/actions/workflows/%s/dispatches" % (repo, wf), {"ref": ref, "inputs": inputs})
        return {"dispatched": repo, "workflow": wf, "ref": ref}

    def runs(self, repo, limit=5):
        return self._j("GET", "/repos/%s/actions/runs?per_page=%d" % (repo, limit)).get("workflow_runs", [])


class Gitee(Provider):
    key = "ge"

    def __init__(self):
        self.tok = need_token("ge")

    def _url(self, path, params=None):
        q = {"access_token": self.tok}
        if params:
            q.update({k: v for k, v in params.items() if v is not None})
        return GE_API + path + "?" + urllib.parse.urlencode(q)

    def _j(self, method, path, params=None, body=None):
        url = self._url(path, params)
        token = None  # access_token 已在 query
        if body is not None:
            body = dict(body)
            body["access_token"] = self.tok
        _, d = api_json(method, url, token, body)
        return d

    def get_user(self):
        return self._j("GET", "/user")

    def list_repos(self):
        d = self._j("GET", "/user/repos", {"per_page": 100, "sort": "updated"})
        return d if isinstance(d, list) else d.get("repos", [])

    def create_repo(self, name, private=False, desc=""):
        return self._j("POST", "/user/repos", body={"name": name, "private": bool(private), "description": desc, "auto_init": True})

    def _branch(self, repo, branch):
        if branch:
            return branch
        try:
            r = self._j("GET", "/repos/" + repo)
            return r.get("default_branch") or "master"
        except ApiError:
            return "master"

    def list_dir(self, repo, path, branch):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        url = self._url("/repos/%s/contents/%s" % (repo, p), {"ref": b}) if path.strip("/") else self._url("/repos/%s/contents" % repo, {"ref": b})
        _, d = api_json("GET", url, None)
        return d

    def get_file(self, repo, path, branch):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        d = self._j("GET", "/repos/%s/contents/%s" % (repo, p), {"ref": b})
        if isinstance(d, list):
            raise ApiError(400, "是目录不是文件: " + path)
        c = d.get("content") or ""
        if d.get("encoding") == "base64" and c:
            return base64.b64decode(c), d.get("sha")
        du = d.get("download_url")
        if du:
            _, _, raw = http("GET", du, {"Authorization": "token " + self.tok})
            return raw, d.get("sha")
        return base64.b64decode(c), d.get("sha")

    def _sha(self, repo, path, branch):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        try:
            d = self._j("GET", "/repos/%s/contents/%s" % (repo, p), {"ref": b})
            return d.get("sha") if isinstance(d, dict) else None
        except ApiError as e:
            if e.code == 404:
                return None
            raise

    def put_file(self, repo, path, content_bytes, message, branch, sha=None):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        if sha is None:
            sha = self._sha(repo, path, b)
        body = {"content": base64.b64encode(content_bytes).decode(), "message": message, "branch": b}
        if sha:
            body["sha"] = sha
            return self._j("PUT", "/repos/%s/contents/%s" % (repo, p), body=body)
        return self._j("POST", "/repos/%s/contents/%s" % (repo, p), body=body)

    def del_file(self, repo, path, message, branch, sha):
        b = self._branch(repo, branch)
        p = urllib.parse.quote(path.strip("/"), safe="")
        return self._j("DELETE", "/repos/%s/contents/%s" % (repo, p), body={"message": message, "sha": sha, "branch": b})

    def workflows(self, repo):
        # Gitee Go 流水线无公开列表 API；返回仓库 hooks 供 ci run 触发
        return self._j("GET", "/repos/%s/hooks" % repo)

    def trigger(self, repo, wf, ref, inputs):
        # wf = hook_id：调用 Gitee「测试 Webhook」触发 push 事件，从而启动 Gitee Go 流水线
        if str(wf).isdigit():
            return self._j("POST", "/repos/%s/hooks/%s/tests" % (repo, wf), body={})
        raise ApiError(400, "Gitee 需要传入 hook_id（数字），先用 `gie ci list ge owner/repo` 查看 hooks")

    def runs(self, repo, limit=5):
        try:
            data = self._j("GET", "/repos/%s/commits" % repo, {"per_page": limit})
            return [{"sha": c.get("sha"), "message": (c.get("commit") or {}).get("message", "").split("\n")[0],
                     "date": (c.get("commit") or {}).get("committer", {}).get("date")} for c in (data or [])]
        except ApiError:
            return []


def get_provider(p):
    if p in ("gh", "github"):
        return GitHub()
    if p in ("ge", "gitee"):
        return Gitee()
    die("未知平台: %s（用 gh 或 ge）" % p)


# ---------------- 输出工具 ----------------
def die(msg, code=1):
    sys.stderr.write("gie: " + msg + "\n")
    sys.exit(code)


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return ("%d%s" % (n, u)) if u == "B" else ("%.1f%s" % (n, u))
        n /= 1024.0


def parse_opt(args, flag, default=None):
    if flag in args:
        i = args.index(flag)
        if i + 1 < len(args):
            v = args[i + 1]
            del args[i:i + 2]
            return v
    return default


def take_opts(args, flags):
    """取走带值的选项，返回 dict"""
    out = {}
    for f in flags:
        i = 0
        while i < len(args):
            if args[i] == f and i + 1 < len(args):
                out[f] = args[i + 1]
                del args[i:i + 2]
            else:
                i += 1
    return out


def parse_inputs(args):
    out = {}
    i = 0
    while i < len(args):
        if args[i] == "--input" and i + 1 < len(args):
            kv = args[i + 1]
            if "=" not in kv:
                die("--input 需为 key=value: " + kv)
            k, v = kv.split("=", 1)
            out[k] = v
            del args[i:i + 2]
        else:
            i += 1
    return out


def has_flag(args, flag):
    if flag in args:
        args.remove(flag)
        return True
    return False


# ---------------- 命令 ----------------
def cmd_status(args):
    for p in ("gh", "ge"):
        try:
            pr = GitHub() if p == "gh" else Gitee()
            u = pr.get_user()
            name = u.get("login") or u.get("name")
            print("%-4s OK   user=%s" % (p, name))
        except ApiError as e:
            print("%-4s FAIL %s" % (p, e))
        except SystemExit:
            print("%-4s MISS 未配置令牌" % p)


def cmd_repo(args):
    sub = args.pop(0) if args else ""
    p = args.pop(0) if args else ""
    pr = get_provider(p)
    if sub == "list":
        for r in pr.list_repos():
            full = r.get("full_name") or r.get("path_with_namespace") or r.get("name")
            vis = "private" if r.get("private") else "public"
            print("%-45s %-7s %s" % (full, vis, r.get("default_branch") or ""))
    elif sub == "create":
        if not args:
            die("用法: gie repo create <gh|ge> <name> [--private] [--desc 描述]")
        name = args.pop(0)
        private = has_flag(args, "--private")
        desc = take_opts(args, ["--desc"]).get("--desc", "")
        r = pr.create_repo(name, private, desc)
        print("created:", r.get("full_name") or r.get("path_with_namespace") or name)
    else:
        die("用法: gie repo list|create ...")


def cmd_ls(args):
    p = args.pop(0) if args else ""
    repo = args.pop(0) if args else ""
    opts = take_opts(args, ["--branch"])
    path = args[0] if args else ""
    if not p or not repo:
        die("用法: gie ls <gh|ge> <owner/repo> [path] [--branch BR]")
    pr = get_provider(p)
    d = pr.list_dir(repo, path, opts.get("--branch"))
    if isinstance(d, dict):
        print("%s  %s  %s" % ("d" if d.get("type") == "dir" else "f", "%-8s" % (d.get("size") or "-"), os.path.basename(d.get("path", ""))))
        return
    for it in d:
        print("%s  %-8s %s" % ("d" if it.get("type") == "dir" else "f", it.get("size") if it.get("type") != "dir" else "-", it.get("name")))


def _walk(local):
    if os.path.isfile(local):
        yield local, os.path.basename(local)
    elif os.path.isdir(local):
        base = os.path.basename(os.path.normpath(local))
        for root, dirs, files in os.walk(local):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
            for fn in files:
                full = os.path.join(root, fn)
                yield full, base + "/" + os.path.relpath(full, local).replace(os.sep, "/")
    else:
        die("路径不存在: " + local)


def cmd_upload(args):
    p = args.pop(0) if args else ""
    repo = args.pop(0) if args else ""
    opts = take_opts(args, ["--remote", "--branch", "-m"])
    msg = opts.get("-m") or opts.get("--message") or "upload via gie"
    remote_dir = (opts.get("--remote") or "").strip("/")
    branch = opts.get("--branch")
    if not p or not repo or not args:
        die("用法: gie upload <gh|ge> <owner/repo> <本地文件或目录...> [--remote 远端目录] [--branch BR] [-m 信息]")
    pr = get_provider(p)
    n, fail = 0, 0
    for local in args:
        for full, rel in _walk(local):
            dst = (remote_dir + "/" + rel).lstrip("/") if remote_dir else rel
            data = open(full, "rb").read()
            try:
                r = pr.put_file(repo, dst, data, msg, branch)
                sha = ((r or {}).get("content") or {}).get("sha", "")
                print("UP   %-60s %8s  %s" % (dst, human(len(data)), sha[:10]))
                n += 1
            except ApiError as e:
                print("FAIL %-60s %s" % (dst, e), file=sys.stderr)
                fail += 1
    print("完成: %d 成功, %d 失败 -> %s %s" % (n, fail, p, repo))
    sys.exit(0 if fail == 0 else 1)


def cmd_download(args):
    p = args.pop(0) if args else ""
    repo = args.pop(0) if args else ""
    opts = take_opts(args, ["--branch"])
    branch = opts.get("--branch")
    remote = args.pop(0) if args else ""
    local = args.pop(0) if args else os.path.basename(remote.rstrip("/")) or "download.bin"
    if not p or not repo or not remote:
        die("用法: gie download <gh|ge> <owner/repo> <远端路径> [本地路径] [--branch BR]")
    pr = get_provider(p)
    try:
        d = pr.list_dir(repo, remote, branch)
    except ApiError as e:
        if e.code != 404:
            raise
        d = None
    if d is not None and isinstance(d, list):
        # 递归下载目录
        os.makedirs(local, exist_ok=True)
        cnt = _download_dir(pr, repo, remote, branch, local)
        print("下载目录完成: %d 个文件 -> %s" % (cnt, local))
        return
    if d is not None and isinstance(d, dict) and d.get("type") == "dir":
        os.makedirs(local, exist_ok=True)
        cnt = _download_dir(pr, repo, remote, branch, local)
        print("下载目录完成: %d 个文件 -> %s" % (cnt, local))
        return
    data, sha = pr.get_file(repo, remote, branch)
    if os.path.isdir(local):
        local = os.path.join(local, os.path.basename(remote.rstrip("/")))
    os.makedirs(os.path.dirname(os.path.abspath(local)) or ".", exist_ok=True)
    with open(local, "wb") as f:
        f.write(data)
    print("DOWN %s  %s  %s" % (remote, human(len(data)), local))


def _download_dir(pr, repo, remote, branch, local_dir):
    cnt = 0
    items = pr.list_dir(repo, remote, branch)
    if isinstance(items, dict):
        items = [items]
    for it in items:
        name = it.get("name") or os.path.basename(it.get("path", ""))
        rp = (remote.rstrip("/") + "/" + name) if remote.strip("/") else name
        if it.get("type") == "dir":
            sub = os.path.join(local_dir, name)
            os.makedirs(sub, exist_ok=True)
            cnt += _download_dir(pr, repo, rp, branch, sub)
        else:
            data, _ = pr.get_file(repo, rp, branch)
            with open(os.path.join(local_dir, name), "wb") as f:
                f.write(data)
            cnt += 1
    return cnt


def cmd_rm(args):
    p = args.pop(0) if args else ""
    repo = args.pop(0) if args else ""
    opts = take_opts(args, ["--branch", "-m"])
    remote = args.pop(0) if args else ""
    if not p or not repo or not remote:
        die("用法: gie rm <gh|ge> <owner/repo> <远端路径> [--branch BR] [-m 信息]")
    pr = get_provider(p)
    sha = pr._sha(repo, remote, opts.get("--branch"))
    if not sha:
        die("远端不存在: " + remote)
    pr.del_file(repo, remote, opts.get("-m") or "delete via gie", opts.get("--branch"), sha)
    print("DEL  " + remote)


def cmd_sync(args):
    src_p = args.pop(0) if args else ""
    src_repo = args.pop(0) if args else ""
    dst_p = args.pop(0) if args else ""
    dst_repo = args.pop(0) if args else ""
    opts = take_opts(args, ["--prefix", "--branch", "-m"])
    if not dst_repo:
        die("用法: gie sync <gh|ge> <src owner/repo> <gh|ge> <dst owner/repo> [--prefix 子目录] [--branch BR] [-m 信息]")
    src = get_provider(src_p)
    dst = get_provider(dst_p)
    branch = opts.get("--branch")
    prefix = (opts.get("--prefix") or "").strip("/")
    msg = opts.get("-m") or "sync via gie"
    files = []

    def walk(path):
        items = src.list_dir(src_repo, path, branch)
        if isinstance(items, dict):
            items = [items]
        for it in items:
            rp = it.get("path") or ((path.rstrip("/") + "/" + it["name"]).lstrip("/"))
            if it.get("type") == "dir":
                walk(rp)
            else:
                files.append(rp)

    walk("")
    n, fail = 0, 0
    for rp in files:
        data, _ = src.get_file(src_repo, rp, branch)
        target = (prefix + "/" + rp).lstrip("/") if prefix else rp
        try:
            dst.put_file(dst_repo, target, data, "%s (%s)" % (msg, rp), branch)
            print("SYNC %-60s %8s" % (target, human(len(data))))
            n += 1
        except ApiError as e:
            print("FAIL %-60s %s" % (target, e), file=sys.stderr)
            fail += 1
    print("同步完成: %d 成功, %d 失败  %s/%s -> %s/%s" % (n, fail, src_p, src_repo, dst_p, dst_repo))
    sys.exit(0 if fail == 0 else 1)


def cmd_ci(args):
    sub = args.pop(0) if args else ""
    p = args.pop(0) if args else ""
    repo = args.pop(0) if args else ""
    if not sub or not p or not repo:
        die("用法: gie ci list|run|runs <gh|ge> <owner/repo> ...")
    pr = get_provider(p)
    if sub == "list":
        for w in pr.workflows(repo):
            if p == "gh":
                print("%-40s %-30s %s" % (w.get("id"), w.get("name"), w.get("path")))
            else:
                print("%-10s %-30s %s" % (w.get("id"), w.get("name"), (w.get("push_events") if isinstance(w, dict) else "")))
    elif sub == "run":
        if not args:
            die("用法: gie ci run <gh|ge> <owner/repo> <workflow文件或ID|hook_id> [--ref main] [--input k=v ...] [--watch]")
        wf = args.pop(0)
        opts = take_opts(args, ["--ref"])
        inputs = parse_inputs(args)
        watch = has_flag(args, "--watch")
        ref = opts.get("--ref") or ("main" if p == "gh" else "master")
        if p == "gh":
            wfs = pr.workflows(repo)
            hit = [w for w in wfs if w.get("path") == wf or str(w.get("id")) == str(wf) or w.get("name") == wf]
            if hit:
                wf = os.path.basename(hit[0]["path"])
        r = pr.trigger(repo, wf, ref, inputs)
        print("已触发:", json.dumps(r, ensure_ascii=False))
        if watch and p == "gh":
            _watch_gh(pr, repo, ref)
    elif sub == "runs":
        opts = take_opts(args, ["--limit"])
        lim = int(opts.get("--limit") or 5)
        for r in pr.runs(repo, lim):
            if p == "gh":
                print("#%-12s %-9s %-8s %-12s %s  %s" % (r.get("id"), r.get("status"), r.get("conclusion") or "-",
                                                         (r.get("head_branch") or "")[:12], r.get("name", "")[:28], r.get("created_at", "")[:19]))
            else:
                print("%-10s %s  %s" % ((r.get("sha") or "")[:10], r.get("date", "")[:19], (r.get("message") or "")[:60]))
    else:
        die("用法: gie ci list|run|runs ...")


def _watch_gh(pr, repo, ref):
    before = {r["id"] for r in pr.runs(repo, 20)}
    rid = None
    for _ in range(30):
        time.sleep(3)
        for r in pr.runs(repo, 20):
            if r["id"] not in before and (r.get("head_branch") == ref or not ref):
                rid = r["id"]
                break
        if rid:
            break
    if not rid:
        print("未发现新的运行记录")
        return
    print("运行 #%s 已启动，等待结束..." % rid)
    for _ in range(200):
        time.sleep(5)
        runs = pr._j("GET", "/repos/%s/actions/runs/%s" % (repo, rid))
        st, cc = runs.get("status"), runs.get("conclusion")
        if st == "completed":
            print("结果: %s  %s" % (cc, runs.get("html_url", "")))
            return
    print("仍在运行，请用 `gie ci runs` 查看")


COMMANDS = {
    "status": cmd_status, "repo": cmd_repo, "ls": cmd_ls, "upload": cmd_upload,
    "download": cmd_download, "rm": cmd_rm, "sync": cmd_sync, "ci": cmd_ci,
}


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__.strip())
        return
    fn = COMMANDS.get(a[0])
    if not fn:
        die("未知命令: %s（gie --help 查看用法）" % a[0])
    try:
        fn(a[1:])
    except ApiError as e:
        die("%s" % e)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
