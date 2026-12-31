import sys, random, subprocess, time, collections
src = open("libical-rules.py").read().replace('gi.require_version("ICalGLib", "3.0"); from gi.repository import ICalGLib as I', '').replace(', gi\n', '\n'); exec(src.split("if __name__")[0])
p = subprocess.Popen(["./kcalendarcore-rules"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={"LANG": "C.UTF-8", "QT_QPA_PLATFORM": "offscreen", "TZ": "UTC"}); s = int(sys.argv[1]); T0 = time.time(); bad = []; ref = []; C = collections.Counter()
while time.time() - T0 < int(sys.argv[2]):
    R = random.Random(s); st, r = gen(R); r = r.replace("UNTIL=", "UNTIL=").replace("00;", "00;"); 
    if "UNTIL" in r: r += "Z"
    r2 = r.replace("Z", "") ; p.stdin.write(st.strftime("%Y%m%dT%H%M%S ") + r + "\n"); p.stdin.flush(); a = p.stdout.readline().split(); b = [t.strftime("%Y%m%dT%H") for t in du(st, r2, 41)]; s += 1
    if a == ["REFUSED"]: C["refused"] += 1; ref.append(r); continue
    if a[:35] == b[:35]: C["same"] += 1; continue
    sync = b and b[0] == st.strftime("%Y%m%dT%H"); 
    if not sync and a[:1] == [st.strftime("%Y%m%dT%H")] and a[1:35] == b[:34]: C["only the start"] += 1; continue
    if not sync and "COUNT" in r: C["outside with count"] += 1; continue
    C["diff in rule" if sync else "diff start outside"] += 1; bad.append((not sync, len(r), s - 1, st, r, a[:6], b[:6], len(a), len(b)))
print(dict(C), ref[:6]); [print(x[2], x[3].strftime("%a %y-%m-%d"), x[4], "\n   kcal", *x[5], x[7], "\n   util", *x[6], x[8]) for x in sorted(bad)[:14]]
