#!/usr/bin/env python3
# usage: mbf.py <first seed> <seconds> [seeds]     two Maildirs, a person on each side, mbsync between them. No mail may get lost or doubled.
import collections, os, random, re, shutil, subprocess, sys, time
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); SHOW = list(map(int, sys.argv[3:])); W = f"/t/mb{os.getpid()}"; BOX = ["INBOX", "Work", "Archive"]
def path(s, b): return f"{W}/{s}/{b}"
def files(s, b): return [os.path.join(path(s, b), d, f) for d in ("cur", "new") for f in sorted(os.listdir(path(s, b) + "/" + d))] if os.path.isdir(path(s, b)) else []
def mid(f): return re.search(r"^X-Id: (\S+)", open(f).read(), re.M)[1]
def flags(f): return "".join(sorted(set(f.split(":2,")[1]))) if ":2," in f else ""
def view(s): return {b: collections.Counter((mid(f)) for f in files(s, b)) for b in BOX}
def round_(seed, show=False):
    R = random.Random(seed); shutil.rmtree(W, ignore_errors=True); n = 0; log = []
    for s in "NF":
        for b in BOX if s == "F" else BOX[:R.choice([1, 3])]: [os.makedirs(path(s, b) + "/" + d) for d in ("cur", "new", "tmp")]
    ex = R.choice(["Both", "Both", "None", "Near", "Far"]); alt = R.choice([0, 1]); sync = R.choice(["All", "All", "All", "All", "Pull", "New Flags"]) if R.random() < .3 else "All"; msize = R.choice([0, 0, 3000]); 
    open(W + "/rc", "w").write(f"MaildirStore n\nPath {W}/N/\nInbox {W}/N/INBOX\nSubFolders Verbatim\nAltMap {'yes' if alt else 'no'}\n\nMaildirStore f\nPath {W}/F/\nInbox {W}/F/INBOX\nSubFolders Verbatim\n" + (f"MaxSize {msize}\n" if msize else "") + f"\nChannel c\nFar :f:\nNear :n:\nPatterns *\nCreate Both\nExpunge {ex}\nSync {sync}\nSyncState {R.choice(['*', W + '/st/'])}\nCopyArrivalDate {R.choice(['yes', 'no'])}\n"); os.makedirs(W + "/st"); os.makedirs(W + "/home"); live = {}; where = {}
    def run():
        r = subprocess.run(["mbsync", "-q", "-c", W + "/rc", "c"], capture_output=True, text=True, timeout=30, env=dict(os.environ, HOME=W + "/home")); return r.returncode, r.stderr[:300] + r.stdout[:200]
    def act():
        nonlocal n; s = R.choice("NF"); b = R.choice(BOX); fs = files(s, b); k = R.random()
        if not os.path.isdir(path(s, b)): return
        if k < .4 or not fs:
            for _ in range(R.choice([1, 1, 3])):
                n += 1; d = R.choice(["new", "cur"]); f = f"{path(s, b)}/{d}/{1600000000 + n}.M{n}.h" + (":2," + R.choice(["", "S", "FS", "RS"]) if d == "cur" else ""); open(f, "w").write(f"From: a@example.org\nSubject: m{n}\nX-Id: m{n}\nMessage-ID: <m{R.choice([n, n, 1])}@x>\n\nbody {n}\n" + "x" * R.choice([10, 10, 4000])); live[f"m{n}"] = b; log.append(f"{s} {b}: new m{n}")
        else:
            f = R.choice(fs); m = mid(f); 
            if k < .65: q = path(s, b) + "/cur/" + os.path.basename(f).split(":2,")[0] + ":2," + R.choice(["", "S", "FS", "S", "RS", "DS"]); os.rename(f, q); log.append(f"{s} {b}: flags {m} {flags(q)}")
            elif k < .75: q = path(s, b) + "/cur/" + os.path.basename(f).split(":2,")[0] + ":2,ST"; os.rename(f, q); live.pop(m, None); log.append(f"{s} {b}: trash flag {m}")
            elif k < .85: os.unlink(f); live.pop(m, None); log.append(f"{s} {b}: delete {m}")
            else:
                t = R.choice([x for x in BOX if x != b]); 
                if os.path.isdir(path(s, t)):
                    g = os.path.basename(f); g = re.sub(r",U=\d+", "", g); 
                    if not os.path.exists(path(s, t) + "/cur/" + g): os.rename(f, path(s, t) + "/cur/" + g); log.append(f"{s} {b}: move {m} to {t} {'with' if ',U=' in g else 'without'} U"); live.update({m: t}) if m in live else None
    for rnd in range(R.choice([3, 6])):
        for _ in range(R.choice([1, 3, 8])): act()
        rc, e = run(); log.append(f"== sync {rc} {e.strip()[:200]}")
        if rc and "Maildir" not in e: return f"sync says {rc}: {re.sub(r'[0-9]+', 'N', e.replace(W, 'W'))[:90]}", log + [open(W + '/rc').read()]
        if rc: return f"error {re.sub(r'[0-9]+', 'N', e.replace(W, 'W'))[:110]}", log + [open(W + '/rc').read()]
        a, z = view("N"), view("F"); al = sum(a.values(), collections.Counter()); zl = sum(z.values(), collections.Counter())
        for m, b in live.items():
            if b is None: continue
            if not al[m] and not zl[m]: return "mail lost on both sides", log + [m, open(W + "/rc").read()]
            if sync == "All" and not msize and (not al[m] or not zl[m]): return f"mail missing on one side", log + [m, open(W + "/rc").read()]
            if sync == "All" and (al[m] > 1 or zl[m] > 1) and max(list(x[m] for x in a.values()) + list(x[m] for x in z.values())) > 1: return "mail twice in one folder", log + [m, open(W + "/rc").read()]
    return None, log
if SHOW:
    for s in SHOW: b, l = round_(s, True); print("=====", s, b); print("\n".join(l))
    shutil.rmtree(W, ignore_errors=True); sys.exit()
end = time.time() + SECS; s = SEED; C = {}
while time.time() < end:
    b, l = round_(s)
    if b: C.setdefault(b, []).append((len(l), s))
    s += 1
print(f"rounds {s-SEED}, bad {sum(map(len, C.values()))}")
for k, v in sorted(C.items(), key=lambda a: -len(a[1]))[:15]: print(len(v), repr(k), sorted(v)[:4])
shutil.rmtree(W, ignore_errors=True)
