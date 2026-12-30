#!/usr/bin/env python3
# usage: aptf.py <apt build folder> <first seed> <seconds> [seeds to show...]
# Random package archives and random apt commands, with the real dpkg in a small root folder.
import os, random, re, shutil, subprocess, sys, time
B, SEED, SECS = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:]))
W = f"/dev/shm/aptf{os.getpid()}"; E = dict(os.environ, LD_LIBRARY_PATH=f"{B}/apt-pkg:{B}/apt-private", LC_ALL="C", DEBIAN_FRONTEND="noninteractive", APT_CONFIG=f"{W}/apt.conf", PAGER="cat")
NOLOG = os.environ.get("KEEP")
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, env=E, timeout=60, **k)
def dep(R, N, me, rel):
    o = R.choice([x for x in N if x != me]); v = R.random()
    s = o + (f" (>= {R.choice([1, 2, 3])})" if v < .25 else f" (<< {R.choice([2, 3])})" if v < .3 else f" (= {R.choice([1, 2])})" if v < .36 else "")
    if rel in ("Depends", "Recommends") and R.random() < .25: s += " | " + R.choice([x for x in N if x != me])
    return s
def setup(R):
    shutil.rmtree(W, ignore_errors=True)
    for d in ("r/var/lib/dpkg/info", "r/var/lib/dpkg/updates", "r/var/lib/apt/lists/partial", "r/var/cache/apt/archives/partial", "r/var/log/apt", "r/etc/apt/preferences.d", "r/etc/apt/apt.conf.d", "r/tmp", "repo"): os.makedirs(f"{W}/{d}")
    open(f"{W}/r/var/lib/dpkg/status", "w").close(); open(f"{W}/r/var/lib/dpkg/available", "w").close()
    open(f"{W}/apt.conf", "w").write(f'''Dir "{W}/r"; Dir::State "{W}/r/var/lib/apt/"; Dir::Cache "{W}/r/var/cache/apt/"; Dir::Etc "{W}/r/etc/apt/"; Dir::Log "{W}/r/var/log/apt/"; Dir::Bin::apt-key "/bin/true"; Dir::Bin::methods "{B}/methods"; Dir::Bin::dpkg "/usr/bin/dpkg"; APT::Architecture "amd64"; APT::Architectures {{"amd64";}};
DPkg::Options {{"--root={W}/r"; "--force-not-root"; "--force-bad-path"; "--force-unsafe-io"; "--no-triggers"; "--log=/dev/null";}}; Dir::State::status "{W}/r/var/lib/dpkg/status"; APT::Sandbox::User "root"; Acquire::Languages "none"; Dpkg::Use-Pty "false"; APT::Get::Assume-Yes "true"; DPkg::Path ""; Acquire::AllowInsecureRepositories "true"; APT::Get::AllowUnauthenticated "true"; DPkg::Inhibit-Shutdown "false"; Binary::apt::Pager "false"; APT::Color "0";
''')
    N = [f"p{i}" for i in range(R.choice([6, 9, 13]))]; V = {}; idx = []
    for n in N:
        for v in sorted(R.sample([1, 2, 3], R.choice([1, 2, 2, 3]))):
            f = {}
            for rel, p in (("Depends", .55), ("Recommends", .3), ("Suggests", .1), ("Conflicts", .08), ("Breaks", .08), ("Replaces", .05), ("Pre-Depends", .04)):
                if R.random() < p: f[rel] = ", ".join(dep(R, N + ["virt"], n, rel) for _ in range(R.choice([1, 1, 2])))
            if R.random() < .15: f["Provides"] = R.choice(["virt", "virt (= 2)", R.choice(N)])
            if R.random() < .1: f["Section"] = "oldlibs"
            V[n, v] = f; d = f"{W}/repo/{n}_{v}"; os.makedirs(d + "/DEBIAN"); os.makedirs(d + f"/usr/share/{n}"); open(d + f"/usr/share/{n}/f", "w").write(str(v))
            c = f"Package: {n}\nVersion: {v}\nArchitecture: amd64\nMaintainer: x <x@example.org>\n" + "".join(f"{a}: {b}\n" for a, b in f.items()) + "Description: test\n"; open(d + "/DEBIAN/control", "w").write(c)
            r = sh("dpkg-deb", "-Znone", "--root-owner-group", "-b", d, d + ".deb"); assert r.returncode == 0, r.stderr
            h = sh("sha256sum", d + ".deb").stdout.split()[0]; idx.append(((n, v), c.replace("Description", f"Filename: ./{n}_{v}.deb\nSize: {os.path.getsize(d + '.deb')}\nSHA256: {h}\nDescription")))
    open(f"{W}/r/etc/apt/sources.list", "w").write(f"deb [trusted=yes] file:{W}/repo ./\n"); return N, V, idx
def publish(idx, lim): open(f"{W}/repo/Packages", "w").write("\n".join(c for (n, v), c in idx if v <= lim)); return sh(f"{B}/cmdline/apt-get", "update")
def state():
    S = {}; 
    for p in open(f"{W}/r/var/lib/dpkg/status").read().split("\n\n"):
        m = dict(l.split(": ", 1) for l in p.splitlines() if ": " in l and l[0] != " ")
        if m and m["Status"].endswith(" installed"): S[m["Package"]] = [int(m["Version"]), "", m["Status"].split()[0] == "hold"]
    x = f"{W}/r/var/lib/apt/extended_states"
    if os.path.exists(x):
        for p in open(x).read().split("\n\n"):
            m = dict(l.split(": ", 1) for l in p.splitlines() if ": " in l)
            if m and m.get("Auto-Installed") == "1" and m["Package"] in S: S[m["Package"]][1] = "auto"
    return S
def sat(clause, S, V):
    for a in clause.split(" | "):
        m = re.match(r"(\S+)(?: \((\S+) (\d)\))?", a); ok = lambda x: m[2] is None or (x is not None and {">=": x >= int(m[3]), "<<": x < int(m[3]), "=": x == int(m[3])}[m[2]])
        if m[1] in S and ok(S[m[1]][0]): return [m[1]] 
        for q, s in S.items():
            for pr in V[q, s[0]].get("Provides", "").split(", "):
                pm = re.match(r"(\S+)(?: \(= (\d)\))?", pr)
                if pm and pm[1] == m[1] and ok(int(pm[2]) if pm[2] else None): return [q]
    return []
def allsat(clause, S, V):
    o = []
    for a in clause.split(" | "):
        while True:
            x = sat(a, {k: v for k, v in S.items() if k not in o}, V)
            if not x: break
            o += x
    return o
def needed(S, V):
    seen = [p for p in S if not S[p][1]]
    for p in seen:
        f = V[p, S[p][0]]
        for rel in ("Pre-Depends", "Depends", "Recommends", "Suggests"):
            for cl in filter(None, f.get(rel, "").split(", ")):
                for q in allsat(cl, S, V):
                    if q not in seen: seen.append(q)
    return set(seen)
def broken(S, V):
    o = []
    for p in S:
        f = V[p, S[p][0]]
        for rel in ("Pre-Depends", "Depends"):
            for cl in filter(None, f.get(rel, "").split(", ")):
                if not sat(cl, S, V): o.append(f"{p} {rel} {cl}")
        for rel in ("Conflicts", "Breaks"):
            for cl in filter(None, f.get(rel, "").split(", ")):
                x = [q for q in allsat(cl, S, V) if q != p]
                if x: o.append(f"{p} {rel} {cl}")
    return o
def round_(seed, show=False):
    R = random.Random(seed); N, V, idx = setup(R); lim = R.choice([1, 2, 3]); publish(idx, lim); log = []; bad = None; prev = None
    for step in range(R.choice([5, 9, 14])):
        a, b = R.sample(N, 2); S0 = state(); inst = sorted(S0); i = R.choice(inst) if inst else a; k = R.random(); named = {a, b, i}; undo = False
        if k < .36: c = ["apt" if R.random() < .5 else "apt-get", "install"] + R.choice([[a], [a], [a, b], [a, i + "-"], [f"{a}={R.choice([1, 2, 3])}", "--allow-downgrades"], ["--no-install-recommends", a], ["--reinstall", i], ["--mark-auto", a], [a + "+", i + "-"]])
        elif k < .46: c = ["apt-get", R.choice(["remove", "purge", "autoremove"]), i]
        elif k < .54: c = [R.choice(["apt", "apt-get"]), R.choice(["autoremove", "autoremove", "autopurge"])]
        elif k < .66:
            if lim < 3: lim += 1; publish(idx, lim)
            c = R.choice([["apt-get", "upgrade"], ["apt", "upgrade"], ["apt", "full-upgrade"], ["apt-get", "dist-upgrade", "--auto-remove"]])
        elif k < .74: c = ["apt-mark", R.choice(["auto", "manual", "hold", "unhold", "minimize-manual"])] + [i]; c = c[:2] if c[1] == "minimize-manual" else c
        elif k < .78: c = ["apt-get", "install", "-f"]
        elif prev is not None: c = ["apt", "history-undo", "LAST"]; undo = True
        else: continue
        H = f"{W}/r/var/log/apt/history.log"; h0 = os.path.getsize(H) if os.path.exists(H) else 0
        if undo:
            n = sh(f"{B}/cmdline/apt", "history-list").stdout; ids = [l.split()[0] for l in n.splitlines() if re.match(r"\s*\d+\s", l)]
            if not ids: continue
            c[2] = str(max(map(int, ids))); c.append("--allow-downgrades")
        r = sh(f"{B}/cmdline/{c[0]}", *c[1:]); S1 = state(); h = open(H).read()[h0:] if os.path.exists(H) else ""
        gone = {p for p in S0 if p not in S1}; new = {p for p in S1 if p not in S0}
        log.append(f"$ {' '.join(c)}   -> {r.returncode} " + (f"removed {sorted(gone)} " if gone else "") + (f"new {sorted((p, *S1[p][:2]) for p in new)} " if new else "") + " ".join(f"{p}:{S0[p][0]}{S0[p][1]}>{S1[p][0]}{S1[p][1]}" for p in S1 if p in S0 and S0[p] != S1[p]) + (" " + (r.stderr.strip().splitlines() or [""])[-1][:150] if r.returncode else ""))
        br = broken(S1, V)
        if br: bad = f"broken: {br[0]}"
        elif r.returncode and S0 != S1: bad = "failed but changed: " + (r.stderr.strip().splitlines() or [""])[-1][:80]
        elif "Segmentation" in r.stderr or r.returncode < 0: bad = f"died {r.returncode}"
        elif c[1] in ("upgrade", "autoremove", "autopurge") and len(c) == 2:
            if c[1] == "upgrade" and gone: bad = f"upgrade removed"
            if c[1] != "upgrade":
                nd = needed(S0, V)
                if gone & nd: bad = f"autoremove took a needed package {sorted(gone & nd)}"
                if any(not S0[p][1] for p in gone): bad = "autoremove took a manual package"
                if new or any(S0[p] != S1[p] for p in S1 if p in S0): bad = "autoremove changed more"
        elif c[1] in ("remove", "purge") and any(p != i and not S0[p][1] and i not in [q for rel in ("Depends", "Pre-Depends") for cl in V[p, S0[p][0]].get(rel, "").split(", ") if cl for q in allsat(cl, S0, V)] for p in gone) and len(gone) < 3: bad = "remove took an unrelated manual package"
        for p in S0:
            if S0[p][2] and p in S1 and S1[p][0] != S0[p][0]: bad = f"hold ignored by {c[1]}"
            if S0[p][2] and p in gone: bad = f"held package removed by {c[1]}"
            if p in S1 and S0[p][1] != S1[p][1] and c[0] != "apt-mark" and not (c[1] == "install" and p in named) and not undo: bad = f"auto mark changed by {c[1]}: {S0[p][1] or 'manual'} to {S1[p][1] or 'manual'}"
        if undo and r.returncode == 0:
            want, got = prev, S1
            if {k: v[0] for k, v in want.items()} != {k: v[0] for k, v in got.items()}: bad = "undo: other packages than before"
            elif {k: v[:2] for k, v in want.items()} != {k: v[:2] for k, v in got.items()}: bad = "undo: other marks than before"
            prev = None
        elif h and r.returncode == 0: prev = S0
        elif S0 != S1: prev = None
        hc = {}
        for l in h.splitlines():
            m = re.match(r"(Install|Upgrade|Downgrade|Remove|Purge): (.*)", l)
            if m:
                for p, v in re.findall(r"(\w+):amd64 \((.*?)\)", m[2]): hc[p] = m[1]
        real = {p: "Install" for p in new} | {p: "Remove" for p in gone} | {p: "Upgrade" if S1[p][0] > S0[p][0] else "Downgrade" for p in S1 if p in S0 and S0[p][0] != S1[p][0]}
        if r.returncode == 0 and {k: v.replace("Purge", "Remove") for k, v in hc.items() if not (v == "Purge" and k not in S0)} != real: bad = bad or f"history tells another story"
        if bad:
            if show: log.append(r.stdout[-1500:] + r.stderr[-600:]); log.append(str(S0)); log.append(str(S1))
            return bad, log, V, lim
    return None, log, V, lim
if SHOW:
    for s in SHOW:
        b, l, V, lim = round_(s, True); print("=====", s, b, "limit", lim); print("\n".join(l)); [print(k, v) for k, v in V.items() if k[1] <= lim]
    sys.exit()
end = time.time() + SECS; s = SEED; C = {}; steps = fails = 0
while time.time() < end:
    b, l, *_ = round_(s); steps += len(l); fails += sum("-> 0" not in x for x in l)
    if b: C.setdefault(re.sub(r"\d+", "N", b), []).append(s)
    s += 1
print(f"rounds {s-SEED}, commands {steps}, refused {fails}, bad {sum(map(len, C.values()))}")
for k, v in sorted(C.items(), key=lambda a: -len(a[1])): print(len(v), k, v[:5])
shutil.rmtree(W, ignore_errors=True)
