# systemd-analyze calendar against a slow and simple oracle that walks second by second over candidate times
import random, subprocess, sys, datetime as D, zoneinfo, re, os, calendar
SEED, N = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(SEED); WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
def comp(lo, hi, w=2):
    k = R.random(); f = lambda x: f"{x:0{w}d}" if w else str(x)
    if k < .35: x = R.randrange(lo, hi + 1); return f(x), {x}
    if k < .5: xs = sorted(R.sample(range(lo, hi + 1), R.randrange(2, 4))); return ",".join(map(f, xs)), set(xs)
    if k < .65: a = R.randrange(lo, hi); b = R.randrange(a + 1, hi + 1); return f"{f(a)}..{f(b)}", set(range(a, b + 1))
    if k < .8: a, s = R.randrange(lo, min(hi, lo + 12) + 1), R.choice([2, 3, 5, 7, 10, 15]); return f"{f(a)}/{s}", set(range(a, hi + 1, s))
    if k < .85: a = R.randrange(lo, hi); b = R.randrange(a + 1, hi + 1); s = R.choice([2, 3, 5]); return f"{f(a)}..{f(b)}/{s}", set(range(a, b + 1, s))
    return "*", set(range(lo, hi + 1))
def one():
    wd = None; s = ""
    if R.random() < .35:
        if R.random() < .5: x = sorted(R.sample(range(7), R.randrange(1, 4))); s = ",".join(WD[i] for i in x); wd = set(x)
        else: a = R.randrange(6); b = R.randrange(a + 1, 7); s = f"{WD[a]}..{WD[b]}"; wd = set(range(a, b + 1))
        s += " "
    ms, m = comp(1, 12) if R.random() < .35 else ("*", set(range(1, 13))); last = None
    if R.random() < .15: k = R.randrange(1, 8); ds, last = f"~{k:02d}", {k}; d = None
    else: ds, d = comp(1, 31) if R.random() < .5 else ("*", set(range(1, 32))); ds = "-" + ds
    hs, h = comp(0, 23); mi, mn = comp(0, 59) if R.random() < .6 else ("00", {0}); ss, sc = ("00", {0}) if R.random() < .8 else (lambda x: (f"{x:02d}", {x}))(R.randrange(60))
    return f"{s}*-{ms}{ds} {hs}:{mi}:{ss}", (wd, m, d, last, h, mn, sc)
def oracle(q, base, tz, n):
    wd, m, d, last, h, mn, sc = q; out = []; day = base.astimezone(tz).date(); hm = sorted((a, b, c) for a in h for b in mn for c in sc)
    for _ in range(366 * 9):
        ml = calendar.monthrange(day.year, day.month)[1]
        if day.month in m and (wd is None or day.weekday() in wd) and (day.day in d if d is not None else (ml - day.day + 1) in last):
            for t in hm:
                for fold in (0, 1):
                    x = D.datetime(day.year, day.month, day.day, *t, tzinfo=tz, fold=fold); u = x.astimezone(D.timezone.utc)
                    if u.astimezone(tz).replace(tzinfo=None) != x.replace(tzinfo=None): continue      # hour that does not exist
                    if fold and u == x.replace(fold=0).astimezone(D.timezone.utc): continue
                    if u > base: out.append(u)
            out = sorted(set(out))
            if len(out) >= n + 2: return out[:n]
        day += D.timedelta(1)
    return out[:n]
bad = {}; ok = 0; Z = ["UTC", "Europe/Berlin", "America/New_York", "Asia/Kolkata", "Australia/Lord_Howe", "America/Sao_Paulo", "Africa/Cairo", "Europe/London", "Pacific/Auckland", "America/Santiago"]
for i in range(N):
    e, q = one(); z = R.choice(Z); tz = zoneinfo.ZoneInfo(z); base = D.datetime(2026, 1, 1, tzinfo=D.timezone.utc) + D.timedelta(seconds=R.randrange(3 * 365 * 86400))
    if R.random() < .5:  # near a clock change
        t = base
        for _ in range(400):
            if t.astimezone(tz).utcoffset() != (t + D.timedelta(1)).astimezone(tz).utcoffset(): base = t - D.timedelta(hours=R.randrange(0, 30)) + D.timedelta(days=1); break
            t += D.timedelta(1)
    r = subprocess.run(["systemd-analyze", "calendar", "--iterations=4", "--base-time=" + base.strftime("%Y-%m-%d %H:%M:%S UTC"), e], capture_output=True, text=True, env={**os.environ, "TZ": z, "LC_ALL": "C"}); got = []
    o = r.stdout; loc = re.findall(r"(?:Next elapse|Iteration #\d+): (?:\w+ )?(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\S+)", o); utc = re.findall(r"\(in UTC\): (?:\w+ )?(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) UTC", o)
    got = [D.datetime.strptime(x, "%Y-%m-%d %H:%M:%S").replace(tzinfo=D.timezone.utc) for x in (utc or [a for a, b in loc])]; w = oracle(q, base, tz, 4)
    if got == w or (not w and "never" in o): ok += 1; continue
    first = next((k for k in range(4) if k >= len(got) or k >= len(w) or got[k] != w[k]), 4); f = lambda x: x.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S %z"); kind = "clock change" if any(abs((x + D.timedelta(hours=30)).astimezone(tz).utcoffset() - (x - D.timedelta(hours=30)).astimezone(tz).utcoffset()) for x in (w + got)[:8]) else "NORMAL DAY"
    bad.setdefault(kind, []).append((e, z, f(base), "systemd", [f(x) for x in got[first:first + 2]], "expected", [f(x) for x in w[first:first + 2]]))
print("ok", ok, {k: len(v) for k, v in bad.items()})
for k, v in bad.items():
    for x in sorted(v, key=lambda x: len(x[0]))[:6]: print(k, *x)
