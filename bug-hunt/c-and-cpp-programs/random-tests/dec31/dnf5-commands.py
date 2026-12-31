#!/usr/bin/env python3
# usage: dnff.py <first seed> <seconds> [seeds to show...]     DNF=<path to dnf5>
# Random rpm repositories with groups, random dnf5 commands in a small root folder, real rpm.
import collections, json, os, random, re, shutil, subprocess, sys, time
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); SHOW = list(map(int, sys.argv[3:])); DNF = os.environ.get("DNF", "dnf5"); W = f"/t/d{os.getpid()}"; U = "/t/uni"; NU = 24
E = dict(os.environ, LC_ALL="C", HOME="/t")
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, env=E, timeout=60, **k)
def universe(u):
    d = f"{U}/{u}"
    if os.path.exists(d + "/meta.json"): 
        m = json.load(open(d + "/meta.json")); return m["N"], {tuple(k.split("-")): v for k, v in m["V"].items()}, m["G"]
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d + "/b"); R = random.Random(u + 7); N = [f"p{i}" for i in range(R.choice([7, 10, 13]))]; V = {}
    def dep(me):
        o = R.choice([x for x in N if x != me] + ["virt"]); v = R.random(); return o + (f" >= {R.choice([1, 2, 3])}" if v < .25 else f" < {R.choice([2, 3])}" if v < .3 else f" = {R.choice([1, 2])}" if v < .35 else "")
    for n in N:
        for v in sorted(R.sample([1, 2, 3], R.choice([1, 2, 2, 3]))):
            f = {}
            for rel, p in (("Requires", .55), ("Recommends", .3), ("Suggests", .1), ("Supplements", .06), ("Conflicts", .06), ("Obsoletes", .05), ("Enhances", .04)):
                if R.random() < p: f[rel] = [dep(n) for _ in range(R.choice([1, 1, 2]))]
            if R.random() < .1 and "Requires" in f: f["Requires"] = [f"({R.choice(N)} or {R.choice(N)})"]
            if R.random() < .15: f["Provides"] = [R.choice(["virt", "virt = 2"])]
            V[n, str(v)] = f
            open(f"{d}/{n}.spec", "w").write(f"Name: {n}\nVersion: {v}\nRelease: 1\nSummary: t\nLicense: MIT\nBuildArch: noarch\n" + "".join(f"{a}: {b}\n" for a, bs in f.items() for b in bs) + f"%description\nt\n%install\nmkdir -p %{{buildroot}}/usr/share/{n}\necho {v} > %{{buildroot}}/usr/share/{n}/f\n%files\n/usr/share/{n}\n")
            r = sh("rpmbuild", "-bb", "--quiet", "--define", f"_topdir {d}/b", "--define", f"_rpmdir {d}/r{v}", f"{d}/{n}.spec"); assert r.returncode == 0, r.stderr
    G = {f"g{i}": {"mandatory": R.sample(N, 2), "default": R.sample(N, R.choice([1, 2])), "optional": R.sample(N, 1)} for i in range(3)}
    c = '<?xml version="1.0" encoding="UTF-8"?><comps>' + "".join(f"<group><id>{g}</id><name>{g}</name><description/><default>false</default><uservisible>true</uservisible><packagelist>" + "".join(f'<packagereq type="{t}">{p}</packagereq>' for t, ps in m.items() for p in ps) + "</packagelist></group>" for g, m in G.items()) + '<environment><id>env1</id><name>env1</name><description/><grouplist><groupid>g0</groupid><groupid>g1</groupid></grouplist></environment></comps>'
    open(d + "/comps.xml", "w").write(c)
    for lim in (1, 2, 3):
        os.makedirs(f"{d}/repo{lim}")
        for v in range(1, lim + 1):
            for a, _, fs in os.walk(f"{d}/r{v}"):
                for x in fs: os.link(f"{a}/{x}", f"{d}/repo{lim}/{x}")
        r = sh("createrepo_c", "-q", "-g", d + "/comps.xml", f"{d}/repo{lim}"); assert r.returncode == 0, r.stderr
    json.dump({"N": N, "V": {"-".join(k): v for k, v in V.items()}, "G": G}, open(d + "/meta.json", "w")); return N, V, G
class Box:
    def __init__(s, u): s.u = u; shutil.rmtree(W, ignore_errors=True); os.makedirs(W + "/root/etc/dnf"); os.makedirs(W + "/repos"); open(W + "/dnf.conf", "w").write("[main]\ngpgcheck=0\nkeepcache=0\n"); s.lim = 1
    def repo(s, lim): s.lim = lim; open(W + "/repos/x.repo", "w").write(f"[x]\nname=x\nbaseurl=file://{U}/{s.u}/repo{lim}\nenabled=1\ngpgcheck=0\nmetadata_expire=0\n")
    def dnf(s, *a): return sh(DNF, "-y", f"--installroot={W}/root", "--use-host-config", f"--config={W}/dnf.conf", f"--setopt=reposdir={W}/repos", f"--setopt=cachedir={W}/cache", f"--setopt=system_cachedir={W}/cache", f"--setopt=logdir={W}/log", "--setopt=plugins=False", "--releasever=1", *a)
    def state(s):
        r = s.dnf("repoquery", "--installed", "--qf", "%{name} %{version} %{reason}\\n"); S = {}
        for l in r.stdout.splitlines():
            m = re.match(r"(p\d+) (\d) (.*)$", l)
            if m: S[m[1]] = [m[2], m[3]]
        return S
    def groups(s): return tuple(sorted(l.split()[0] for l in s.dnf("group", "list", "--installed").stdout.splitlines() if re.match(r"g\d", l)))
    def last(s): ids = [int(l.split()[0]) for l in s.dnf("history", "list").stdout.splitlines() if re.match(r"\s*\d+\s", l)]; return max(ids) if ids else 0
def round_(seed, show=False):
    R = random.Random(seed); u = seed % NU; N, V, G = universe(u); b = Box(u); b.repo(R.choice([1, 2, 3])); log = []; hist = []; bad = None; S1 = {}; g1 = (); I1 = 0; hist = {0: ({}, ())}
    for step in range(R.choice([4, 7, 10])):
        x, y = R.sample(N, 2); S0, g0, I0 = S1, g1, I1; inst = sorted(S0); i = R.choice(inst) if inst else x; k = R.random(); kind = ""; want = None
        if k < .3: c = ["install"] + R.choice([[x], [x], [x, y], [f"{x}-{R.choice([1, 2, 3])}"], ["--setopt=install_weak_deps=False", x]])
        elif k < .38: c = ["remove", i] + R.choice([[], [], ["--noautoremove"]])
        elif k < .44: c = ["autoremove"]
        elif k < .53:
            if b.lim < 3 and R.random() < .8: b.repo(b.lim + 1)
            c = R.choice([["upgrade"], ["upgrade", i], ["distro-sync"], ["downgrade", i]])
        elif k < .58: c = ["reinstall", i]
        elif k < .63: c = ["mark", R.choice(["user", "dependency", "weak"]), i]
        elif k < .67: c = ["swap", i, x]
        elif k < .76: c = ["group", R.choice(["install", "install", "remove", "upgrade"]), R.choice(list(G))] + R.choice([[], ["--with-optional"] if 0 else []])
        elif I0 == 0: continue
        elif k < .9: j = I0; c = ["history", "undo", str(j)]; kind = "undo"; want = hist.get(j - 1)
        elif k < .97: j = R.choice(list(hist)); c = ["history", "rollback", str(j)]; kind = "rollback"; want = hist[j]
        else: c = ["history", "redo", str(I0)]; kind = "redo"
        r = b.dnf(*c); S1 = b.state(); g1 = b.groups(); I1 = b.last(); gone = sorted(p for p in S0 if p not in S1); new = sorted((p, *S1[p]) for p in S1 if p not in S0); chg = [f"{p}:{'/'.join(S0[p])}>{'/'.join(S1[p])}" for p in S1 if p in S0 and S0[p] != S1[p]]
        log.append(f"$ dnf5 {' '.join(c)}   -> {r.returncode} [{I1}] " + (f"removed {[(p, S0[p][1]) for p in gone]} " if gone else "") + (f"new {new} " if new else "") + " ".join(chg) + (f" groups {g0}>{g1}" if g0 != g1 else "") + (" ERR " + " / ".join(r.stderr.strip().splitlines()[:3])[:240] if r.returncode else ""))
        if r.returncode < 0: bad = "died"
        elif r.returncode and S0 != S1: bad = "failed but changed"
        elif kind and want is not None and r.returncode == 0:
            if {p: v[0] for p, v in want[0].items()} != {p: v[0] for p, v in S1.items()}: bad = f"{kind}: other packages"
            elif want[0] != S1: bad = f"{kind}: other reasons"
            elif want[1] != g1: bad = f"{kind}: other groups"
        elif c[0] == "autoremove" and any(S0[p][1] in ("User", "Group") for p in gone): bad = "autoremove took a user package"
        elif c[0] == "autoremove" and (new or chg): bad = "autoremove changed more"
        elif c[0] in ("upgrade", "reinstall", "downgrade") and any(c0.split(">")[0].split("/")[1] != c0.split(">")[1].split("/")[1] for c0 in chg): bad = f"reason changed by {c[0]}"
        elif c[0] == "group" and c[1] == "remove" and any(S0[p][1] == "User" for p in gone): bad = "group remove took a user package"
        elif c[0] == "remove" and any(p != i and S0[p][1] in ("User", "Group") and not any(q.split()[0] in gone or q.startswith(("(", "virt")) for q in V[p, S0[p][0]].get("Requires", [])) for p in gone): bad = "remove took an unrelated user package"
        elif c[0] in ("upgrade", "install", "reinstall") and gone and not any(o.split()[0] in gone for f in V.values() for o in f.get("Obsoletes", [])): bad = f"{c[0]} removed a package"
        if I1 > I0: hist = {j: v for j, v in hist.items() if j <= I0}; hist[I1] = (S1, g1)
        else: hist[I0] = (S1, g1)
        if bad:
            if show: log += [r.stdout[-2500:], r.stderr[-900:], f"want {want}", f"before {S0}", f"after {S1}"]
            break
    return bad, log, V, G
if SHOW:
    for s in SHOW:
        b, l, V, G = round_(s, True); print("=====", s, b); print("\n".join(l)); print(G); [print(k, v) for k, v in V.items()]
    shutil.rmtree(W, ignore_errors=True); sys.exit()
end = time.time() + SECS; s = SEED; C = {}; steps = fails = 0
while time.time() < end:
    b, l, *_ = round_(s); steps += len(l); fails += sum("-> 0" not in x for x in l)
    if b: C.setdefault(b, []).append(s)
    s += 1
print(f"rounds {s-SEED}, commands {steps}, refused {fails}, bad {sum(map(len, C.values()))}")
for k, v in sorted(C.items(), key=lambda a: -len(a[1])): print(len(v), k, v[:6])
shutil.rmtree(W, ignore_errors=True)
