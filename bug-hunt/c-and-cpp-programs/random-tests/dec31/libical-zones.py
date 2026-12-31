import random, subprocess, sys, datetime, zoneinfo, collections
R = random.Random(int(sys.argv[2])); Z = sorted(l.split("\t")[2].strip() for l in open(sys.argv[3] + "/usr/share/zoneinfo/tzdata.zi".replace("tzdata.zi", "zone1970.tab" if 0 else "zone.tab")) if l[0] != "#"); q = []
for z in Z:
    for _ in range(int(sys.argv[4])): q.append((z, R.randrange(1735689600, 2240524800)))
r = subprocess.run(sys.argv[1].split() + sys.argv[5:], input="\n".join(f"{a} {b}" for a, b in q), capture_output=True, text=True); bad = collections.defaultdict(list); n = 0
for l in r.stdout.split("\n"):
    f = l.split()
    if len(f) < 3: continue
    n += 1; w = datetime.datetime.fromtimestamp(int(f[1]), zoneinfo.ZoneInfo(f[0])).replace(tzinfo=None).isoformat()
    if f[2] != w: bad[f[0]].append((w, f[2]))
    elif f[3] not in ("0", "3600", "-3600", "1800", "-1800"): bad[f[0]].append(("back", w, f[3]))
print("answers", n, "zones", len(Z), "zones with wrong time", len(bad), r.stderr[-200:])
for z, b in list(bad.items())[:25]: print(z, len(b), b[0], b[-1])
