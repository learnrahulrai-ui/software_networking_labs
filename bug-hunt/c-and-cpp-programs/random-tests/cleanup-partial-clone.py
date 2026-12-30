#!/usr/bin/env python3
# usage: partial.py <git dir> <first seed> <seconds> [seeds to show...]
# A partial clone, a server and a colleague. After each clean-up every object that my refs, reflogs, index and stash need
# must be here or on the server.
import os, random, shutil, sys, tempfile, time
G, SEED, SECS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); sys.argv = ["commands", G, G, "0", "0"]
import commands as gfz
g = lambda d, t, *a, **k: gfz.run(d, G, t, list(a), k.get("inp"))
CLEAN = [["gc", "-q", "--prune=now"], ["gc", "-q"], ["maintenance", "run", "--quiet"], ["maintenance", "run", "--quiet", "--auto"], ["repack", "-adq"], ["repack", "-dq", "--geometric=2"], ["repack", "-dq", "--geometric=2", "--write-midx"], ["prune", "--expire=now"], ["repack", "-dq", "--cruft", "--cruft-expiration=now"], ["repack", "-Adq"], ["maintenance", "run", "--quiet", "--task=loose-objects", "--task=incremental-repack"], ["prune-packed"], ["fetch", "-q", "--refetch"], ["repack", "-adfq"]]
def round_(seed):
    R = random.Random(seed); top = tempfile.mkdtemp(prefix="gpc", dir="/dev/shm"); hist = []; srv, me, col = (top + "/" + x for x in ("srv", "me", "col")); c = [0]
    def write(d):
        for f in R.sample(["a", "b", "d/c", "d/e", "f"], R.choice([1, 2])):
            c[0] += 1; os.makedirs(f"{d}/d", exist_ok=True); L = open(f"{d}/{f}").read().splitlines(True) if os.path.isfile(f"{d}/{f}") else []
            L.insert(R.randrange(len(L) + 1), f"line {c[0]} {R.random()}\n" * R.choice([1, 30])); open(f"{d}/{f}", "w").write("".join(L))
    try:
        os.mkdir(srv); g(srv, 0, "init", "-q", "--bare", "-b", "main"); g(srv, 0, "config", "uploadpack.allowFilter", "true"); g(srv, 0, "config", "uploadpack.allowAnySHA1InWant", "true"); g(srv, 0, "config", "receive.denyNonFastForwards", "false")
        g(top, 0, "clone", "-q", srv, col); 
        for i in range(4): write(col); g(col, i, "add", "-A"); g(col, i, "commit", "-qm", f"c{i}")
        g(col, 5, "push", "-q", "origin", "HEAD:main"); g(col, 5, "fetch", "-q")
        flt = R.choice(["blob:none", "blob:none", "tree:0", "blob:limit=300"]); r = g(top, 6, "clone", "-q", "--filter=" + flt, "file://" + srv, me); hist.append(f"clone --filter={flt} -> {r[0]}")
        for k, v in (("gc.autoDetach", "false"), ("maintenance.autoDetach", "false"), ("transfer.unpackLimit", str(R.choice([1, 100]))), ("maintenance.geometric-repack.auto", R.choice(["-1", "100"]))): g(me, 6, "config", k, v)
        t = 10
        for n in range(40):
            t += 1; x = R.random(); b = R.choice(["main", "w1", "w2"]); a = None
            if x < 0.25: write(me); g(me, t, "add", "-A"); a = (me, ["commit", "-qm", f"m{n}"])
            elif x < 0.38: write(col); g(col, t, "add", "-A"); g(col, t, "commit", "-qm", f"o{n}"); a = (col, ["push", "-q", "origin", R.choice(["HEAD:main", "HEAD:w1", "HEAD:side"])])
            elif x < 0.42: a = (col, ["pull", "-q", "--no-rebase", "-X", "ours", "origin", R.choice(["main", "w1", "w2"])])
            elif x < 0.7: a = (me, R.choice([["fetch", "-q"], ["pull", "-q", "--no-rebase", "-X", "ours", "origin", "main"], ["pull", "-q", "--rebase", "-X", "theirs", "origin", "main"], ["push", "-q", "origin", f"HEAD:{b}"], ["push", "-qf", "origin", f"HEAD:{b}"], ["checkout", "-q", "-B", b], ["checkout", "-q", b], ["branch", "-D", b], ["merge", "-q", "-X", "ours", b], ["rebase", "-q", "-X", "theirs", b], ["rebase", "--abort"], ["merge", "--abort"], ["reset", "-q", "--hard", "HEAD~1"], ["tag", "-f", f"t{n%3}"], ["cherry-pick", "origin/main"], ["cherry-pick", "--abort"], ["commit", "-q", "--amend", "--no-edit"], ["reflog", "expire", "--expire=now", "--all"], ["stash", "drop", "-q"], ["stash", "push", "-q", "-u"], ["stash", "pop", "-q"]]))
            else: a = (me, R.choice(CLEAN))
            r = g(a[0], t, *a[1]); hist.append(os.path.basename(a[0]) + ": " + " ".join(a[1]) + f" -> {r[0]} " + r[2].decode("latin1").replace("\n", " | ")[:200])
            if a[1] in CLEAN:
                if r[0]: return hist, "clean-up failed"
                o = g(me, t, "rev-list", "--objects", "--all", "--reflog", "--indexed-objects", "--missing=print")
                if o[0]: return hist, "rev-list " + o[2].decode()[:200]
                miss = [l[1:].split()[0] for l in o[1].decode().splitlines() if l.startswith("?")]
                if miss:
                    s = g(srv, t, "cat-file", "--batch-check", inp="\n".join(miss).encode() + b"\n")[1].decode(); lost = [l for l in s.splitlines() if "missing" in l]
                    if lost: return hist, f"LOST {len(lost)}: {lost[:3]}"
        return None
    finally:
        if not os.environ.get("KEEP"): shutil.rmtree(top, ignore_errors=True)
        else: print("kept", top)
if SHOW:
    for s in SHOW: x = round_(s); print("=====", s, *(("\n".join(x[0][:1] + x[0][-int(os.environ.get("LAST", "16")):]), "\n", x[1]) if x else ("fine",)))
    sys.exit()
end = time.time() + SECS; seed = SEED; seen = {}
while time.time() < end:
    x = round_(seed)
    if x: seen.setdefault((x[1][:26], x[0][-1].split(" ->")[0]), []).append(seed)
    seed += 1
print(f"rounds {seed-SEED}, different {sum(map(len, seen.values()))}")
for k, v in sorted(seen.items(), key=lambda a: -len(a[1]))[:15]: print(len(v), k, v[:4])
