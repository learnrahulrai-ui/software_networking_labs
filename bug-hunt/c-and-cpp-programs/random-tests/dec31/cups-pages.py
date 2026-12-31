import random, sys, time, collections; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cups_pages_lib as p
p.W = f"/tmp/pr{os.getpid()}"; os.makedirs(p.W, exist_ok=True)
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); C = collections.Counter(); bad = []
def rng(R, n):
    a = sorted(R.sample(range(1, n + 2), min(n + 1, R.choice([1, 2, 3, 4])))); out = []; s = set(); i = 0
    while i < len(a):
        if i + 1 < len(a) and R.random() < .5: out.append(f"{a[i]}-{a[i+1]}"); s |= set(range(a[i], a[i+1] + 1)); i += 2
        else: out.append(str(a[i])); s.add(a[i]); i += 1
    return ",".join(out), s
def one(seed):
    R = random.Random(seed); n = R.randrange(1, 10); k = R.choice([1, 1, 2, 3]); o = []; pg = list(range(1, n + 1)); land = [i for i in pg if R.random() < .3] if R.random() < .3 else []
    if R.random() < .2: t, s = rng(R, n); o.append("input-page-ranges=" + t); pg = [x for x in pg if x in s]
    if not pg: return None
    nu = R.choice([1, 1, 1, 2, 4, 6, 9]); nu > 1 and o.append(f"number-up={nu}"); sh = [pg[i:i + nu] for i in range(0, len(pg), nu)]
    if R.random() < .25:
        t, s = rng(R, len(sh)); o.append("page-ranges=" + t); sh = [x for i, x in enumerate(sh, 1) if i in s]
        if not sh: return None
    ps = R.choice(["", "", "", "even", "odd"]); 
    if ps: o.append("page-set=" + ps); sh = sh[1::2] if ps == "even" else sh[0::2]
    dup = R.choice([0, 1]); dup and o.append("sides=two-sided-" + R.choice(["long", "short"]) + "-edge")
    rev = R.random() < .3; rev and o.append("outputorder=reverse"); col = R.random() < .5; col and o.append("collate=true")
    R.shuffle(o); 
    if R.random() < .2: o.append("fit-to-page")
    if R.random() < .1: o.append("mirror=true")
    if R.random() < .2: o.append("page-border=single")
    got, rc, err = p.run(n, k, " ".join(o), land); want = [["P%d" % x for x in s] for s in (sh[::-1] if rev else sh)]; g = [sorted(x) for x in got if x]; want = [sorted(x) for x in want]
    a = want * k; b = [x for x in want for _ in range(k)]; r = None
    if g != a and g != b and sorted(g) == sorted(a): r = "ORDER"
    elif g != a and g != b: r = "PAGES"
    elif col and g != a: r = "COLLATE"
    elif dup and k > 1 and want and g == a and not ps:
        i = 0; ii = []
        for x in range(0, len(got)):
            if got[x]: ii.append(x)
        f = [ii[j * len(want)] % 2 for j in range(k)] if not rev else [ii[(j + 1) * len(want) - 1] % 2 for j in range(k)]
        if len(set(f)) > 1 or f[0]: r = "SIDE"
    return r and (r, n, k, " ".join(o), land, got, want, rc, err)
if __name__ == "__main__":
    if len(sys.argv) > 3: print(one(int(sys.argv[3]))); sys.exit()
    T0 = time.time(); s = SEED
    while time.time() - T0 < SECS: r = one(s); C[r[0] if r else "ok"] += 1; r and bad.append((len(r[3]), s, r)); s += 1
    print(dict(C)); seen = collections.Counter()
    for l, s, r in sorted(bad, key=lambda z: z[0]):
        seen[r[0]] += 1
        if seen[r[0]] < 5: print(s, r[:5], " ".join("+".join(q) or "-" for q in r[5]), "| want", " ".join("+".join(q) or "-" for q in r[6]), r[7:] if r[7] else "")
