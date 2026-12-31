import os, sys, random, subprocess, shutil, time, hashlib, json, base64, urllib.request, urllib.error
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/t/tr{os.getpid()}"; C = {}; PORT = 20000 + os.getpid() % 20000; sid = [""]
def benc(x):
    if isinstance(x, int): return b"i%de" % x
    if isinstance(x, str): x = x.encode()
    if isinstance(x, bytes): return b"%d:" % len(x) + x
    if isinstance(x, list): return b"l" + b"".join(map(benc, x)) + b"e"
    return b"d" + b"".join(benc(k) + benc(v) for k, v in sorted(x.items())) + b"e"
def rpc(m, **a):
    for _ in range(50):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/transmission/rpc", json.dumps({"method": m, "arguments": {k.replace("_", "-"): v for k, v in a.items()}}).encode(), {"X-Transmission-Session-Id": sid[0]}), timeout=10).read())
        except urllib.error.HTTPError as e: sid[0] = e.headers.get("X-Transmission-Session-Id", "")
        except (urllib.error.URLError, ConnectionError): time.sleep(.05)
    raise SystemExit("no answer")
def snap(): return {os.path.relpath(os.path.join(r, f), W + "/d"): hashlib.md5(open(os.path.join(r, f), "rb").read()).hexdigest() for r, _, fs in os.walk(W + "/d") for f in fs}
def start():
    global P; P = subprocess.Popen(["transmission-daemon", "-f", "-g", W + "/c", "-p", str(PORT), "-w", W + "/d", "--no-incomplete-dir", "-T", "-P", str(PORT + 20001), "--no-portmap", "-O", "-Y"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); rpc("session-get")
def stop(): P.terminate(); P.wait(20)
def wait(i):
    for _ in range(200):
        t = rpc("torrent-get", ids=[i], fields=["status", "percentDone", "name", "error", "errorString", "files", "downloadDir"])["arguments"]["torrents"]
        if t and t[0]["status"] in (0, 4, 6): return t[0]
        time.sleep(.03)
    return t and t[0]
def one(seed):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); os.makedirs(W + "/c"); os.makedirs(W + "/d"); log = []; T = {}; dirs = [""]
    for i in range(R.randrange(3)): d = R.choice(dirs) + f"D{i}/"; os.makedirs(W + "/d/" + d, exist_ok=True); dirs.append(d)
    start()
    try:
        for st in range(R.randrange(3, 14)):
            k = R.random(); b = snap(); ex = None
            if k < .35 or not T:
                loc = R.choice(dirs); name = R.choice(["Show", "Show S1", "Film", "x.mkv", "Album"]); pl = 16384; single = "." in name or R.random() < .2; files = {}
                for i in range(1 if single else R.randrange(1, 6)): files["" if single else R.choice(["", "", "sub/", "sub/deep/", "Subs/", ".h/"]) + R.choice("abcdefg") + R.choice([".mkv", ".nfo", ".srt", ""])] = R.randbytes(R.choice([1, 100, 16384, 20000, 40000]))
                if single: files = {"": list(files.values())[0]}
                full = {loc + name + ("/" + f if f else ""): c for f, c in files.items()}
                if any(os.path.lexists(W + "/d/" + p) for p in full) or (single and os.path.isdir(W + "/d/" + loc + name)) or any(any(os.path.isfile(W + "/d/" + "/".join(p.split("/")[:n])) for n in range(1, p.count("/") + 1)) for p in full) or any(q != p and q.startswith(p + "/") for p in full for q in full): continue
                have = R.random() < .85
                if have:
                    for p, c in full.items(): os.makedirs(os.path.dirname(W + "/d/" + p), exist_ok=True); open(W + "/d/" + p, "wb").write(c)
                data = b"".join(files.values()); info = {"name": name, "piece length": pl, "pieces": b"".join(hashlib.sha1(data[i:i + pl]).digest() for i in range(0, len(data), pl))}
                if single: info["length"] = len(data)
                else: info["files"] = [{"length": len(c), "path": f.split("/")} for f, c in files.items()]
                r = rpc("torrent-add", metainfo=base64.b64encode(benc({"info": info, "announce": "http://127.0.0.1:1/a"})).decode(), download_dir=W + "/d/" + loc.rstrip("/"), paused=R.random() < .5); a = r["arguments"].get("torrent-added")
                log.append(("add", loc, name, list(files), "data there" if have else "no data", r["result"]))
                if not a: return "none", r["result"], log
                t = wait(a["hashString"]); 
                if have and t["percentDone"] < 1: rpc("torrent-verify", ids=[a["hashString"]]); time.sleep(.1); t = wait(a["hashString"])
                T[a["hashString"]] = {"loc": loc, "files": {(name + "/" + f if f else name): hashlib.md5(c).hexdigest() for f, c in files.items()}, "have": have}; time.sleep(.05)
                a = snap(); want = {**b, **({p: hashlib.md5(c).hexdigest() for p, c in full.items()} if have else {})}
            elif k < .47:
                d = R.choice([""] + dirs + [os.path.dirname(p) + "/" for p in b if "/" in p]); p = d + R.choice(["mine", "note.txt", "a.part", "b.mkv.part", "cover.jpg"]) + R.choice(["", "", "2"])
                if os.path.lexists(W + "/d/" + p): continue
                c = R.randbytes(30); os.makedirs(os.path.dirname(W + "/d/" + p), exist_ok=True); open(W + "/d/" + p, "wb").write(c); log.append(("own file", p)); continue
            elif k < .62:
                i = R.choice(list(T)); t = T[i]; p = R.choice(list(t["files"])); parts = p.split("/"); n = R.randrange(1, len(parts) + 1); old = "/".join(parts[:n]); new = R.choice(["New", "Show", "n.mkv", "a.mkv", "sub"]); np = "/".join(parts[:n - 1] + [new]); 
                if os.path.lexists(W + "/d/" + t["loc"] + np): continue
                ex = [q for q in b if q.startswith(t["loc"] + old + "/")]; r = rpc("torrent-rename-path", ids=[i], path=old, name=new); log.append(("rename", old, new, r["result"])); time.sleep(.05)
                if r["result"] != "success": want = b
                else:
                    own = {t["loc"] + f for f in t["files"]}; nf = {(np + f[len(old):] if f == old or f.startswith(old + "/") else f): c for f, c in t["files"].items()}; want = {}
                    for q, c in b.items(): want[t["loc"] + np + q[len(t["loc"] + old):] if q == t["loc"] + old or q.startswith(t["loc"] + old + "/") else q] = c
                    t["files"] = nf
                    for j, u in T.items():
                        if j != i and any((u["loc"] + f).startswith(t["loc"] + old + "/") or u["loc"] + f == t["loc"] + old for f in u["files"]): return "ok", "shared folder", log
            elif k < .78:
                i = R.choice(list(T)); t = T[i]; new = R.choice(dirs + ["N1/", "N2/x/"]); mv = R.random() < .85
                if not mv or any(os.path.lexists(W + "/d/" + new + f) for f in t["files"]) and new != t["loc"]: continue
                r = rpc("torrent-set-location", ids=[i], location=W + "/d/" + new.rstrip("/"), move=True); log.append(("move", i, list(t["files"])[:2], t["loc"], new, r["result"])); time.sleep(.25); x = wait(i) or {"error": 0, "errorString": "gone"}; log.append((x["error"], x["errorString"][:80]))
                if x["error"]: return "refused", x["errorString"][:40], log
                own = {t["loc"] + f: new + f for f in t["files"]}; want = {own.get(q, q): c for q, c in b.items()}; t["loc"] = new
            elif k < .93:
                i = R.choice(list(T)); t = T.pop(i); dl = R.random() < .85; own = {t["loc"] + f for f in t["files"]}; r = rpc("torrent-remove", ids=[i], delete_local_data=dl); log.append(("remove", list(t["files"]), t["loc"], "with data" if dl else "", r["result"])); time.sleep(.25); want = {q: c for q, c in b.items() if not (dl and q in own)}
            else: stop(); start(); log.append("restart"); time.sleep(.1); want = b
            a = snap()
            if a != want:
                time.sleep(.6); a = snap()
            if a != want:
                l = [q for q in want if q not in a]; m = [q for q in a if q not in want]; own = {u["loc"] + f for u in T.values() for f in u["files"]}
                if [q for q in l if not (set(want.values()) - set(a.values()))] and not m: pass
                return "BAD" if set(want.values()) - set(a.values()) else "PLACE", str(log[-2 if isinstance(log[-1][0], int) else -1][0]) + (" left over" if not l else ""), log + [("gone", l, "extra", m)]
            C["steps"] = C.get("steps", 0) + 1
        return "ok", "", log
    finally: stop()
if len(sys.argv) > 3: r = one(int(sys.argv[3])); print(*r[:2]); [print(l) for l in r[2]]; sys.exit()
T0 = time.time(); n = 0; ex = {}
while time.time() - T0 < SECS:
    s = SEED + n; n += 1; r, k, l = one(s); C[r] = C.get(r, 0) + 1
    if r != "ok": ex.setdefault((r, str(k)), []).append(s)
print("rounds", n, C)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print(len(v), k, v[:6])
shutil.rmtree(W)
