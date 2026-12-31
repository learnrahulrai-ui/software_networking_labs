#!/usr/bin/env python3
# usage: tarf.py <tar> <first seed> <seconds> [seeds to show]
# Random folder, a full backup with tar --listed-incremental, random changes, small backups. Restore all in order: must be equal to the source.
import os, random, shutil, stat, subprocess, sys, time
T, SEED, SECS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); W = f"/dev/shm/tarf{os.getpid()}"
def tree(d):
    o = {}
    for a, ds, fs in os.walk(d):
        for x in ds + fs:
            p = os.path.join(a, x); s = os.lstat(p); o[os.path.relpath(p, d)] = ("l", os.readlink(p)) if stat.S_ISLNK(s.st_mode) else ("d", oct(s.st_mode & 0o777)) if stat.S_ISDIR(s.st_mode) else ("f", oct(s.st_mode & 0o777), open(p, "rb").read())
    return o
def round_(seed, show=False):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); S = W + "/s/data"; os.makedirs(S); log = []; NM = ["a", "b", "c", "dir", "x y", "é", "n\nl", "-q", "..x", "b\\n", "ab"]
    def dirs(): return [S] + [os.path.join(a, x) for a, ds, _ in os.walk(S) for x in ds if not os.path.islink(os.path.join(a, x))]
    def files(): return [os.path.join(a, x) for a, _, fs in os.walk(S) for x in fs]
    def edit():
        k = R.random(); d = R.choice(dirs()); p = d + "/" + R.choice(NM); q = R.choice(dirs()) + "/" + R.choice(NM); e = os.path.lexists(p); rel = lambda z: os.path.relpath(z, S)
        try:
            if k < .3: 
                if e and os.path.isdir(p) and not os.path.islink(p): return
                if os.path.islink(p): os.unlink(p)
                open(p, "ab").write(b"%d;" % R.randrange(10**6)); log.append(f"write {rel(p)!r}")
            elif k < .45 and not e: os.mkdir(p); log.append(f"mkdir {rel(p)!r}")
            elif k < .7 and e:
                if os.path.lexists(q) or q.startswith(p + "/"):
                    if R.random() < .5 or q.startswith(p + "/") or p.startswith(q + "/") or p == q: return
                    shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.unlink(q); log.append(f"rm {rel(q)!r}")
                os.rename(p, q); log.append(f"mv {rel(p)!r} {rel(q)!r}")
            elif k < .85 and e: shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.unlink(p); log.append(f"rm {rel(p)!r}")
            elif k < .9 and not e: os.symlink(R.choice(NM), p); log.append(f"symlink {rel(p)!r}")
            elif k < .95 and files() and not e: f = R.choice(files()); os.link(f, p, follow_symlinks=False); log.append(f"ln {rel(f)!r} {rel(p)!r}")
            elif e and not os.path.islink(p): m = R.choice([0o700, 0o755]); os.chmod(p, m); log.append(f"chmod {rel(p)!r}")
            elif len(dirs()) > 2 and k > .95: a, b = [x for x in R.sample(dirs(), 2)]; 
        except OSError as x: log.append(str(x))
    for _ in range(R.choice([10, 25, 60])): edit()
    log.append("== full"); opt = R.choice([[], [], ["--format=pax"], ["--sparse"], ["--no-check-device"], ["-z"]]); n = R.choice([1, 2, 3, 4]); bad = None
    for i in range(n + 1):
        time.sleep(0.012); r = subprocess.run([T, "-c", "-f", f"{W}/{i}.tar", f"--listed-incremental={W}/snar", "-C", W + "/s", *opt, "data"], capture_output=True, text=True, errors="replace")
        if r.returncode: bad = f"backup says {r.returncode} {r.stderr[:150]}"; break
        time.sleep(0.012)
        O = f"{W}/o{i}"; os.makedirs(O)
        for j in range(i + 1):
            r = subprocess.run([T, "-x", "-f", f"{W}/{j}.tar", "--listed-incremental=/dev/null", "-C", O], capture_output=True, text=True, errors="replace")
            if r.returncode: bad = f"restore of part {j} says {r.returncode}: {r.stderr[:200]}"; break
        a, b = tree(W + "/s"), tree(O)
        if a != b or bad: bad = (bad or "") + (" differs: " + str([(k, a.get(k, ("gone",))[0], b.get(k, ("missing",))[0]) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)][:6]) if a != b else ""); break
        if i < n: [edit() for _ in range(R.choice([1, 3, 10]))]; log.append(f"== part {i + 1}")
    return bad, log
if SHOW:
    for s in SHOW: b, l = round_(s, True); print("=====", s, b); print("\n".join(l[l.index("== full") - 0:]))
    shutil.rmtree(W, ignore_errors=True); sys.exit()
end = time.time() + SECS; s = SEED; C = {}
while time.time() < end:
    b, l = round_(s)
    if b: C.setdefault(b.split(" differs")[0][:60] or "differs", []).append((s, len(l), b))
    s += 1
print(f"rounds {s-SEED}, bad {sum(map(len, C.values()))}")
for k, v in C.items(): print(len(v), repr(k), [(x[0], x[1]) for x in sorted(v, key=lambda a: a[1])[:5]], "|", min(v, key=lambda a: a[1])[2][:300])
shutil.rmtree(W, ignore_errors=True)
