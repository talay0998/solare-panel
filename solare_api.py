#!/usr/bin/env python3
"""solare_api.py <account> <server(id|identifier|name)> <start|restart|stop|kill|overview>"""
import os, sys, json, ssl, urllib.request, urllib.error, http.cookiejar

ACC = json.loads(os.environ.get("SOLARE_ACCOUNTS", "{}"))


def main():
    acc, target, sig = sys.argv[1], sys.argv[2], sys.argv[3]
    login, pw = ACC[acc]
    ctx = ssl.create_default_context()
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [("User-Agent", "Mozilla/5.0"), ("Accept", "application/json"),
                     ("Origin", "https://me.solare.cc"), ("Referer", "https://me.solare.cc/")]

    def call(m, p, b=None, csrf=None):
        h = {}
        if csrf:
            h["X-CSRF-Token"] = csrf
        d = None
        if b is not None:
            d = json.dumps(b).encode()
            h["Content-Type"] = "application/json"
        try:
            r = op.open(urllib.request.Request("https://me.solare.cc/api" + p, data=d, headers=h, method=m), timeout=25)
            return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    st, t = call("GET", "/session")
    csrf = json.loads(t)["csrf"]
    st, t = call("POST", "/auth/login", {"login": login, "password": pw}, csrf)
    if st != 200:
        sys.exit("login failed: %s %s" % (st, t[:200]))
    st, t = call("GET", "/session")
    csrf = json.loads(t)["csrf"]
    st, t = call("GET", "/overview")
    j = json.loads(t)
    if sig == "overview":
        for s in j.get("servers", []):
            print(s.get("id"), s.get("name"), s.get("identifier"), (s.get("live") or {}).get("state"))
        return
    sid = None
    for s in j.get("servers", []):
        if str(s.get("id")) == target or s.get("identifier") == target or s.get("name") == target:
            sid = s.get("id")
    if sid is None:
        sys.exit("server not found")
    st, t = call("POST", "/servers/%s/power" % sid, {"signal": sig}, csrf)
    print(st, t[:300])


if __name__ == "__main__":
    main()
