#!/usr/bin/env python3
# usage: gfz.py <old git dir> <new git dir> <first seed> <seconds> [steps]
# Same random everyday commands in two repositories, one per Git version. After each step compare
# HEAD tree, index, every file, stash list, exit code. Stops a round at its first difference and prints it.
import os, random, re, shutil, subprocess, sys, time, tempfile, hashlib
OLD, NEW, SEED, SECS = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); STEPS = int(sys.argv[5]) if len(sys.argv) > 5 else 40
FILES = ["a", "b", "d/c", "d/e", "d/f/g", "x.txt", "y.txt", "n1", "n2", "d/n3"]
if os.environ.get("SM"): FILES += ["sm/l1", "sm/l2", "sm/sub/l3", "sm/lnew", "sm/mine", "sm/sub/mine2"]
if os.environ.get("DF"): FILES += ["n1/z", "a/q", "d/e/w", "k/m/o", "k/m", "k", "D/c"]
def env(gd, t, extra={}):
    e = {"PATH": gd + ":/usr/bin:/bin", "HOME": "/nonexistent", "GIT_EXEC_PATH": gd, "GIT_TEMPLATE_DIR": gd + "/templates/blt", "GIT_CONFIG_NOSYSTEM": "1",
         "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@x", "GIT_COMMITTER_NAME": "c", "GIT_COMMITTER_EMAIL": "c@x", "GIT_EDITOR": "true",
         "GIT_AUTHOR_DATE": f"{1700000000+t} +0000", "GIT_COMMITTER_DATE": f"{1700000000+t} +0000", "GIT_MERGE_AUTOEDIT": "no", "LC_ALL": "C", "GIT_ADVICE": "0"}
    e.update(extra); return e
def run(d, gd, t, args, inp=None, extra={}):
    try: r = subprocess.run([gd + "/git"] + args, cwd=d, env=env(gd, t, extra), input=inp, capture_output=True, timeout=30)
    except subprocess.TimeoutExpired: return 999, b"", b"timeout"
    return r.returncode, r.stdout, r.stderr
def norm(b): return re.sub(rb"(?m)^(<{7}|>{7}|\|{7}).*$", rb"\1", b)
def state(d, gd):
    s = {}
    s["head"] = run(d, gd, 0, ["rev-parse", "HEAD^{tree}"])[1]
    s["log"] = run(d, gd, 0, ["log", "--format=%T %s", "-n", "30"])[1]
    s["branch"] = run(d, gd, 0, ["symbolic-ref", "-q", "HEAD"])[1]
    ls = run(d, gd, 0, ["ls-files", "-s"])[1]; s["stages"] = b"\n".join(l for l in ls.splitlines())
    s["stash"] = run(d, gd, 0, ["log", "-g", "--format=%T %P", "refs/stash", "--"])[1] and run(d, gd, 0, ["log", "-g", "--format=%T", "refs/stash", "--"])[1]
    s["status"] = run(d, gd, 0, ["status", "--porcelain=v1", "-uall"])[1]
    w = {}
    for r, ds, fs in os.walk(d):
        if ".git" in ds: ds.remove(".git")
        for f in fs:
            p = os.path.join(r, f); q = os.path.relpath(p, d)
            w[q] = ("L", os.readlink(p)) if os.path.islink(p) else (oct(os.lstat(p).st_mode & 0o100), norm(open(p, "rb").read()))
    s["files"] = w
    s["busy"] = sorted(x for x in ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "MERGE_AUTOSTASH", "sequencer", "index.lock") if os.path.exists(f"{d}/.git/{x}"))
    return s
def lines(R, n): return "".join(f"line {R.randrange(40)}\n" for _ in range(n))
def mk(p):
    try: os.makedirs(p, exist_ok=True)
    except OSError: pass
def edit(R, ds):
    f = R.choice(FILES); k = R.choice(["change", "change", "change", "append", "insert", "delline", "new", "rm", "chmod", "crlf", "size0", "same", "link", "mvfile", "blank"])
    seed = R.random()
    for d in ds:
        r = random.Random(seed); p = f"{d}/{f}"; mk(os.path.dirname(p))
        if not os.path.isdir(os.path.dirname(p)): continue
        if os.path.isdir(p) and not os.path.islink(p): continue
        old = open(p, "rb").read().decode("latin1") if os.path.isfile(p) else None
        if old is None and k not in ("new", "link"): k2 = "new"
        else: k2 = k
        if os.path.islink(p): os.unlink(p); k2 = "new" if k2 != "link" else k2
        L = (old or "").splitlines(True)
        if k2 == "new": open(p, "w", newline="").write(lines(r, r.choice([1, 3, 12])))
        elif k2 == "link": 
            if os.path.exists(p): os.unlink(p)
            os.symlink(r.choice(["a", "b", "zz"]), p)
        elif k2 == "rm": os.unlink(p)
        elif k2 == "chmod": os.chmod(p, os.stat(p).st_mode ^ 0o111)
        elif k2 == "crlf": open(p, "w", newline="", encoding="latin1").write(old.replace("\r\n", "\n").replace("\n", "\r\n") if "\r\n" not in old else old.replace("\r\n", "\n"))
        elif k2 == "size0": open(p, "w").close()
        elif k2 == "same": open(p, "w", newline="", encoding="latin1").write(old)
        elif k2 == "mvfile":
            q = f"{d}/{r.choice(FILES)}"
            if os.path.isdir(os.path.dirname(q)) and not os.path.isdir(q) and not os.path.isdir(p): os.rename(p, q)
        else:
            i = r.randrange(len(L) + 1)
            if k2 == "change" and L: L[r.randrange(len(L))] = lines(r, 1)
            elif k2 == "append": L.append(lines(r, 1))
            elif k2 == "insert": L.insert(i, lines(r, 1))
            elif k2 == "delline" and L: del L[r.randrange(len(L))]
            elif k2 == "blank": L.insert(i, r.choice([" \n", "\n", "\t x\n", "no newline"]))
            open(p, "w", newline="", encoding="latin1").write("".join(L))
    return f"edit {k} {f}"
def command(R):
    b = R.choice(["main", "one", "two"]); f = R.choice(FILES); g = R.choice(FILES); s = R.choice(["stash@{0}", "stash@{0}", "stash@{1}"])
    C = [["add", "-A"], ["add", "-A"], ["add", f], ["add", "-u"], ["add", "-N", f], ["commit", "-qm", "c"], ["commit", "-qam", "c"], ["commit", "-qam", "c"], ["commit", "-qm", "p", "--", f],
         ["commit", "-q", "--amend", "--no-edit"], ["stash", "push", "-q"], ["stash", "push", "-q", "-u"], ["stash", "push", "-q", "-k"], ["stash", "push", "-q", "--staged"], ["stash", "push", "-q", "--", f],
         ["stash", "push", "-q", "-k", "-u"], ["stash", "pop", "-q"], ["stash", "pop", "-q"], ["stash", "pop", "-q", "--index"], ["stash", "pop", "-q", "--index"], ["stash", "apply", "-q", "--index", s], ["stash", "apply", "-q", s], ["stash", "drop", "-q", s],
         ["checkout", "-q", b], ["checkout", "-q", b], ["switch", "-q", b], ["checkout", "-q", "-m", b], ["switch", "-q", "-m", b], ["checkout", "-q", "-f", b], ["checkout", "-q", b, "--", f], ["checkout", "-q", "--", f],
         ["merge", "-q", b], ["merge", "-q", "--autostash", b], ["merge", "-q", "--squash", b], ["merge", "-q", "--no-ff", "--autostash", b], ["merge", "-q", "-X", "ours", b], ["merge", "-q", "-X", "theirs", "--autostash", b], ["merge", "--abort"], ["merge", "--continue"], ["merge", "--quit"],
         ["rebase", "-q", b], ["rebase", "-q", "--autostash", b], ["rebase", "-q", "--autostash", "--rebase-merges", b], ["rebase", "-q", "--autostash", "--apply", b], ["rebase", "-q", "--abort"], ["rebase", "--continue"], ["rebase", "--continue"], ["rebase", "--skip"], ["rebase", "--quit"], ["rebase", "-q", "-i", "--autosquash", "--autostash", "HEAD~2"],
         ["cherry-pick", b], ["cherry-pick", "-n", b], ["cherry-pick", "HEAD.." + b], ["cherry-pick", "--continue"], ["cherry-pick", "--abort"], ["cherry-pick", "--skip"], ["revert", "--no-edit", "HEAD"], ["revert", "-n", "HEAD~1"], ["revert", "--abort"],
         ["reset", "-q"], ["reset", "-q", "--hard"], ["reset", "-q", "--keep", "HEAD~1"], ["reset", "-q", "--merge", b], ["reset", "-q", "--soft", "HEAD~1"], ["reset", "-q", "--", f], ["reset", "-q", "--mixed", "HEAD~1"],
         ["restore", f], ["restore", "--staged", f], ["restore", "--staged", "--worktree", f], ["restore", "--source", b, f], ["restore", "--source", b, "--staged", "--worktree", "d"], ["rm", "-q", f], ["rm", "-q", "--cached", f], ["rm", "-qf", f], ["mv", f, g], ["mv", "-f", f, g], ["clean", "-qfd"], ["clean", "-qfdx", "d"],
         ["checkout", "--ours", "--", f], ["checkout", "--theirs", "--", f], ["checkout", "-q", "--conflict=merge", "--", f], ["commit", "-q", "--fixup", "HEAD"], ["gc", "-q"], ["maintenance", "run", "--auto", "--quiet"], ["repack", "-adq"],
         ["update-index", "--refresh"], ["update-index", "--assume-unchanged", f], ["update-index", "--no-assume-unchanged", f], ["update-index", "--really-refresh"], ["read-tree", "-mu", "HEAD"], ["apply-diff", b], ["apply-diff-index", b], ["am", b], ["add-p", f], ["reset-p", f], ["stash-p", f], ["checkout-p", f], ["sparse", R.choice(["d", "d/f", "off"])], ["wt", b], ["pull", "-q", "--rebase", "--autostash", ".", b], ["pull", "-q", "--no-rebase", ".", b], ["pull", "-q", "--ff-only", ".", b], ["switch", "-q", "--orphan", "o"], ["mv", "d", "k"], ["mv", "k", "d"], ["commit", "-qm", "all", "-i", f], ["merge", "-q", "--squash", "--autostash", b], ["merge", "-q", "-s", "ours", "--autostash", b], ["merge", "-q", "--no-commit", "--no-ff", "--autostash", b], ["checkout", "-q", "--detach"], ["rebase", "-q", "--autostash", "--onto", b, "HEAD~1"], ["rebase", "-q", "--autostash", "--root"], ["rebase", "-q", "--autostash", "-x", "false", "HEAD~1"], ["rebase", "-q", "--autostash", "--keep-base", b], ["cherry-pick", "--quit"], ["revert", "--quit"], ["stash", "push", "-q", "-u", "--", f], ["stash", "push", "-q", "-a"], ["stash", "branch", "s" + str(R.randrange(99))], ["stash", "store-x"], ["reset", "-q", "--keep", b], ["checkout", "-q", "-B", b]]
    while 1:
        x = R.choice(C)
        if x[0] in os.environ.get("SKIP", "").split(",") or "--assume-unchanged" in x: continue
        return x
def do(d, gd, t, c, R2):
    r = random.Random(R2)
    if c[0] in ("apply-diff", "apply-diff-index"):
        p = run(d, gd, t, ["diff", "HEAD", c[1]])[1]; return run(d, gd, t, ["apply", "--3way"] if c[0] == "apply-diff" else ["apply", "--cached"], p)
    if c[0] == "am":
        p = run(d, gd, t, ["format-patch", "--stdout", "-1", c[1]])[1]; x = run(d, gd, t, ["am", "-q", "-3"], p); return x if not x[0] else (x[0], *run(d, gd, t, ["am", "--abort"])[1:])
    keys = "".join(r.choice("yynns") + "\n" for _ in range(12)).encode()
    if c[0] == "add-p": return run(d, gd, t, ["add", "-p", "--", c[1]], keys)
    if c[0] == "reset-p": return run(d, gd, t, ["reset", "-p", "--", c[1]], keys)
    if c[0] == "stash-p": return run(d, gd, t, ["stash", "push", "-p", "--", c[1]], keys)
    if c[0] == "checkout-p": return run(d, gd, t, ["checkout", "-p", "--", c[1]], keys)
    if c[0] == "sparse": return run(d, gd, t, ["sparse-checkout", "disable"] if c[1] == "off" else ["sparse-checkout", "set", "--cone", c[1]])
    if c[0] == "wt":
        x = run(d, gd, t, ["worktree", "add", "-qf", d + "-wt", c[1]]); y = run(d, gd, t, ["worktree", "remove", "--force", d + "-wt"]); return x
    return run(d, gd, t, c)
CONF = [["core.autocrlf", "true"], ["core.autocrlf", "input"], ["index.version", "4"], ["core.untrackedCache", "true"], ["core.splitIndex", "true"], ["index.skipHash", "true"], ["rerere.enabled", "true"], ["rerere.autoupdate", "true"], ["merge.conflictStyle", "zdiff3"], ["rebase.autoStash", "true"], ["merge.autoStash", "true"], ["feature.manyFiles", "true"], ["core.fsync", "all"], ["core.fsyncMethod", "batch"], ["core.checkStat", "minimal"], ["rebase.updateRefs", "true"], ["core.preloadIndex", "false"], ["merge.renames", "copies"], ["core.symlinks", "false"], ["rebase.rebaseMerges", "true"], ["checkout.workers", "3"], ["checkout.thresholdForParallelism", "1"]]
ATTR = ["", "", "* text=auto\n", "*.txt text eol=crlf\n", "*.txt ident\n", "*.txt filter=up\n", "* text=auto eol=crlf\n", "a merge=union\n"]
def round_(seed):
    R = random.Random(seed); top = tempfile.mkdtemp(prefix="gfz", dir="/dev/shm"); ds = [top + "/A", top + "/B"]; gds = [OLD, NEW]; hist = []
    try:
        cfg = R.sample(CONF, R.choice([0, 1, 2, 3])); att = R.choice(ATTR)
        for d, gd in zip(ds, gds):
            os.mkdir(d); run(d, gd, 0, ["init", "-q", "-b", "main"]); run(d, gd, 0, ["config", "gc.autoDetach", "false"]); run(d, gd, 0, ["config", "advice.graftFileDeprecated", "false"])
            run(d, gd, 0, ["config", "filter.up.clean", "tr a-z A-Z"]); run(d, gd, 0, ["config", "filter.up.smudge", "tr A-Z a-z"])
            for k, v in cfg: run(d, gd, 0, ["config", k, v])
            if att: open(d + "/.gitattributes", "w").write(att)
            open(d + "/.git/info/exclude", "w").write("n2\n")
            r = random.Random(seed)
            for f in FILES[:7]: os.makedirs(os.path.dirname(f"{d}/{f}") or d, exist_ok=True); open(f"{d}/{f}", "w").write(lines(r, 12))
            run(d, gd, 1, ["add", "-A"]); run(d, gd, 1, ["commit", "-qm", "base"]); run(d, gd, 1, ["branch", "one"]); run(d, gd, 1, ["branch", "two"])
        t = 2; hist.append(f"config {cfg} attributes {att!r}")
        for n in range(STEPS):
            t += 1
            if R.random() < 0.45: hist.append(edit(R, ds)); continue
            c = command(R); s2 = R.random(); rs = [do(d, gd, t, c, s2) for d, gd in zip(ds, gds)]
            hist.append(" ".join(c) + f"   -> {rs[0][0]} {rs[1][0]}")
            st = [state(d, gd) for d, gd in zip(ds, gds)]
            diff = [k for k in st[0] if st[0][k] != st[1][k]]
            if any(r[0] in (134, 139, 999) or r[0] < 0 or b"BUG:" in r[2] for r in rs): diff.append("crash")
            if diff or (rs[0][0] == 0) != (rs[1][0] == 0):
                return hist, diff, st, rs, top
        return None
    finally:
        if not os.environ.get("KEEP"): shutil.rmtree(top, ignore_errors=True)
if __name__ == "__main__":
    end = time.time() + SECS; seed = SEED; seen = {}
    while time.time() < end:
        x = round_(seed)
        if x:
            hist, diff, st, rs, top = x; key = (hist[-1].split("   ")[0].split(" ")[0:3].__str__(), str(diff), rs[0][0], rs[1][0]); seen.setdefault(key, []).append(seed)
        seed += 1
    print(f"rounds {seed-SEED}, different {sum(map(len, seen.values()))}")
    for k, v in sorted(seen.items(), key=lambda a: -len(a[1])): print(len(v), k, "seeds", v[:4])
