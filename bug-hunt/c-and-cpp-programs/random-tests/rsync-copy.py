#!/usr/bin/env python3
# usage: rsf.py <rsync> <first seed> <seconds> [seeds to show...]
# Random source and destination trees, random options, 1 to 3 syncs with edits between them.
# When rsync ends with 0, every source file must be the same at the destination: bytes, mode, time, links.
import os, random, shutil, stat, subprocess, sys, tempfile, time
RS, SEED, SECS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); REMOTE = os.environ.get("REMOTE")
NAMES = ["a", "b", "big", "d/x", "d/y", "d/e/z", "s", "link", "hard1", "hard2", "d/hard3", "zero", "f1", "f2"]
def blob(R, n):
    k = R.choice(["rand", "text", "holes", "rep", "holes"]); 
    if k == "rand": return R.randbytes(n)
    if k == "text": return (b"some text line %d\n" % R.randrange(9) * (n // 16 + 1))[:n]
    if k == "rep": return (R.randbytes(700) * (n // 700 + 1))[:n]
    o = bytearray(n)
    for _ in range(R.randrange(4)):
        i = R.randrange(n + 1); l = R.choice([1, 100, 5000, 40000]); o[i:i + l] = R.randbytes(min(l, max(0, n - i)))
    return bytes(o[:n])
SIZES = [0, 1, 10, 699, 700, 701, 1024, 4096, 32768, 65536, 131072, 200000, 262144, 262145, 1000000]
def edit(R, top, first=False):
    for f in NAMES:
        p = f"{top}/{f}"; r = R.random()
        if not first and r < 0.4: continue
        os.makedirs(os.path.dirname(p), exist_ok=True); ex = os.path.lexists(p)
        if f == "link":
            if ex: os.unlink(p)
            if R.random() < 0.8: os.symlink(R.choice(["a", "b", "nowhere", "d"]), p)
            continue
        if f.startswith("d/hard") or f.startswith("hard"):
            if ex: os.unlink(p)
            t = f"{top}/{R.choice(['a', 'b', 'd/x', 'big'])}"
            if os.path.isfile(t) and R.random() < 0.7: os.link(t, p)
            continue
        if ex and R.random() < 0.15: os.unlink(p); continue
        if ex and os.path.isfile(p) and R.random() < 0.75:
            b = bytearray(open(p, "rb").read()); k = R.choice(["byte", "append", "cut", "insert", "zero", "move", "touch", "mode", "same"])
            i = R.randrange(len(b) + 1); l = R.choice([1, 700, 5000, 33000])
            if k == "byte" and b: b[min(i, len(b) - 1)] ^= 1 + R.randrange(255)
            elif k == "append": b += blob(R, l)
            elif k == "cut": b = b[:i]
            elif k == "insert": b[i:i] = blob(R, l)
            elif k == "zero": b[i:i + l] = bytes(len(b[i:i + l]))
            elif k == "move": b = b[i:] + b[:i]
            if k == "mode": os.chmod(p, R.choice([0o600, 0o644, 0o755, 0o444, 0o400])); continue
            if k == "touch": os.utime(p, ns=(10**9 * R.randrange(1600000000, 1700000000),) * 2); continue
            m = os.stat(p).st_mode; os.chmod(p, 0o600); open(p, "r+b").write(b); os.truncate(p, len(b)); os.chmod(p, m)
        else:
            if ex: os.unlink(p)
            open(p, "wb").write(blob(R, R.choice(SIZES) + R.choice([0, 0, 1, 13])))
            if R.random() < 0.3: os.chmod(p, R.choice([0o600, 0o644, 0o755, 0o444]))
        # a new time in a different second each, so that the quick check is allowed to trust size and time
        T[0] += 7; os.utime(p, ns=(10**9 * T[0] + R.randrange(10**9),) * 2)
T = [1650000000]
OPT = [["--inplace"], ["--inplace"], ["-S"], ["-S"], ["-H"], ["-H"], ["-z"], ["--no-whole-file"], ["--no-whole-file"], ["-W"], ["--partial"], ["--partial-dir=.p"], ["--delay-updates"], ["--delete"], ["--delete-after"], ["--delete-delay"], ["--delete-during"], ["-c"], ["-y"], ["--backup"], ["--backup", "--backup-dir=../bak"], ["--block-size=700"], ["--block-size=1000"], ["--preallocate"], ["--no-i-r"], ["--fsync"], ["--link-dest=../old"], ["--copy-dest=../old"], ["--compare-dest=../old"], ["-A"], ["-X"], ["--fuzzy-tree"], ["-T", "/dev/shm"], ["--temp-dir=/tmp"], ["--compress-choice=zstd"], ["--compress-choice=lz4"], ["--checksum-choice=md5"], ["--checksum-choice=xxh64"], ["--delay-symlinks"], ["--ignore-times"], ["--size-only-no"], ["--max-alloc=64M"], ["--numeric-ids"], ["-R-no"], ["--sparse", "--inplace"], ["--write-devices-no"], ["--stats"], ["--dirs-no"]]
def snap(top):
    s = {}
    for r, ds, fs in os.walk(top):
        for f in fs + [x for x in ds if os.path.islink(f"{r}/{x}")]:
            p = f"{r}/{f}"; st = os.lstat(p); q = os.path.relpath(p, top)
            s[q] = ("L", os.readlink(p)) if stat.S_ISLNK(st.st_mode) else (st.st_ino, oct(st.st_mode & 0o777), st.st_mtime_ns, open(p, "rb").read())
        for x in ds:
            if not os.path.islink(f"{r}/{x}"): s[os.path.relpath(f"{r}/{x}", top) + "/"] = ("D",)
    return s
def round_(seed):
    R = random.Random(seed); T[0] = 1650000000; top = tempfile.mkdtemp(prefix="rsf", dir="/dev/shm"); log = []
    try:
        for x in ("src", "dst", "old", "bak"): os.mkdir(f"{top}/{x}")
        edit(R, top + "/src", True)
        k = R.choice(["empty", "copy", "own", "old"])
        if k == "copy": subprocess.run(["cp", "-a", top + "/src/.", top + "/dst"])
        if k == "own": edit(R, top + "/dst", True)
        if k == "old" or R.random() < 0.3: subprocess.run(["cp", "-a", top + "/src/.", top + "/old"]); edit(R, top + "/src")
        for n in range(R.choice([1, 2, 3])):
            if n or k == "copy": edit(R, top + "/src")
            if R.random() < 0.2: edit(R, top + "/dst")
            o = [x for x in sum(R.sample(OPT, R.choice([1, 2, 3, 4])), []) if not x.endswith("-no")]
            if "--inplace" in o and any(os.lstat(f"{r}/{f}").st_nlink > 1 for r, _, fs in os.walk(top + "/dst") for f in fs): o = [x for x in o if x != "--inplace"]
            cmd = [RS, "-a"] + o + (["-e", os.path.dirname(os.path.abspath(__file__)) + "/sh.sh", "--rsync-path=" + RS] if REMOTE else []) + [top + "/src/", ("h:" if REMOTE else "") + top + "/dst/"]
            if os.path.isdir(top + "/dst/.p"): shutil.rmtree(top + "/dst/.p")
            r = subprocess.run(cmd, capture_output=True, timeout=60); log.append(" ".join(cmd[1:]).replace(top, "") + f"  -> {r.returncode} " + r.stderr.decode()[:200].replace("\n", " | "))
            if r.returncode in (1, 2, 4): continue   # these options do not go together
            if r.returncode: return log, [("exit", r.returncode)]
            a, b = snap(top + "/src"), snap(top + "/dst"); old = snap(top + "/old") if "--compare-dest=../old" in o else {}; bad = []
            for q in a:
                if q not in b:
                    if q in old and old[q][1:] == a[q][1:]: continue
                    if old and q.endswith("/"): continue
                    bad.append((q, "missing")); continue
                if q.endswith("/"): continue
                if a[q][0] == "L" or b[q][0] == "L":
                    if a[q] != b[q]: bad.append((q, "link", a[q][:2], b[q][:2]))
                    continue
                if a[q][3] != b[q][3]:
                    i = next((i for i in range(min(len(a[q][3]), len(b[q][3]))) if a[q][3][i] != b[q][3][i]), -1); bad.append((q, "BYTES", "len", len(a[q][3]), len(b[q][3]), "first difference at", i))
                elif a[q][1:3] != b[q][1:3]: bad.append((q, "mode or time", a[q][1:3], b[q][1:3]))
            if "-H" in o and "--compare-dest=../old" not in o:
                for q in a:
                    for w in a:
                        if q < w and a[q][0] not in "LD" if isinstance(a[q][0], str) else q < w and a[q][0] == a[w][0] and q in b and w in b and b[q][0] != b[w][0]: bad.append((q, w, "not hard linked"))
            if any(x.startswith("--delete") for x in o):
                for q in b:
                    if q not in a and not q.startswith(".p") and "~" not in q and "--backup" not in o: bad.append((q, "not deleted"))
            if bad: return log, bad
        return None
    finally: shutil.rmtree(top, ignore_errors=True)
if SHOW:
    for s in SHOW:
        x = round_(s); print("=====", s, *(("\n".join(x[0]), "\n", x[1][:5]) if x else ("fine",)))
    sys.exit()
end = time.time() + SECS; seed = SEED; seen = {}; n = 0
while time.time() < end:
    x = round_(seed); n += 1
    if x: seen.setdefault(tuple(sorted({str(y[1]) if y[0] != "exit" else str(y) for y in x[1]})), []).append(seed)
    seed += 1
print("rounds", n)
for k, v in sorted(seen.items(), key=lambda a: -len(a[1])): print(len(v), k, v[:6])
