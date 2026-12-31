import os, sys, random, subprocess, shutil, time, xml.etree.ElementTree as E
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/t/kp{os.getpid()}"; C = {}; now = [1.75e9]
def cli(*a, inp="pw\n" * 4):
    now[0] += 7; env = {**os.environ, "HOME": W, "QT_QPA_PLATFORM": "offscreen", "LC_ALL": "C.UTF-8", "LD_PRELOAD": "/usr/lib/x86_64-linux-gnu/faketime/libfaketime.so.1", "FAKETIME": "@" + time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now[0])), "TZ": "UTC"}
    return subprocess.run(["keepassxc-cli", *a], capture_output=True, text=True, input=inp, env=env, timeout=60)
def dump(db):
    x = E.fromstring(cli("export", "-q", "-f", "xml", db).stdout); out = {}; hist = {}; grp = {}
    def walk(g, path):
        n = path + "/" + (g.findtext("Name") or ""); grp[g.findtext("UUID")] = n
        for e in g.findall("Entry"):
            f = lambda e: tuple(sorted((s.findtext("Key"), s.findtext("Value") or "") for s in e.findall("String"))); out[e.findtext("UUID")] = (f(e), n); hist[e.findtext("UUID")] = [dict(f(h)) for h in e.findall("History/Entry")]
        for h in g.findall("Group"): walk(h, n)
    walk(x.find("Root/Group"), ""); return out, hist, grp
def one(seed):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); os.makedirs(W); A, B = W + "/a.kdbx", W + "/b.kdbx"; log = []; now[0] = 1.75e9; cnt = [0]
    r = cli("db-create", "-q", "-p", "-t", "100", A)
    if r.returncode: return "none", r.stderr[-200:], log
    def op(db):
        ents = [l for l in cli("ls", "-q", "-R", "-f", db).stdout.split("\n") if l and not l.startswith("Recycle") and "[empty]" not in l]; gs = [l for l in ents if l.endswith("/")]; es = [l for l in ents if not l.endswith("/")]; k = R.random(); cnt[0] += 1; pw = f"P{cnt[0]}"
        if k < .3 or not es: c = ["add", "-q", "-u", f"u{cnt[0]}", "-p", db, R.choice(gs + [""]) + f"e{cnt[0]}"]; i = f"pw\n{pw}\n{pw}\n"
        elif k < .6: c = ["edit", "-q", "-p", db, R.choice(es)]; i = f"pw\n{pw}\n{pw}\n"
        elif k < .68: c = ["edit", "-q", "-u", f"u{cnt[0]}", db, R.choice(es)]; i = "pw\n"
        elif k < .74: c = ["edit", "-q", "-t", f"t{cnt[0]}", db, R.choice(es)]; i = "pw\n"
        elif k < .82: c = ["mkdir", "-q", db, R.choice(gs + [""]) + f"g{cnt[0]}"]; i = "pw\n"
        elif k < .9 and gs: c = ["mv", "-q", db, R.choice(es), R.choice(gs)]; i = "pw\n"
        elif k < .96: c = ["rm", "-q", db, R.choice(es)]; i = "pw\n"
        elif gs: c = ["rmdir", "-q", db, R.choice(gs)]; i = "pw\n"
        else: return
        r = cli(*c, inp=i); log.append((os.path.basename(db), c[0], c[-2 if c[0] in ("mv",) else -1], c[-1] if c[0] == "mv" else "", pw if "-p" in c else "", r.returncode, r.stderr[-80:]))
        if r.returncode == 0 and "-p" in c: made.append(pw)
        if r.returncode == 0 and c[0] in ("rm", "rmdir"): dele.append(c[-1])
    made = []; dele = []
    for _ in range(R.randrange(1, 6)): op(A)
    shutil.copy(A, B)
    for rnd in range(R.randrange(1, 3)):
        for _ in range(R.randrange(1, 7)): op(R.choice([A, B]))
        r1 = cli("merge", "-q", "-s", A, B); r2 = cli("merge", "-q", "-s", B, A); log.append(("merge", r1.returncode, r2.returncode, r1.stderr[-80:]))
        a, ha, ga = dump(A); b, hb, gb = dump(B)
        if a != b: return "BAD", "differ", log + [{k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}]
        if ga != gb: return "BAD", "groups differ", log + [{k: (ga.get(k), gb.get(k)) for k in set(ga) | set(gb) if ga.get(k) != gb.get(k)}]
        have = {dict(v[0])["Password"] for v in a.values()} | {h.get("Password") for l in ha.values() for h in l}
        lost = [p for p in made if p not in have]
        if lost and not dele: return "BAD", "password lost", log + [lost]
        if lost: C["lost after rm"] = C.get("lost after rm", 0) + 1; return "LOST", "after rm", log + [lost]
    return "ok", "", log
if len(sys.argv) > 3: r = one(int(sys.argv[3])); print(*r[:2]); [print(l) for l in r[2]]; sys.exit()
T = time.time(); n = 0; ex = {}
while time.time() - T < SECS:
    s = SEED + n; n += 1; r, k, l = one(s); C[r] = C.get(r, 0) + 1
    if r != "ok": ex.setdefault((r, k), []).append(s)
print("rounds", n, C)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print(len(v), k, v[:6])
shutil.rmtree(W)
