#!/usr/bin/env python3
# usage: loss.py <git dir> <first seed> <seconds> [seeds to show...]
# Random everyday commands in 1 repository. Every line that is typed is unique. After each command that promises to be
# safe, every line that stood in a file or in the index must still be somewhere: file, index, commit, stash, autostash.
import os, random, re, shutil, sys, time, tempfile
sys.argv, real = ["commands", sys.argv[1], sys.argv[1], "0", "0"], sys.argv
import commands as gfz
G = real[1]; SEED = int(real[2]); SECS = int(real[3]); SHOW = list(map(int, real[4:]))
cnt = [0]
def ulines(R, n):
    o = ""
    for _ in range(n): cnt[0] += 1; o += f"line {cnt[0]}u\n"
    return o
gfz.lines = ulines
UNSAFE = lambda c: c[0] in ("clean", "restore", "checkout-p", "stash-p", "read-tree", "sparse", "update-index", "wt") or c[:2] == ["stash", "drop"] or "--hard" in c or "-f" in c or "-qf" in c or "--abort" in c or "--skip" in c or "--ours" in c or "--theirs" in c or "--conflict=merge" in c or (c[0] == "checkout" and "--" in c) or (c[0] == "rm") or c[0] == "reset"
pat = re.compile(rb"line \d+u", re.I)
def wt(d):
    s = {}
    for r, ds, fs in os.walk(d):
        if ".git" in ds: ds.remove(".git")
        for f in fs:
            p = os.path.join(r, f)
            if os.path.islink(p) or f == "n2": continue
            for l in pat.findall(open(p, "rb").read()): s.setdefault(l.lower(), os.path.relpath(p, d))
    return s
def idx(d):
    s = {}; o = gfz.run(d, G, 0, ["ls-files", "-s"])[1].decode()
    ids = {l.split()[1]: l.split("\t")[1] for l in o.splitlines() if not l.startswith("160000") and not l.startswith("120000")}
    out = gfz.run(d, G, 0, ["cat-file", "--batch"], "\n".join(ids).encode() + b"\n")[1] if ids else b""
    for l in pat.findall(out): s[l.lower()] = "index"
    return s
def reach(d):
    ex = []
    for f in ("rebase-merge/autostash", "rebase-apply/autostash", "MERGE_AUTOSTASH"):
        try: ex.append(open(f"{d}/.git/{f}").read().strip())
        except OSError: pass
    o = gfz.run(d, G, 0, ["rev-list", "--objects", "--all", "--reflog", "--indexed-objects", "HEAD"] + [x for x in ex if x])[1].decode()
    out = gfz.run(d, G, 0, ["cat-file", "--batch"], "\n".join(l.split()[0] for l in o.splitlines()).encode() + b"\n")[1]
    return {l.lower() for l in pat.findall(out)}
def round_(seed):
    cnt[0] = 0; R = random.Random(seed); top = tempfile.mkdtemp(prefix="gls", dir="/dev/shm"); d = top + "/A"; hist = []
    try:
        cfg = R.sample(gfz.CONF, R.choice([0, 1, 2])); att = R.choice(gfz.ATTR); os.mkdir(d); gfz.run(d, G, 0, ["init", "-q", "-b", "main"])
        for k, v in cfg + [["gc.autoDetach", "false"], ["filter.up.clean", "tr a-z A-Z"], ["filter.up.smudge", "tr A-Z a-z"]]: gfz.run(d, G, 0, ["config", k, v])
        if att: open(d + "/.gitattributes", "w").write(att)
        open(d + "/.git/info/exclude", "w").write("n2\n")
        for f in gfz.FILES[:7]: os.makedirs(os.path.dirname(f"{d}/{f}") or d, exist_ok=True); open(f"{d}/{f}", "w").write(ulines(R, 12))
        gfz.run(d, G, 1, ["add", "-A"]); gfz.run(d, G, 1, ["commit", "-qm", "base"]); gfz.run(d, G, 1, ["branch", "one"]); gfz.run(d, G, 1, ["branch", "two"])
        hist.append(f"config {cfg} attributes {att!r}"); t = 2
        for n in range(50):
            t += 1
            if R.random() < 0.45: hist.append(gfz.edit(R, [d])); continue
            c = gfz.command(R); s2 = R.random(); safe = not UNSAFE(c)
            if safe: b1, b2 = wt(d), idx(d)
            rc, o, e = gfz.do(d, G, t, c, s2); hist.append(" ".join(c) + f"   -> {rc} " + e.decode("latin1").replace("\n", " | ")[:260])
            if rc < 0 or rc in (134, 139, 999): return hist, {"crash": rc}, {}
            if safe:
                a1 = wt(d); miss = {l for l in b1 if l not in a1}; mi = {l for l in b2 if l not in a1}
                if miss or mi:
                    r = reach(d); m1 = {l.decode(): b1[l] for l in miss if l not in r}; m2 = {l.decode(): "index" for l in mi if l not in r and l not in b1}
                    if m1 or (m2 and c[0] not in ('add', 'commit', 'rebase', 'merge', 'add-p', 'mv')): return hist, m1, m2
        return None
    finally: shutil.rmtree(top, ignore_errors=True)
if SHOW:
    for s in SHOW:
        x = round_(s); print("=====", s)
        if x: print("\n".join(x[0][:1] + x[0][-int(os.environ.get("LAST", "9")):]), "\nLOST from files", x[1], "\nLOST from index", x[2])
    sys.exit()
end = time.time() + SECS; seed = SEED; seen = {}
while time.time() < end:
    x = round_(seed)
    if x: k = (" ".join(x[0][-1].split("   ")[0].split()[:4]), "files" if x[1] else "index", x[0][-1].split("->")[1].split()[0]); seen.setdefault(k, []).append(seed)
    seed += 1
print(f"rounds {seed-SEED}, with a loss {sum(map(len, seen.values()))}")
for k, v in sorted(seen.items(), key=lambda a: -len(a[1])): print(len(v), k, "seeds", v[:4])
