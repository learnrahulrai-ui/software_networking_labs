#!/usr/bin/env python3
# usage: gcdiff.py <git dir> <first seed> <seconds> [seeds to show...]
# Same random commands in 2 repositories with 3 worktrees each. In the first one Git cleans up now and then, limit "now".
# A clean-up must never change what a later command does. Compare everything after each command.
import os, random, shutil, sys, tempfile, time
G, SEED, SECS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); sys.argv = ["commands", G, G, "0", "0"]
import commands as gfz
CLEAN = [["gc", "-q", "--prune=now"], ["prune", "--expire=now"], ["repack", "-adq"], ["repack", "-dq", "--cruft", "--cruft-expiration=now"], ["maintenance", "run", "--quiet"], ["repack", "-dq", "--geometric=2"], ["prune-packed"], ["worktree", "prune", "--expire=now"], ["pack-refs", "--all", "--prune"], ["commit-graph", "write", "--reachable"], ["maintenance", "run", "--quiet", "--task=loose-objects", "--task=incremental-repack"]]
EXTRA = [["checkout", "-q", "--detach", "main"], ["checkout", "-q", "--detach", "one"], ["checkout", "-q", "--detach", "two"], ["switch", "-q", "-c", "NEW"], ["switch", "-q", "main"], ["bisect", "start"], ["bisect", "bad"], ["bisect", "good", "HEAD~2"], ["bisect", "good"], ["bisect", "reset"], ["edit-rebase"], ["edit-rebase"], ["rebase", "-q", "--autostash", "--rebase-merges", "-x", "false", "HEAD~3"], ["rebase", "--continue"], ["rebase", "--continue"], ["cherry-pick", "HEAD~2..one"], ["fetch-url"], ["merge", "FETCH_HEAD"], ["cherry-pick", "FETCH_HEAD"], ["notes", "add", "-f", "-m", "x"], ["update-ref", "refs/worktree/mine", "HEAD"], ["checkout", "-q", "refs/worktree/mine"], ["branch", "-D", "one"], ["branch", "-f", "one", "HEAD"], ["reset", "-q", "--hard", "ORIG_HEAD"], ["checkout", "-q", "AUTO_MERGE", "--", "a"], ["checkout", "-m", "--", "a"], ["checkout", "-m", "--", "d/c"], ["update-index", "--unresolve", "a"], ["rerere"], ["config", "gc.reflogExpire", "now"], ["config", "gc.reflogExpireUnreachable", "now"]]
def cmd(R, n):
    c = R.choice(EXTRA) if R.random() < 0.4 else gfz.command(R)
    return [x.replace("NEW", f"b{n}") for x in c]
def do(d, t, c, s2, w):
    if c[0] == "edit-rebase":
        return gfz.run(d, G, t, ["-c", "sequence.editor=sed -i -e s/^pick/edit/", "rebase", "-q", "-i", "--autostash", "HEAD~2"])
    if c[0] == "fetch-url": return gfz.run(d, G, t, ["fetch", "-q", "/".join(d.split("/")[:4]) + "/up", "topic"])
    return gfz.do(d, G, t, c, s2)
def round_(seed):
    R = random.Random(seed); top = tempfile.mkdtemp(prefix="gcd", dir="/dev/shm"); hist = []; tops = [top + "/A", top + "/B"]
    try:
        cfg = R.sample([c for c in gfz.CONF if c[0] not in ("core.fsync", "core.fsyncMethod")], R.choice([0, 1, 2]))
        up = top + "/up"; os.mkdir(up)
        def init(d, seed0, n):
            gfz.run(d, G, 0, ["init", "-q", "-b", "main"])
            r = random.Random(seed0)
            for f in gfz.FILES[:7]: os.makedirs(os.path.dirname(f"{d}/{f}") or d, exist_ok=True); open(f"{d}/{f}", "w").write(gfz.lines(r, 12))
            gfz.run(d, G, 1, ["add", "-A"]); gfz.run(d, G, 1, ["commit", "-qm", "base"])
        init(up, 5, 1); gfz.run(up, G, 1, ["switch", "-qc", "topic"]); open(up + "/a", "a").write("from url\n"); gfz.run(up, G, 2, ["commit", "-qam", "url"])
        for t0 in tops:
            os.mkdir(t0); d = t0 + "/m"; os.mkdir(d); init(d, 5, 1)
            for k, v in cfg + [["gc.auto", "0"], ["maintenance.auto", "false"], ["filter.up.clean", "tr a-z A-Z"]]: gfz.run(d, G, 0, ["config", k, v])
            r = random.Random(7)
            for i in range(6):
                f = r.choice(gfz.FILES[:7]); open(f"{d}/{f}", "a").write(gfz.lines(r, 2)); gfz.run(d, G, 2 + i, ["commit", "-qam", f"m{i}"])
                if i == 2: gfz.run(d, G, 2, ["branch", "one"])
                if i == 4: gfz.run(d, G, 2, ["branch", "two"])
            gfz.run(d, G, 9, ["worktree", "add", "-q", t0 + "/w1", "one"]); gfz.run(d, G, 9, ["worktree", "add", "-q", t0 + "/w2", "two"])
        hist.append(f"config {cfg}"); t = 20
        for n in range(45):
            t += 1; w = R.choice(["m", "w1", "w1", "w2"]); ds = [x + "/" + w for x in tops]
            x = R.random()
            if x < 0.35: hist.append(w + ": " + gfz.edit(R, ds)); continue
            if x < 0.5:
                k = R.choice(CLEAN); w = R.choice(["m", "m", "w1"]); r = gfz.run(tops[0] + "/" + w, G, t, k); hist.append(f"{w}: CLEAN {' '.join(k)} -> {r[0]} {r[2][:150]}")
                if r[0]: return hist, ["clean-up failed"], None, [r, r]
                continue
            c = cmd(R, n); s2 = R.random(); rs = [do(d, t, c, s2, w) for d in ds]; hist.append(f"{w}: " + " ".join(c) + f"   -> {rs[0][0]} {rs[1][0]}")
            if c[0] in ("gc", "maintenance", "repack"): continue
            st = [gfz.state2(d, G) for d in ds]
            diff = [k for k in st[0] if st[0][k] != st[1][k]]
            if diff or rs[0][0] != rs[1][0]: return hist, diff, st, rs
        return None
    finally: shutil.rmtree(top, ignore_errors=True)
def state2(d, gd):
    s = gfz.state_(d, gd); g = gfz.run(d, gd, 0, ["rev-parse", "--absolute-git-dir"])[1].decode().strip()
    s["files"].pop(".git", None); s["busy"] = sorted(x for x in ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "MERGE_AUTOSTASH", "sequencer", "index.lock") if os.path.exists(f"{g}/{x}")); return s
gfz.state_ = gfz.state; gfz.state2 = state2
if SHOW:
    for s in SHOW:
        x = round_(s); print("=====", s)
        if not x: print("same"); continue
        h, diff, st, rs = x; print("\n".join(h[:1] + h[-int(os.environ.get("LAST", "12")):])); print("DIFF", diff)
        for i in (0, 1): print("  err", ["cleaned", "control"][i], rs[i][2][:400])
        for k in diff:
            if st: 
                a, b = st[0][k], st[1][k]
                if isinstance(a, dict): print("  files", [q for q in set(a) | set(b) if a.get(q) != b.get(q)])
                else: print(" ", k, str(a)[:200], "\n     ", str(b)[:200])
    sys.exit()
end = time.time() + SECS; seed = SEED; seen = {}
while time.time() < end:
    x = round_(seed)
    if x: seen.setdefault((" ".join(x[0][-1].split(": ", 1)[1].split("   ")[0].split()[:4]), str(x[1])[:60], x[3][0][2][:60]), []).append(seed)
    seed += 1
print(f"rounds {seed-SEED}, different {sum(map(len, seen.values()))}")
for k, v in sorted(seen.items(), key=lambda a: -len(a[1])): print(len(v), k, v[:4])
