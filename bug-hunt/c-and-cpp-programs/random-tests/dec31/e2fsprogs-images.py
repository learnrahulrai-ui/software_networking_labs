#!/usr/bin/env python3
# usage: e2f.py <e2fsprogs build folder> <first seed> <seconds> [seeds to show...]
# Random ext2/3/4 images filled from a folder, then random resize2fs, tune2fs, e2fsck, debugfs, e2image, e2undo.
# After every step: e2fsck -fn says clean, and every file has the bytes it had before.
DEF = 0
import os, random, re, shutil, stat, subprocess, sys, time
B, SEED, SECS = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); W = f"/dev/shm/e2{os.getpid()}"
T = {"mke2fs": "misc/mke2fs", "tune2fs": "misc/tune2fs", "e2image": "misc/e2image", "e2undo": "misc/e2undo", "resize2fs": "resize/resize2fs", "e2fsck": "e2fsck/e2fsck", "debugfs": "debugfs/debugfs"}
DEF = int(os.environ.get("DEF", 0)); E = dict(os.environ, LC_ALL="C", E2FSPROGS_UNDO_DIR="none", MKE2FS_CONFIG=f"{B}/misc/mke2fs.conf.in", MKE2FS_SKIP_PROGRESS="1", RESIZE2FS_FORCE_LAZY_ITABLE_INIT="0")
def sh(a, inp=None): 
    try: return subprocess.run([f"{B}/{T[a[0]]}" if os.path.isdir(B + "/misc") else a[0], *map(str, a[1:])], input=inp, capture_output=True, text=True, errors="replace", env=E, timeout=40)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a, 98, "", "TIMEOUT")
def tree(d):
    o = {}
    for a, ds, fs in os.walk(d):
        for x in ds + fs:
            p = os.path.join(a, x); r = os.path.relpath(p, d); s = os.lstat(p)
            if r.split("/")[0] == "lost+found": continue
            o[r] = ("l", os.readlink(p)) if stat.S_ISLNK(s.st_mode) else ("d", 0) if stat.S_ISDIR(s.st_mode) else ("f", open(p, "rb").read())
    return o
def fill(R, d, bs):
    os.makedirs(d); dirs = [d]
    for i in range(R.choice([1, 3, 12])): x = R.choice(dirs) + f"/d{i}"; os.mkdir(x); dirs.append(x)
    def data(n): return R.randbytes(min(n, 64)) + bytes([R.randrange(1, 256)]) * max(0, n - 64) if R.random() < .5 else R.randbytes(n)
    for i in range(R.choice([3, 30, 150])):
        p = R.choice(dirs) + f"/f{i}"; k = R.random()
        if k < .1: os.symlink("t" * R.choice([3, 59, 60, 61, 300]), p)
        elif k < .25:
            with open(p, "wb") as f:
                for _ in range(R.choice([1, 3, 20])): f.seek(R.randrange(0, 3000) * bs); f.write(data(R.choice([1, bs, 3 * bs])))
        else: open(p, "wb").write(data(R.choice([0, 1, 50, 130, bs - 1, bs, bs * 5 + 7, bs * 40, bs * 300])))
    if R.random() < .4:
        os.mkdir(d + "/many")
        for i in range(R.choice([200, 900])): open(d + f"/many/{'n' * R.choice([5, 80])}{i}", "wb").write(b"%d" % i)
def round_(seed, show=False):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); os.makedirs(W); bs = R.choice([1024, 1024, 2048, 4096]); fill(R, W + "/src", bs); want = tree(W + "/src"); img = W + "/i"; log = []; bad = None
    used = sum(max(1, -(-len(v[1]) // bs)) if v[0] == "f" else 1 for v in want.values()); n = used + R.choice([3000, 9000, 40000]); n = min(n, 100000)
    fe = [f for f in ("metadata_csum", "64bit", "orphan_file", "inline_data", "flex_bg", "sparse_super2", "meta_bg", "resize_inode", "extent", "huge_file", "metadata_csum_seed", "uninit_bg", "bigalloc", "quota", "project", "dir_index", "large_dir", "ea_inode", "has_journal", "casefold", "stable_inodes", "verity", "sparse_super") if R.random() < .16]; fe = [R.choice(["", "", "^"]) + f for f in fe]
    if DEF: fe = []; bs = R.choice([1024, 1024, 4096])
    a = ["mke2fs", "-q", "-F", "-t", R.choice(["ext4"] * (99 if DEF else 5) + ["ext3", "ext2"]), "-b", bs, "-d", W + "/src"] + (["-O", ",".join(fe)] if fe else []) + (["-g", 8 * R.choice([32, 64, 128, 512])] if R.random() < .6 and not DEF else []) + (["-I", R.choice([128, 256, 512])] if R.random() < .3 and not DEF else []) + (["-N", len(want) + R.choice([20, 500])] if R.random() < .3 else []) + (["-G", R.choice([1, 4, 32])] if R.random() < .2 and not DEF else []) + (["-E", R.choice(["lazy_itable_init=0", "packed_meta_blocks=1", f"resize={n * 5}", "num_backup_sb=1", "num_backup_sb=0", "stride=4,stripe_width=8", "root_owner=0:0", "no_copy_xattrs"])] if R.random() < .3 and not DEF else []) + [img, n]
    r = sh(a); log.append("$ " + " ".join(map(str, a)).replace(W, "W"))
    if r.returncode: return None, log + [r.stderr[-200:]], "refused"
    def check(tag):
        r = sh(["e2fsck", "-fn", img])
        if r.returncode: return f"{tag}: e2fsck finds errors: " + re.sub(r"\d+", "N", next((l for l in r.stdout.splitlines() if l and not l.startswith(("Pass", "e2fsck"))), r.stderr[:80]))[:90], r.stdout + r.stderr
        o = W + "/out"; shutil.rmtree(o, ignore_errors=True); os.mkdir(o); r = sh(["debugfs", "-R", f"rdump / {o}", img]); got = tree(o)
        if got != want: x = [k for k in set(got) | set(want) if got.get(k) != want.get(k)]; return f"{tag}: files changed", f"{len(x)} {x[:4]} {[(len(want.get(k, ('', ''))[1]) if want.get(k, ('d',))[0] != 'd' else 'd', got.get(k, ('gone', ''))[0]) for k in x[:4]]} {r.stderr[-300:]}"
    b = check("mke2fs")
    for step in range(0 if b else R.choice([3, 6, 9])):
        k = R.random(); n = os.path.getsize(img) // bs; undo = None; ok = (0,); before = None; w2 = want
        if DEF and .42 <= k < .68: k = R.choice([.1, .75, .85, .6 if R.random() < .3 else .1])
        if k < .42:
            z = R.choice([[], ["-f"]]) + ([img, R.choice([int(n * R.uniform(.3, 1)), int(n * R.uniform(1, 3)), n + R.choice([1, 100, 5000])])] if R.random() < .75 else ["-M", img]); a = ["resize2fs"] + z
            if R.random() < (0 if DEF else .2): before = open(img, "rb").read(); undo = W + "/undo"; os.path.exists(undo) and os.remove(undo); a[1:1] = ["-z", undo]
        elif k < .5: a = ["resize2fs", R.choice(["-b", "-s"]), img]
        elif k < .68: a = ["tune2fs"] + R.choice([["-O", R.choice(["", "^"]) + R.choice(["metadata_csum", "orphan_file", "has_journal", "dir_index", "extent", "huge_file", "uninit_bg", "metadata_csum_seed", "quota", "project", "large_file", "sparse_super", "flex_bg", "resize_inode", "casefold", "ea_inode", "encrypt", "verity"])], ["-I", R.choice([256, 512])], ["-U", "random"], ["-j"], ["-Q", R.choice(["usrquota", "^usrquota", "prjquota"])], ["-J", "size=1"], ["-r", R.choice([0, 100])], ["-E", "hash_alg=" + R.choice(["tea", "half_md4"])], ["-L", "x"], ["-i", "5d"]]) + [img]
        elif k < .8: a = ["e2fsck", "-fy"] + R.choice([["-D"], ["-E", "bmap2extent"], ["-E", "inode_count_fullmap"], ["-E", "discard"], ["-E", "no_optimize_extents"], ["-E", "fixes_only"], ["-E", "unshare_blocks"] , []]) + [img]; ok = (0, 1)
        elif k < .93:
            c = []; w2 = dict(want); dirs = [""] + [p for p, v in want.items() if v[0] == "d"]
            for j in range(R.choice([1, 3, 10])):
                q = R.random(); d = R.choice(dirs); p = (d + "/" if d else "") + f"w{step}_{j}"; fs = [x for x, v in w2.items() if v[0] == "f"]
                if q < .5: data = R.randbytes(R.choice([0, 100, bs, bs * 30])); open(f"{W}/new{j}", "wb").write(data); c.append(f"write {W}/new{j} {p}"); w2[p] = ("f", data)
                elif q < .7 and fs: x = R.choice(fs); c.append(f"rm {x}"); del w2[x]
                elif q < .8: c.append(f"mkdir {p}"); w2[p] = ("d", 0)
                elif q < .9: s = "s" * R.choice([5, 60, 200]); c.append(f"symlink {p} {s}"); w2[p] = ("l", s)
                elif fs: x = R.choice(fs); c += [f"ln {x} {p}", f"sif {x} links_count 2"] if 0 else []
            a = ["debugfs", "-w", "-f", "-", img]; inp = "\n".join(c) + "\n"
        else: a = R.choice([["e2image", "-ra", img, W + "/i2"], ["e2image", "-Qa", img, W + "/i2"]]) if 1 else a; os.path.exists(W + "/i2") and os.remove(W + "/i2")
        r = sh(a, inp if a[0] == "debugfs" else None); log.append("$ " + " ".join(map(str, a)).replace(W, "W") + f"   -> {r.returncode} " + (" ".join((r.stderr + r.stdout).split("\n")[1:3])[:150] if r.returncode else "") + (" | " + "; ".join(c).replace(W, "W")[:300] if a[0] == "debugfs" else ""))
        if r.returncode < 0: b = f"{a[0]} died {r.returncode}", r.stderr[-500:]; break
        if r.returncode == 98: b = f"{a[0]} never ends", ""; break
        if a[0] == "debugfs":
            if re.search(r"No space|could not|Could not|no free|not found|Ext2 (file|inode)|space", r.stderr + r.stdout) and "debugfs:" in (r.stderr + r.stdout):
                e = [l for l in r.stderr.splitlines() if not l.startswith("debugfs 1")]
                if e: return None, log, "full"
            want = w2
        if a[0] == "e2image" and r.returncode == 0:
            if a[1] == "-Qa":
                r2 = sh(["e2image", "-r", W + "/i2", W + "/i3"]); 
                if r2.returncode: b = "qcow2 back failed", r2.stderr[-300:]; break
                os.replace(W + "/i3", img)
            else: os.replace(W + "/i2", img)
        if undo and r.returncode == 0 and os.path.exists(undo) and R.random() < .7:
            r = sh(["e2undo", undo, img]); now = open(img, "rb").read(); log.append(f"$ e2undo  -> {r.returncode} {r.stderr[-100:]}")
            if r.returncode == 0 and now[:len(before)] != before: x = next(i for i in range(min(len(now), len(before))) if now[i] != before[i]) if now[:len(before)] != before[:len(now)] else -1; b = "e2undo: other bytes", f"first at {x} of {len(before)}, now {len(now)}"; break
        if r.returncode and a[0] == "resize2fs" and "Please run 'e2fsck -f" in r.stderr + r.stdout: sh(["e2fsck", "-fy", img])
        if a[0] == "tune2fs" or r.returncode: sh(["e2fsck", "-fy", img]) if "run e2fsck" in (r.stdout + r.stderr).lower() or "e2fsck -f" in r.stdout + r.stderr else 0
        b = check(a[0] + (" " + a[1] if str(a[1]).startswith("-") and a[0] not in ("resize2fs", "debugfs") else "") + (" " + a[2] if a[0] == "tune2fs" and a[1] in ("-O", "-Q") else "") + (" refused" if r.returncode not in ok else ""))
        if b: break
    return (b[0] if b else None), log + ([b[1][:1800]] if b and show else []), ""
if SHOW:
    for s in SHOW: b, l, x = round_(s, True); print("=====", s, b, x); print("\n".join(l))
    shutil.rmtree(W, ignore_errors=True); sys.exit()
end = time.time() + SECS; s = SEED; C = {}; X = {}; st = 0
while time.time() < end:
    b, l, x = round_(s); X[x] = X.get(x, 0) + 1; st += len(l)
    if b: C.setdefault(b, []).append(s)
    s += 1
print(f"rounds {s-SEED} {X}, commands {st}, bad {sum(map(len, C.values()))}")
for k, v in sorted(C.items(), key=lambda a: -len(a[1])): print(len(v), k, v[:6])
shutil.rmtree(W, ignore_errors=True)
