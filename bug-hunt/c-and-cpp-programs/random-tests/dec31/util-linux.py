import os, random, subprocess, sys, time, shutil, hashlib, stat
B = "util-linux"  # folder of a build; SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/dev/shm/ul{os.getpid()}"; C = {}
def sh(*a, **k): return subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=30, **k)
def snap(d): return {os.path.relpath(os.path.join(a, f), d): (open(os.path.join(a, f), "rb").read()) for a, _, fs in os.walk(d) for f in fs if not os.path.islink(os.path.join(a, f))}
def spr(R, p, n):
    with open(p, "wb") as f:
        f.truncate(n)
        for _ in range(R.choice([0, 1, 4])): f.seek(R.randrange(max(1, n)) // R.choice([1, 4096]) * 1); f.write(R.choice([b"\0" * 9000, b"x" * 5000, R.randbytes(3), b"\0" * 4096]))
        if R.random() < .7: f.truncate(n)
def hl(R):
    os.makedirs(W + "/a/b"); base = [R.randbytes(R.choice([0, 1, 100, 1 << 20, 70000, 8192])) for _ in range(3)]
    for i in range(R.choice([3, 8, 20])):
        p = W + R.choice(["/a/", "/a/b/"]) + f"f{i}"; k = R.random(); d = R.choice(base)
        if k < .4: open(p, "wb").write(d)
        elif k < .6 and d: q = bytearray(d); q[R.choice([0, len(q) - 1, R.randrange(len(q))])] ^= 1; open(p, "wb").write(q)
        elif k < .7: spr(R, p, R.choice([20000, 200000, 1 << 20]))
        elif k < .8: open(p, "wb").write(d + b"\0" * R.choice([1, 4096]))
        else: open(p, "wb").write(d[:len(d) // 2])
        if R.random() < .3: os.chmod(p, 0o600)
        if R.random() < .4: os.utime(p, (R.choice([1, 2]), R.choice([1, 2])))
    a = snap(W + "/a"); st = {f: (os.lstat(W + "/a/" + f).st_mode, int(os.lstat(W + "/a/" + f).st_mtime)) for f in a}; o = [x for x in ["-t", "-p", "-o", "-O", "-m", "-M", "-X", "-c", "-f", "--respect-dir", "-F", "--reflink=auto", "--real-size", "-y sha256", "-y memcmp", "-b 1M", "-r 4K", "-s 1", "-S 100000"] if R.random() < .15]
    r = sh(B + "/hardlink", *" ".join(o).split(), W + "/a"); b = snap(W + "/a")
    if a != b: return f"hardlink content changed {sorted(o)}"
    if not {"-t", "-c", "-p"} & set(o) and any(st[f] != (os.lstat(W + "/a/" + f).st_mode, int(os.lstat(W + "/a/" + f).st_mtime)) for f in a): return f"hardlink mode/time changed {sorted(o)}"
    if r.returncode < 0: return "hardlink died"
def fa(R):
    os.makedirs(W); p = W + "/f"; n = R.choice([5000, 100000, 1 << 20, 4096 * 7]); spr(R, p, n); d = open(p, "rb").read(); o = R.choice([["-d"], ["-d", "-o", R.randrange(n)], ["-d", "-l", R.randrange(1, n)], ["-d", "-o", R.randrange(n), "-l", R.randrange(1, n)]]); r = sh(B + "/fallocate", *o, p)
    if open(p, "rb").read() != d: return f"fallocate {o[0:1]} {len(o)} content changed"
def sf(R):
    os.makedirs(W); p = W + "/d"; S = 2048 * 40; open(p, "wb").truncate(S * 512); L = R.choice(["gpt", "dos"]); n = R.choice([2, 3, 4]); pos = 2048; T = []
    for i in range(n): z = R.choice([2048, 5000, 9000]); pos += R.choice([0, 0, 700, 3000]); T.append([pos, z]); pos += z
    s = f"label: {L}\n" + "".join(f"start={a}, size={z}\n" for a, z in T); r = sh(B + "/sfdisk", "-q", p, input=s)
    if r.returncode: return None
    with open(p, "r+b") as f: data = [R.randbytes(z * 512) for _, z in T]; [(f.seek(a * 512), f.write(x)) for (a, z), x in zip(T, data)]
    i = R.randrange(n); t = R.choice([f"{'-' if R.random() < .5 else '+'}{R.choice([1, 100, 700, 2048, 3000])},", f"{R.randrange(2048, S - 9000)},", f"+0,+{R.randrange(1, 3000)}", f",{'-' if 0 else '+'}"]); r = sh(B + "/sfdisk", "-q", "-N", i + 1, "--move-data=" + W + "/log", p, input=t + "\n")
    j = sh(B + "/sfdisk", "-d", p).stdout; now = [(int(l.split("start=")[1].split(",")[0]), int(l.split("size=")[1].split(",")[0])) for l in j.splitlines() if "start=" in l]
    with open(p, "rb") as f:
        if len(now) != n: return f"sfdisk lost a partition {L}"
        for k, ((a, z), x) in enumerate(zip(now, data)):
            f.seek(a * 512); y = f.read(len(x))
            if y != x and (k != i or (z * 512 >= len(x) and r.returncode == 0)): return f"sfdisk move {L}: data of {'the moved' if k == i else 'another'} partition changed, exit {r.returncode}"
end = time.time() + SECS; s = SEED
while time.time() < end:
    R = random.Random(s); shutil.rmtree(W, ignore_errors=True); fn = R.choice([hl, fa, sf]); b = fn(R)
    if b: C.setdefault(b, []).append(s)
    s += 1
print("rounds", s - SEED); [print(len(v), k, v[:4]) for k, v in sorted(C.items(), key=lambda a: -len(a[1]))[:14]]; shutil.rmtree(W, ignore_errors=True)
