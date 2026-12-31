import sys, random, time; from netplan_settings import *
import collections
L = [l.strip("\n") for l in open("props.txt") if l.strip() and not l.startswith("#")]
G = collections.defaultdict(list)
for l in L:
    b, *kv = l.split("|")
    if kv: G[b].append(kv)
for b in list(G):
    if b not in "ew": G[b] += [x for x in G["e"] if x[0].startswith(("ipv", "connection"))]
G["w"] += [x for x in G["e"] if x[0].startswith(("ipv", "connection"))]
S = int(sys.argv[1]); end = time.time() + int(sys.argv[2]); C = collections.Counter(); X = {}; n = 0; ref = 0
while time.time() < end:
    R = random.Random(S); S += 1; b = R.choice(["e", "e", "w", "w"] + [x for x in G if x not in "ew"]); d = {}
    for kv in R.sample(G[b], R.choice([2, 3, 4, 6])):
        for i in range(0, len(kv), 2): d[kv[i]] = kv[i + 1]
    ks = sorted(d, key=lambda k: (not k.endswith("method"), not k.endswith("addresses"), k)); kv = [z for k in ks for z in (k, d[k])]
    r, y = one({"e": ETH, "w": WIFI}.get(b) or b.split(" "), kv); n += 1
    if isinstance(r, str):
        if r.startswith("import"): C[r[:110]] += 1; X.setdefault(r[:110], (b, kv))
        ref += 1; continue
    for k, v in r.items():
        if v[1] is None and len(r) > 6: k = "ALL GONE"
        q = f"{k} {'gone' if v[1] is None else 'new' if v[0] is None else 'changed'}"
        if q not in X or len(X[q][1]) > len(kv): X[q] = (b, kv, v)
        C[q] += 1
print("tried", n, "refused", ref)
for k, c in C.most_common(60): print(c, k, str(X[k])[:420])
