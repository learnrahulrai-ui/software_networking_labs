import os, sys, random, subprocess, time, traceback, uno
from com.sun.star.beans import PropertyValue
from com.sun.star.table import CellRangeAddress, CellAddress
from com.sun.star.table import TableSortField, CellAddress
from com.sun.star.sheet.CellInsertMode import DOWN, RIGHT, ROWS, COLUMNS
from com.sun.star.sheet.CellDeleteMode import UP, LEFT
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); ID = f"lo{os.getpid()}"; C = {}; W = f"/tmp/{ID}"; os.makedirs(W, exist_ok=True); NC, NR = 7, 14
def pv(**k): return tuple(PropertyValue(a, 0, b, 0) for a, b in k.items())
def start():
    global P, ctx, desk, disp
    P = subprocess.Popen(["soffice", "--headless", "--norestore", "--nologo", f"-env:UserInstallation=file://{W}/prof", f"--accept=pipe,name={ID};urp;"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "HOME": W, "SAL_USE_VCLPLUGIN": "svp"})
    lc = uno.getComponentContext(); r = lc.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lc)
    for _ in range(300):
        try: ctx = r.resolve(f"uno:pipe,name={ID};urp;StarOffice.ComponentContext"); break
        except Exception: time.sleep(.1)
    desk = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx); disp = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.DispatchHelper", ctx)
def rng(R, mw=4, mh=6): a, b = R.randrange(NC), R.randrange(NR); return a, b, min(NC - 1, a + R.randrange(mw)), min(NR - 1, b + R.randrange(mh))
def nm(c, r): return chr(65 + c) + str(r + 1)
def state(d):
    s = {}
    for sh in d.Sheets:
        r = sh.getCellRangeByPosition(0, 0, NC + 8, NR + 16); f = r.getFormulaArray(); v = r.getDataArray(); n = sh.Name; s[n] = {}
        for y, row in enumerate(f):
            for x, t in enumerate(row):
                w = v[y][x]; c = None
                if t != "" or w != "": s[n][nm(x, y)] = (t, round(w, 9) if isinstance(w, float) else w)
        s[n]["visible"] = sh.getCellRangeByPosition(0, 0, NC + 8, NR + 16).queryVisibleCells().RangeAddressesAsString
        s[n]["notes"] = tuple(sorted((nm(a.Position.Column, a.Position.Row), a.String) for a in sh.Annotations)) if sh.Annotations.Count else ()
    s["names"] = tuple(sorted((x, d.NamedRanges.getByName(x).Content) for x in d.NamedRanges.ElementNames)); return s
def values(s): return {k: ({c: (t[1] if c[0].isupper() and isinstance(t, tuple) and len(t) == 2 and c[-1].isdigit() else None) for c, t in v.items()} if isinstance(v, dict) else None) for k, v in s.items()}
def dif(a, b):
    o = []
    for k in set(a) | set(b):
        x, y = a.get(k), b.get(k)
        if isinstance(x, dict) and isinstance(y, dict): o += [(k, c, x.get(c), y.get(c)) for c in sorted(set(x) | set(y)) if x.get(c) != y.get(c)]
        elif x != y: o.append((k, x, y))
    return o
FN = ["=SUM({r})", "=SUM({r})", "=AVERAGE({r})", "={c}*2", "={c}+{c}", "=COUNT({r})", "=MAX({r})", "=IF({c}>5;{c};{d})", "=VLOOKUP({c};{r2};2;0)", "=SUMIF({r};\">3\")", "=COUNTIF({r};{c})", "={a}&\"x\"", "=SUBTOTAL(9;{r})", "=SUBTOTAL(109;{r})", "=INDEX({r};1;1)", "=ROW()*{c}", "=SUMPRODUCT({r};{r})", "=OFFSET({c};1;0)", "=INDIRECT(\"{c}\")", "=IFERROR({c}/{d};0)", "=myname", "=SUM(myname)", "=MATCH({c};{r1};0)", "=LARGE({r};1)", "=Sb.{c}", "=SUM(Sb.{r})", "=XLOOKUP({c};{r1};{r1b})", "=SUM(FILTER({r1};{r1}>2;0))", "=TEXTJOIN(\",\";1;{r})", "=SUMIFS({r1};{r1b};\">1\")", "=AGGREGATE(9;5;{r})", "=UNIQUE({r1})", "=SORT({r1})", "=LET(q;{c};q+1)", "=CHOOSECOLS({r};1)", "=VSTACK({r1};{r1b})"]
def formula(R):
    a, b, c, d = rng(R); x, y0 = R.randrange(NC - 1), R.randrange(NR - 3); y1 = y0 + R.randrange(1, 6); D = lambda s: s if R.random() < .75 else "$" + s[0] + "$" + s[1:]
    cell = lambda: D(nm(R.randrange(NC), R.randrange(NR))); return R.choice(FN).replace("{r}", D(nm(a, b)) + ":" + D(nm(c, d))).replace("{r1}", f"{nm(x, y0)}:{nm(x, y1)}").replace("{r1b}", f"{nm(x + 1, y0)}:{nm(x + 1, y1)}").replace("{r2}", f"{nm(x, y0)}:{nm(x + 1, y1)}").replace("{c}", cell()).replace("{d}", cell()).replace("{a}", cell())
def val(R): k = R.random(); return R.choice([1, 2, 3, 5, 8, 13, 7.5, -4]) if k < .6 else R.choice(["a", "b", "Total", "x y", "Ann", "'5"]) if k < .8 else formula(R)
def put(c, v): c.Value = v if isinstance(v, (int, float)) else 0; isinstance(v, str) and setattr(c, "Formula" if 0 else "FormulaLocal" if v[0] == "=" else "Formula", v)

start(); R = random.Random(SEED); d = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, pv(Hidden=True)); sh = d.Sheets.getByIndex(0); T = time.time(); n = 0; ex = {}; G = {}; fr = d.CurrentController.Frame; ctl = d.CurrentController
FS = ["=SUM({r})", "=COUNT({r})", "=SUBTOTAL(9;{r})", "=AVERAGE({r})", "=MAX({r})", "=SUMPRODUCT({r};{r})", "=COUNTIF({r};\">3\")", "=SUMIF({r};\">3\")"]
while time.time() - T < SECS:
    n += 1; sh.getCellRangeByPosition(0, 0, 25, 60).clearContents(1023); data = tuple(tuple(float(R.randrange(1, 9)) if R.random() < .8 else "" for _ in range(6)) for _ in range(12)); sh.getCellRangeByPosition(0, 0, 5, 11).setDataArray(data)
    r = (lambda a, b: (a, b, min(5, a + R.randrange(4)), min(11, b + R.randrange(6))))(R.randrange(6), R.randrange(12)); f = R.choice(FS).replace("{r}", nm(*r[:2]) + ":" + nm(*r[2:])); pos = R.choice([(8, 0), (8, 5), (8, 20)]); sh.getCellByPosition(*pos).FormulaLocal = f; v0 = sh.getCellByPosition(*pos).Value
    q = (lambda a, b: (a, b, min(6, a + R.randrange(4)), min(12, b + R.randrange(5))))(R.randrange(7), R.randrange(13)); a = CellRangeAddress(0, *q); op = R.choice(["del up", "del left", "ins down", "ins right", "ui up", "ui left"])
    if op == "del up": sh.removeRange(a, UP)
    elif op == "del left": sh.removeRange(a, LEFT)
    elif op == "ins down": sh.insertCells(a, DOWN)
    elif op == "ins right": sh.insertCells(a, RIGHT)
    else: ctl.select(sh.getCellRangeByPosition(*q)); disp.executeDispatch(fr, ".uno:DeleteCell", "", 0, pv(Flags="U" if op == "ui up" else "L"))
    def look(): return [(nm(x, y), c, v) for y, (row, vr) in enumerate(zip(sh.getCellRangeByPosition(6, 0, 15, 40).getFormulaArray(), sh.getCellRangeByPosition(6, 0, 15, 40).getDataArray())) for x0, (c, v) in enumerate(zip(row, vr)) for x in [x0 + 6] if str(c).startswith("=")]
    b = look(); d.calculateAll(); c = look()
    left = op in ("del left", "ui left"); up = op in ("del up", "ui up"); inter = lambda p, z: p[0] <= z[2] and z[0] <= p[2] and p[1] <= z[3] and z[1] <= p[3]
    covers = (q[1] <= r[1] and q[3] >= r[3]) if left else (q[0] <= r[0] and q[2] >= r[2]); shift = (q[2] + 1, q[1], 999, q[3]) if left else (q[0], q[3] + 1, q[2], 999)
    pred = (left or up) and not (left and q[1] <= pos[1] <= q[3]) and inter(q, r) and not covers and not inter(shift, r); differs = b != c; key = ("rule says stale" if pred else "rule says right", "shown value is wrong" if differs else ("shown value is right" if not pred else "right by luck" if abs((c[0][2] if c else 0) - v0) < 1e-9 else "RULE BROKEN")); G[key] = G.get(key, 0) + 1
    if b != c: k = (op,); ex.setdefault(k, []).append((data, pos, f, nm(*q[:2]) + ":" + nm(*q[2:]), b, c))
print("rounds", n, "\n", *[f"  {k[0]}, {k[1]}: {v}\n" for k, v in sorted(G.items())], {k: len(v) for k, v in ex.items()})
for k, v in ex.items():
    for e in sorted(v, key=lambda e: sum(x != "" for row in e[0] for x in row))[:4]: print(k, "formula", e[2], "at", nm(*e[1]), "| cells", e[3], "| shown", e[4], "| right", e[5])
P.terminate()