import os, sys, pty, random, time, select, struct, fcntl, termios, collections, shutil
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/dev/shm/nn{os.getpid()}"; os.makedirs(W, exist_ok=True); NANO = os.environ.get("NANO", "nano"); C = collections.Counter()
K = {"up": "\x1b[A", "down": "\x1b[B", "right": "\x1b[C", "left": "\x1b[D", "home": "\x01", "end": "\x05", "cright": "\x1b[1;5C", "cleft": "\x1b[1;5D", "first": "\x1b\\", "last": "\x1b/"}
OPS = {"type": None, "enter": "\r", "bs": "\x7f", "del": "\x04", "cut": "\x0b", "cut x2": "\x0b\x0b", "paste": "\x15", "copy": "\x1b6", "mark": "\x1ba", "unmark": "", "justify": "\x0a", "indent": "\x1b}", "unindent": "\x1b{", "comment": "\x1b3", "tab": "\t", "zap": "\x1b\x7f", "wordbs": "\x1b\x08", "worddel": "\x1b[3;5~", "cut to end": "\x1bT", "replace": None, "complete": "\x1d"}
def run(data, keys, opts, pre=""):
    p = W + "/f.txt"; open(p, "wb").write(data); pid, fd = pty.fork()
    if pid == 0: os.environ.update(TERM="xterm", HOME=W, LANG="C.UTF-8"); os.execvp(NANO, [NANO, "-I"] + opts + [p])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0)); time.sleep(.03); out = b""
    def rd(t):
        nonlocal out
        while select.select([fd], [], [], t)[0]:
            try: x = os.read(fd, 65536)
            except OSError: return False
            if not x: return False
            out += x
        return True
    rd(.04)
    for k in keys:
        if isinstance(k, tuple): rd(.01); shutil.copy(p, W + "/" + k[1]); continue
        os.write(fd, k.encode()); rd(.0025 if len(k) < 3 or k[0] == "\x1b" else .006)
    os.write(fd, b"\x18"); t0 = time.time()
    while time.time() - t0 < 3:
        rd(.02); a, st = os.waitpid(pid, os.WNOHANG)
        if a: os.close(fd); return True, st, out
        if time.time() - t0 > .3: os.write(fd, b"n")
    os.kill(pid, 9); os.waitpid(pid, 0); os.close(fd); return False, -1, out
def gen(R):
    ln = lambda: R.choice(["", "  ", "\t", "# ", "> "] if R.random() < .3 else [""]) + " ".join(R.choice(["alpha", "be", "gamma ray", "日本", "é", "x" * 20, "a.b", "one,"]) for _ in range(R.choice([0, 1, 3, 8, 25]))); d = "\n".join(ln() for _ in range(R.randrange(1, 14))) + R.choice(["\n", "\n", "\n", ""])
    ks = []; log = []
    for _ in range(R.randrange(2, 16)):
        for _ in range(R.randrange(0, 5)): m = R.choice(list(K)); ks.append(K[m]); log.append(m)
        o = R.choice(list(OPS)); log.append(o.upper())
        if o == "type": s = R.choice(["Q", "zz ", "word", " ", "日", "a b"]); log[-1] += ":" + s; ks += list(s)
        elif o == "replace": a, b = R.choice([("a", "ZZ"), ("be", ""), ("one", "two"), (" ", "_"), ("x", "xx")]); ks += ["\x1c", a, "\r", b, "\r", "a"]; log[-1] += f":{a}>{b}"
        elif OPS[o]: ks += [OPS[o]] if OPS[o][0] == "\x1b" or len(OPS[o]) == 1 else list(OPS[o])
    return d.encode(), ks, log
def one(seed):
    R = random.Random(seed); d, ks, log = gen(R); opts = R.choice([[], [], ["-i"], ["-b", "-r", "40"], ["-S"], ["-L"], ["-E", "-T", "4"], ["-k"], ["-i", "-b", "-r", "30"], ["-U"]])
    save = "\x13"; u = ["\x1bu"] * (len(ks) + 12 + (150 if any("REPLACE" in x for x in log) else 0)); r = ["\x1be"] * len(u)
    ks2 = [k for k in ks]; nk = "\x1ba"  # leave the mark off before undo
    ok, st, out = run(d, ks2 + [save, ("copy", "after")] + u + [save, ("copy", "undone")] + r + [save, ("copy", "redone")], opts)
    if not ok or st: return "END", opts, log, st
    a, un, re = [open(f"{W}/{x}", "rb").read() for x in ("after", "undone", "redone")]; d2 = d if d.endswith(b"\n") or "-L" in opts else d + b"\n"
    if un != d and un != d2 and un.rstrip(b"\n") != d.rstrip(b"\n"): return "UNDO", opts, log, d, un
    if re != a and re.rstrip(b"\n") != a.rstrip(b"\n"): return "REDO", opts, log, a, re
if __name__ == "__main__":
    if len(sys.argv) > 3: r = one(int(sys.argv[3])); print(*(r or ["same"]), sep="\n"); sys.exit()
    T0 = time.time(); s = SEED; bad = []
    while time.time() - T0 < SECS:
        r = one(s); C[r[0] if r else "same"] += 1; r and bad.append((len(r[2]), s, r)); s += 1
    print(dict(C)); [print(x[1], x[2][0], x[2][1], " ".join(x[2][2])) for x in sorted(bad, key=lambda z: z[0])[:12]]; shutil.rmtree(W)
