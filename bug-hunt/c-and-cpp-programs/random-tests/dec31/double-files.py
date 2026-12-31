import os, sys, random, subprocess, shutil, hashlib, time
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/t/dup{os.getpid()}"; C = {}
def run(c, inp=''): return subprocess.run('timeout 5 sh -c ' + __import__('shlex').quote(c), shell=True, capture_output=True, text=True, errors='replace', input=inp, cwd=W, env={**os.environ, "HOME": W + "/home", "XDG_CACHE_HOME": W + "/home/.c", "XDG_CONFIG_HOME": W + "/home/.f", "LC_ALL": "C.UTF-8"})
def snap(d):
    s = {}
    for r, ds, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            if os.path.islink(p): continue
            s[p] = hashlib.md5(open(p, "rb").read()).hexdigest()
    return s
TOOLS = {"fdupes": ["fdupes -r -d -N {o} data", "fdupes -r -d -N -c {o} data"], "jdupes": ["jdupes -r -d -N {o} data", "jdupes -r -L {o} data", "jdupes -r -y hdb.txt -d -N {o} data", "jdupes -r -l {o} data"], "rmlint": ["rmlint {o} data > /dev/null && sh rmlint.sh -d", "rmlint --xattr {o} data > /dev/null && sh rmlint.sh -d", "rmlint -D {o} data >/dev/null && sh rmlint.sh -d", "rmlint -T df,dd,emptydirs {o} data > /dev/null && sh rmlint.sh -d", "rmlint -c sh:hardlink {o} data >/dev/null && sh rmlint.sh -d", "rmlint -c sh:symlink {o} data >/dev/null && sh rmlint.sh -d"]}
OPT = {"fdupes": ["", "-H", "-n", "-o name -i", "-A", "-S", "-G 10", "-s"], "jdupes": ["", "-H", "-z", "-A", "-O", "-X size+:10", "-s", "-1", "-I" if 0 else "", "-T" if 0 else ""], "rmlint": ["", "-m a -k" if 0 else "", "-g" if 0 else "", "-r", "-f", "-F" if 0 else "", "-S a", "-S m", "-e", "--size 1-1G", "-p" if 0 else "", "-j" if 0 else "", "-b" if 0 else "", "-W" if 0 else ""]}
def one(seed):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); os.makedirs(W + "/home"); os.makedirs(W + "/data"); D = [W + "/data"]; log = []
    for _ in range(R.randrange(1, 9)): d = os.path.join(R.choice(D), R.choice(["a", "b", ".hid", "sp ace", "x'y", "é", "-dash"]) + str(R.randrange(9))); os.makedirs(d, exist_ok=True); D.append(d)
    pool = [R.randbytes(R.choice([1, 5, 100, 4096, 5000, 70000])) for _ in range(6)]; pool += [pool[-1][:-1] + b"z", pool[2] + b"", pool[3][:4000] + R.randbytes(96), b""]
    def put(p): 
        if os.path.lexists(p): os.unlink(p)
        k = R.random(); fs = [f for d in D for f in (os.path.join(d, x) for x in os.listdir(d)) if os.path.isfile(f) and not os.path.islink(f)]
        if k < .1 and fs: os.link(R.choice(fs), p)
        elif k < .17 and fs: os.symlink(R.choice(fs), p)
        elif k < .2: os.symlink(R.choice(D), p)
        else: open(p, "wb").write(R.choice(pool)); 
        if R.random() < .3 and not os.path.islink(p): t = 1.7e9 + R.randrange(3); os.utime(p, (t, t))
    for _ in range(R.randrange(4, 26)): put(os.path.join(R.choice(D), R.choice(["f", "g h", "q'u\"o", "n$x", "ü", "-r", ".dot"]) + str(R.randrange(9))))
    for st in range(R.randrange(1, 5)):
        for _ in range(R.randrange(0, 5)):
            D = [d for d in D if os.path.isdir(d)] or [W + "/data"]; os.makedirs(W + "/data", exist_ok=True); put(os.path.join(R.choice(D), R.choice("fgh") + str(R.randrange(9))))
        b = snap(W + "/data"); t = R.choice(list(TOOLS)); c = R.choice(TOOLS[t]).format(o=R.choice(OPT[t])); r = run(c); a = snap(W + "/data"); log.append((c, r.returncode, (r.stdout + r.stderr)[-150:]))
        if r.returncode == 124: return 'HANG', c, log
        lost = set(b.values()) - set(a.values()) - {hashlib.md5(b"").hexdigest()}
        if lost: return "BAD", c.split()[0] + " " + c, log + [[p for p in b if b[p] in lost]]
        ch = [p for p in a if p in b and a[p] != b[p]]
        if ch: return "BAD", "changed " + c, log + [ch]
        dang = [os.path.join(x, f) for x, _, fs in os.walk(W + "/data") for f in fs if os.path.islink(os.path.join(x, f)) and not os.path.exists(os.path.join(x, f))]
        C[t] = C.get(t, 0) + 1; C[t + " removed"] = C.get(t + " removed", 0) + len(b) - len(a)
    return "ok", "", log
if len(sys.argv) > 3: print(one(int(sys.argv[3]))); sys.exit()
T = time.time(); n = 0; ex = {}
while time.time() - T < SECS:
    s = SEED + n; n += 1; r, k, l = one(s); C[r] = C.get(r, 0) + 1
    if r != "ok": ex.setdefault(k, []).append(s)
print("rounds", n, C)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print(len(v), k, v[:4])
shutil.rmtree(W)
