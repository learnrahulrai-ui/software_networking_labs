import sys, random, time, collections, datetime as dt, gi
gi.require_version("ICalGLib", "3.0"); from gi.repository import ICalGLib as I
from dateutil.rrule import rrulestr
C = collections.Counter(); D = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
def gen(R):
    f = R.choice(["DAILY", "WEEKLY", "WEEKLY", "MONTHLY", "MONTHLY", "YEARLY"]); p = [f"FREQ={f}"]; 
    if R.random() < .5: p.append(f"INTERVAL={R.choice([1, 2, 2, 3, 4, 6, 13])}")
    if f == "WEEKLY" and R.random() < .8: p.append("BYDAY=" + ",".join(R.sample(D, R.randrange(1, 5))))
    if f == "WEEKLY" and R.random() < .5: p.append("WKST=" + R.choice(["MO", "SU", "SA"]))
    if f == "MONTHLY":
        k = R.random()
        if k < .35: p.append("BYMONTHDAY=" + ",".join(map(str, R.sample([1, 5, 15, 28, 29, 30, 31, -1, -2], R.choice([1, 1, 2])))))
        elif k < .7: p.append("BYDAY=" + ",".join(R.choice(["1", "2", "3", "4", "5", "-1", "-2"]) + d for d in R.sample(D, R.choice([1, 1, 2]))))
        elif k < .9: p.append("BYDAY=" + ",".join(R.sample(D, R.choice([1, 2, 5])))); p.append("BYSETPOS=" + R.choice(["1", "2", "3", "-1", "-2", "1,-1"]))
        if R.random() < .15: p.append("BYMONTH=" + ",".join(map(str, sorted(R.sample(range(1, 13), 3)))))
    if f == "YEARLY":
        k = R.random()
        if k < .5: p.append("BYMONTH=" + ",".join(map(str, sorted(R.sample(range(1, 13), R.choice([1, 2])))))); 
        if .2 < k < .5: p.append("BYDAY=" + R.choice(["1", "2", "3", "4", "-1"]) + R.choice(D))
        elif k < .2: p.append("BYMONTHDAY=" + str(R.choice([1, 15, 29, 30, 31, -1])))
        elif .5 <= k < .6: p.append("BYWEEKNO=" + str(R.choice([1, 20, 53, -1]))); p.append("BYDAY=" + R.choice(D))
        elif .6 <= k < .7: p.append("BYYEARDAY=" + str(R.choice([1, 100, 200, 366, -1])))
    if f == "DAILY" and R.random() < .3: p.append("BYDAY=" + ",".join(R.sample(D, 5)))
    if f == "DAILY" and R.random() < .15: p.append("BYMONTH=" + str(R.randrange(1, 13)))
    s = dt.datetime(2024, 1, 1) + dt.timedelta(days=R.randrange(0, 1200), hours=R.randrange(24)); k = R.random()
    if k < .3: p.append(f"COUNT={R.randrange(1, 30)}")
    elif k < .5: p.append("UNTIL=" + (s + dt.timedelta(days=R.randrange(0, 900), hours=R.choice([0, 0, 1, -1]))).strftime("%Y%m%dT%H%M%S"))
    return s, ";".join(p)
def ical(s, r, n):
    it = I.RecurIterator.new(I.Recurrence.new_from_string(r), I.Time.new_from_string(s.strftime("%Y%m%dT%H%M%S"))); o = []
    for _ in range(n):
        t = it.next()
        if t is None or t.is_null_time(): break
        o.append(dt.datetime(t.get_year(), t.get_month(), t.get_day(), t.get_hour(), t.get_minute()))
    return o
def du(s, r, n):
    o = []
    for t in rrulestr(r, dtstart=s):
        if t.year > 2040 or len(o) >= n: break
        o.append(t)
    return o
if __name__ == "__main__":
    s = int(sys.argv[1]); T0 = time.time(); bad = []; ref = []; r2 = []
    while time.time() - T0 < int(sys.argv[2]):
        R = random.Random(s); st, r = gen(R); 
        try: a = ical(st, r, 40)
        except TypeError: C["refused"] += 1; ref.append(r); s += 1; continue
        b = du(st, r, 40); a = [x for x in a if x.year <= 2040]
        if a == b: C["same"] += 1
        elif a and a[0] == st and [x for x in a if x != st][:35] == [x for x in b if x != st][:35]: C["first day"] += 1
        elif not (b and b[0] == st): C["other, start not in rule"] += 1; r2.append((len(r), s, st, r, a[:6], b[:6]))
        else: C["other"] += 1; bad.append((len(r), s, st, r, a[:6], b[:6]))
        s += 1
    print(dict(C), ref[:4]); [print(x[1], x[2], x[3], "\n   ical", *[t.strftime("%y-%m-%d") for t in x[4]], "\n   util", *[t.strftime("%y-%m-%d") for t in x[5]]) for x in sorted(bad)[:14]]

    import re; print(collections.Counter(re.sub(r"=[^;]*", "", x[3]) for x in r2).most_common(12)); print(collections.Counter("BYDAY=SU only" if "BYDAY=SU" in x[3] and not re.search("BYDAY=[^;]*,", x[3]) else "several" for x in r2 if "WEEKLY" in x[3]))
    [print(x[1], x[2].strftime("%a %y-%m-%d"), x[3], "\n   ical", *[t.strftime("%a %y-%m-%d") for t in x[4]], "\n   util", *[t.strftime("%a %y-%m-%d") for t in x[5]]) for x in [y for y in r2 if "WEEKLY" in y[3] and "," in y[3]][:5]]
