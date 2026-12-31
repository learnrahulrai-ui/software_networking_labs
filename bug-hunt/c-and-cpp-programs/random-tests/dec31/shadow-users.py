#!/usr/bin/env python3
# usage: shf.py <first seed> <seconds> [seeds]   random useradd/usermod/... in a small root; files must fit together, others stay as they were
import os, random, shutil, subprocess, sys, time, re
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); SHOW = list(map(int, sys.argv[3:])); W = f"/t/sh{os.getpid()}"
def rd(f, n): 
    p = f"{W}/etc/{f}"; return [l.split(":") for l in open(p).read().splitlines() if l] if os.path.exists(p) else []
def st():
    P = {l[0]: l for l in rd("passwd", 7)}; S = {l[0]: l for l in rd("shadow", 9)}; G = {l[0]: l for l in rd("group", 4)}; GS = {l[0]: l for l in rd("gshadow", 4)}; U = [tuple(l) for l in rd("subuid", 3)]; SG = [tuple(l) for l in rd("subgid", 3)]
    H = {u: os.path.exists(W + l[5] + "/mine") and open(W + l[5] + "/mine").read() for u, l in P.items()}; return P, S, G, GS, U, SG, H
mem = lambda x: set(filter(None, x.split(",")))
def round_(seed):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); [os.makedirs(W + d) for d in ("/etc/skel", "/home", "/var/mail", "/tmp", "/etc/default")]; log = []; 
    open(W + "/etc/passwd", "w").write("root:x:0:0:root:/root:/bin/bash\n"); open(W + "/etc/shadow", "w").write("root:*:19000:0:99999:7:::\n"); open(W + "/etc/group", "w").write("root:x:0:\nwheel:x:10:\nusers:x:100:\n"); open(W + "/etc/gshadow", "w").write("root:*::\nwheel:*::\nusers:*::\n"); open(W + "/etc/subuid", "w").close(); open(W + "/etc/subgid", "w").close(); shutil.copy("/etc/login.defs", W + "/etc/login.defs")
    if R.random() < .1: open(W + "/etc/login.defs", "a").write("MAX_MEMBERS_PER_GROUP 2\n")
    N = ["ann", "bob", "bobby", "cy", "dev", "ops", "ann2"]; GN = ["dev", "ops", "web", "ann", "bob", "wheel", "users"]
    for step in range(R.choice([6, 12, 20])):
        a = st(); P, S, G, GS, U, SG, H = a; us = [u for u in P if u != "root"]; gs = [g for g in G if g != "root"]; u = R.choice(us) if us else R.choice(N); x = R.choice(N); g = R.choice(gs); g2 = R.choice(GN); k = R.random(); gl = ",".join(R.sample(gs, min(len(gs), R.choice([1, 2])))); touched = {u, x}; tg = {g2}
        if k < .28 or not us: c = ["useradd"] + R.choice([["-m"], ["-m"], [], ["-m", "-G", gl], ["-N", "-m"], ["-m", "-U"], ["-m", "-g", g], ["-r"], ["-M"], ["-m", "-o", "-u", "1001"], ["-m", "-F", "-r"]]) + [x]; u = x
        elif k < .42: c = ["usermod", "-l", x] + R.choice([[], ["-d", "/home/" + x, "-m"], ["-G", gl], ["-aG", gl]]) + [u]
        elif k < .55: c = ["usermod"] + R.choice([["-aG", gl], ["-G", gl], ["-rG", gl], ["-g", g], ["-L"], ["-U"], ["-u", str(R.choice([1001, 1005, 2000]))], ["-d", "/home/" + x, "-m"], ["-aG", g, "-g", R.choice(gs)], ["-v", "200000-200999"], ["-V", "100000-100100"], ["-c", "x"], ["-G", ""], ["-e", "1"]]) + [u]
        elif k < .68: c = ["userdel"] + R.choice([[], ["-r"], ["-rf"]]) + [u]
        elif k < .75: c = ["groupadd"] + R.choice([[], ["-r"], ["-g", "1003"], ["-U", ",".join(us[:2])]]) + [g2]
        elif k < .84: c = ["groupmod"] + R.choice([["-n", g2], ["-g", str(R.choice([1003, 3000]))], ["-a", "-U", u], ["-U", u], ["-U", ",".join(us[:2])]]) + [g]; tg = {g, g2}
        elif k < .9: c = ["groupdel"] + R.choice([[], ["-f"]]) + [g]; tg = {g}
        else: c = ["gpasswd"] + R.choice([["-a", u], ["-d", u], ["-M", ",".join(us[:2])], ["-A", u]]) + [g]; tg = {g}
        c = [c[0], "-R", W] + c[1:] if c[0] != "gpasswd" else ["gpasswd", "-Q", W] + c[1:]
        r = subprocess.run(c, capture_output=True, text=True, env=dict(os.environ, LC_ALL="C")); b = st(); P2, S2, G2, GS2, U2, SG2, H2 = b; log.append(f"$ {' '.join(z if z else repr(z) for z in c if z not in ('-R', '-Q', W))} -> {r.returncode} {r.stderr.strip()[:110]}"); n = c[0]; bad = None
        for z in P2:
            if z not in H2 or z in H: continue
            if os.path.isdir(W + P2[z][5]): open(W + P2[z][5] + "/mine", "w").write(z)
        for (nm, l0, l1) in (("passwd", P, P2), ("shadow", S, S2)):
            for z in l0:
                if z not in touched and l0[z] != l1.get(z): bad = f"{n}: {nm} line of another user changed"
        if set(P2) != set(S2): bad = f"{n}: passwd and shadow name other users"
        if set(G2) != set(GS2): bad = f"{n}: group and gshadow name other groups"
        for z in G2:
            if z in GS2 and mem(G2[z][3]) != mem(GS2[z][3]): bad = f"{n}: members differ in group and gshadow"
            for m in mem(G2[z][3]):
                if m not in P2 and (z not in G or m not in mem(G[z][3]) or m in P): bad = f"{n}: group names a user who isn't there"
        for z in G:
            if z in G2 and n != "groupmod" and n != "gpasswd":
                d = mem(G[z][3]) ^ mem(G2[z][3])
                if d - touched: bad = f"{n}: membership of another user changed"
        ids = [(int(q[1]), int(q[2]), q[0]) for q in U2]; ids.sort()
        for i in range(len(ids) - 1):
            if ids[i][0] + ids[i][1] > ids[i + 1][0] and ids[i][2] != ids[i + 1][2] and U2 != U: bad = f"{n}: two users share a subuid range"
        for q in U2:
            if q[0] not in P2 and (q not in U or q[0] in P): bad = f"{n}: subuid names a user who isn't there"
        for z in P2:
            if P2[z][3] not in [y[2] for y in G2.values()] and (z not in P or P[z][3] in [y[2] for y in G.values()]) and n != "groupmod": bad = f"{n}: primary group of a user is gone"
        for z in H:
            if z != u and H[z] and z in P2 and P2[z][5] not in (P.get(u, [""] * 7)[5],) and not os.path.exists(W + P2[z][5] + "/mine"): bad = f"{n}: home of another user is gone"
        if n == "usermod" and "-l" in c and r.returncode == 0:
            new = x
            for z in G:
                if u in mem(G[z][3]) and z in G2 and new not in mem(G2[z][3]) and "-G" not in c: bad = "usermod -l: the new name lost a group"
            if sorted((q[1], q[2]) for q in U if q[0] == u) != sorted((q[1], q[2]) for q in U2 if q[0] == new): bad = "usermod -l: the new name has other subuids"
            if S.get(u, [0] * 9)[1:] != S2.get(new, [1] * 9)[1:]: bad = "usermod -l: other shadow line"
        if n == "usermod" and r.returncode == 0 and "-aG" in c and "-l" not in c:
            for z in G:
                if u in mem(G[z][3]) and u not in mem(G2[z][3]): bad = "usermod -aG: lost a group"
        if n == "groupmod" and "-g" in c and r.returncode == 0:
            o = G[g][2]; nw = c[c.index("-g") + 1]
            for z in P:
                if P[z][3] == o and P2[z][3] != nw and sum(y[2] == o for y in G.values()) == 1: bad = "groupmod -g: a user keeps the old number"
        if r.returncode and a[:6] != b[:6]: bad = f"{n}: failed but changed files"
        if r.returncode < 0: bad = f"{n} died"
        if bad: return bad, log + ["group before " + str({z: v[2:] for z, v in G.items()}), "group after  " + str({z: v[2:] for z, v in G2.items()}), f"passwd {[(z, v[2], v[3], v[5]) for z, v in P2.items()]}", f"subuid {U} -> {U2}"]
    return None, log
if SHOW:
    for s in SHOW: b, l = round_(s); print("=====", s, b); print("\n".join(l))
    shutil.rmtree(W, ignore_errors=True); sys.exit()
end = time.time() + SECS; s = SEED; C = {}
while time.time() < end:
    b, l = round_(s)
    if b: C.setdefault(b, []).append((len(l), s))
    s += 1
print("rounds", s - SEED); [print(len(v), k, sorted(v)[:3]) for k, v in sorted(C.items(), key=lambda a: -len(a[1]))[:20]]; shutil.rmtree(W, ignore_errors=True)
