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
            if f == ".git" or os.path.islink(p): continue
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
    o = gfz.run(d, G, 0, ["rev-list", "--objects", "--all", "--reflog", "--indexed-objects"] + ([] if gfz.run(d, G, 0, ["rev-parse", "-q", "--verify", "HEAD"])[0] else ["HEAD"]) + [x for x in ex if x])[1].decode()
    out = gfz.run(d, G, 0, ["cat-file", "--batch"], "\n".join(l.split()[0] for l in o.splitlines()).encode() + b"\n")[1]
    m = f"{d}/.git/modules/sm"; x = b""
    if os.path.isdir(m):
        e = {"GIT_DIR": m, "GIT_WORK_TREE": "/"}; o = gfz.run(d, G, 0, ["rev-list", "--objects", "--all", "--reflog", "--indexed-objects", "HEAD"], extra=e)[1].decode()
        x = gfz.run(d, G, 0, ["cat-file", "--batch"], "\n".join(l.split()[0] for l in o.splitlines()).encode() + b"\n", extra=e)[1]
    return {l.lower() for l in pat.findall(out + x)}
def autolines(d):
    ex = []
    for f in ("rebase-merge/autostash", "rebase-apply/autostash", "MERGE_AUTOSTASH"):
        try: ex.append(open(f"{d}/.git/{f}").read().strip())
        except OSError: pass
    if not ex: return set()
    o = gfz.run(d, G, 0, ["rev-list", "--objects"] + ex + ["--not", "--all", "--reflog"])[1].decode()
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
        if os.environ.get("SM"):
            L = top + "/lib"; os.mkdir(L); gfz.run(L, G, 0, ["init", "-q", "-b", "main"])
            for i in range(3):
                for f in ("l1", "l2", "sub/l3"): os.makedirs(L + "/sub", exist_ok=True); open(f"{L}/{f}", "a").write(ulines(R, 3))
                if i == 2: open(f"{L}/lnew", "w").write(ulines(R, 3))
                gfz.run(L, G, i, ["add", "-A"]); gfz.run(L, G, i, ["commit", "-qm", f"l{i}"])
            A = ["-c", "protocol.file.allow=always"]; gfz.run(d, G, 2, A + ["submodule", "add", "-q", L, "sm"]); gfz.run(d, G, 2, ["commit", "-qm", "sm"]); gfz.run(d, G, 2, ["branch", "-f", "one"])
            gfz.run(d + "/sm", G, 2, ["checkout", "-q", "HEAD~1"]); gfz.run(d, G, 2, ["commit", "-qam", "sm old"]); gfz.run(d, G, 0, ["config", "submodule.recurse", R.choice(["true", "true", "false"])])
        if os.environ.get("SPARSE"): gfz.run(d, G, 1, ["sparse-checkout", "set", "--cone", "d"])
        hist.append(f"config {cfg} attributes {att!r}"); t = 2
        for n in range(50):
            t += 1
            if R.random() < 0.45: hist.append(gfz.edit(R, [d])); continue
            c = gfz.command(R)
            if os.environ.get("SM") and R.random() < 0.5: c = R.choice([["checkout", "-q", b] for b in ("one", "two", "main")] + [["switch", "-q", b] for b in ("one", "two", "main")] + [["submodule", "update", "-q"], ["submodule", "update", "-q", "--init", "--recursive"], ["submodule", "sync", "-q"], ["submodule", "update", "-q", "--merge"], ["submodule", "update", "-q", "--rebase"], ["submodule", "deinit", "-q", "sm"], ["rm", "-q", "sm"], ["mv", "sm", "sm2"], ["pull", "-q", "--recurse-submodules", ".", "one"], ["pull", "-q", "--rebase", "--autostash", "--recurse-submodules", ".", "one"], ["stash", "push", "-q", "-u"], ["merge", "-q", "one"], ["-C", "sm", "commit", "-qam", "in sm"], ["-C", "sm", "checkout", "-q", "HEAD~1"], ["-C", "sm", "add", "-A"], ["-C", "sm", "stash", "push", "-q"], ["submodule", "absorbgitdirs"], ["checkout", "-q", "--recurse-submodules", "one"], ["checkout", "-q", "--recurse-submodules", "two"], ["checkout", "-q", "--recurse-submodules", "main"]])
            s2 = R.random(); safe = not UNSAFE(c)
            au = autolines(d)
            if safe: b1, b2 = wt(d), idx(d)
            rc, o, e = gfz.do(d, G, t, c, s2); hist.append(" ".join(c) + f"   -> {rc} " + e.decode("latin1").replace("\n", " | ")[:260])
            if rc < 0 or rc in (134, 139, 999): return hist, {"crash": rc}, {}
            if au and c[0] != "reset" and "drop" not in c:
                a0 = wt(d); m0 = {l for l in au if l not in a0}
                if m0:
                    r = reach(d); m0 = {l.decode(): "autostash" for l in m0 if l not in r}
                    if m0: return hist, m0, {}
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
