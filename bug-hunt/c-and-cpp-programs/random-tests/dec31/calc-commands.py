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
def one(seed):
    R = random.Random(seed); d = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, pv(Hidden=True)); log = []; ctl = d.CurrentController
    try:
        while d.Sheets.Count < 2: d.Sheets.insertNewByName("Sb", d.Sheets.Count)
        d.Sheets.getByIndex(0).Name = "Sa"; d.Sheets.getByIndex(1).Name = "Sb"
        d.NamedRanges.addNewByName("myname", "$Sa.$A$2:$A$6", CellAddress(0, 0, 0), 0)
        for n in ("Sa", "Sb"):
            for _ in range(R.randrange(8, 40)): put(d.Sheets.getByName(n).getCellByPosition(R.randrange(NC), R.randrange(NR)), v := val(R))
        d.UndoManager.clear(); st = [state(d)]; fr = d.CurrentController.Frame
        def sel(sh, a, b, c, e): ctl.setActiveSheet(sh); ctl.select(sh.getCellRangeByPosition(a, b, c, e))
        def go(cmd, **k): disp.executeDispatch(fr, ".uno:" + cmd, "", 0, pv(**k))
        for i in range(R.randrange(3, 12)):
            sh = d.Sheets.getByName(R.choice([x for x in d.Sheets.ElementNames])); n = sh.Name; r = rng(R); a = CellRangeAddress(sh.RangeAddress.Sheet, *r); k = R.random(); t = f"{n}.{nm(*r[:2])}:{nm(*r[2:])}"; u0 = len(d.UndoManager.getAllUndoActionTitles())
            if k < .2: v = val(R); put(sh.getCellByPosition(*r[:2]), v); l = ("type", n + "." + nm(*r[:2]), v)
            elif k < .27: sel(sh, r[0], 0, r[0], 0) if 0 else sel(sh, 0, r[1], 0, r[3]); go("InsertRowsBefore"); l = ("insert rows", n, r[1] + 1, r[3] + 1)
            elif k < .34: sel(sh, 0, r[1], 0, r[3]); go("DeleteRows"); l = ("delete rows", n, r[1] + 1, r[3] + 1)
            elif k < .38: sel(sh, r[0], 0, r[0], 0); go(c := R.choice(["InsertColumnsBefore", "DeleteColumns"])); l = (c, n, r[0])
            elif k < .46: sel(sh, *r); go(c := R.choice(["Copy", "Copy", "Cut"])); q = rng(R); s2 = d.Sheets.getByName(R.choice(d.Sheets.ElementNames)); sel(s2, *q[:2], *(q[2:] if R.random() < .3 else q[:2])); go("Paste"); l = (c, t, "paste", s2.Name + "." + nm(*q[:2]) + ":" + nm(*q[2:]))
            elif k < .5: sel(sh, *r); go("Copy"); q = rng(R); sel(sh, *q[:2], *q[:2]); go("InsertContents", Flags=R.choice(["SVD", "F", "SVDF"]), FormulaCommand=0, SkipEmptyCells=R.random() < .3, Transpose=R.random() < .5, AsLink=False, MoveMode=R.choice([4, 4, 0, 1])); l = ("paste special", t, nm(*q[:2]))
            elif k < .56:
                x0, y0, x1, y1 = r; f = TableSortField(); f.Field = 0; f.IsAscending = R.random() < .5; sh.getCellRangeByPosition(*r).sort(pv(SortFields=uno.Any("[]com.sun.star.table.TableSortField", (f,)), ContainsHeader=R.random() < .2, IsSortColumns=R.random() < .2)); l = ("sort", t, f.IsAscending)
            elif k < .61: sh.getCellRangeByPosition(*r).fillAuto(uno.Enum("com.sun.star.sheet.FillDirection", R.choice(["TO_BOTTOM", "TO_RIGHT", "TO_TOP", "TO_LEFT"])), 1); l = ("fill", t)
            elif k < .66: sh.insertCells(a, R.choice([DOWN, RIGHT])); l = ("insert cells", t)
            elif k < .71: sh.removeRange(a, R.choice([UP, LEFT])); l = ("delete cells", t)
            elif k < .77: q = rng(R); s2 = d.Sheets.getByName(R.choice(d.Sheets.ElementNames)); sh.moveRange(CellAddress(s2.RangeAddress.Sheet, q[0], q[1]), a); l = ("move", t, s2.Name + "." + nm(*q[:2]))
            elif k < .8: sel(sh, *r); go("ClearContents" if R.random() < .5 else "Delete", Flags="A"); l = ("clear", t)
            elif k < .84: sel(sh, *r); go(R.choice(["HideRow", "ShowRow", "HideColumn", "ShowColumn"])); l = ("hide or show", t)
            elif k < .87: sel(sh, *r); go(c := R.choice(["MergeCells", "SplitCell"])); l = (c, t)
            elif k < .9 and d.Sheets.Count < 4: nn = f"Sheet{d.Sheets.Count + 1}"; d.Sheets.copyByName(n, nn, R.randrange(d.Sheets.Count + 1)); l = ("copy sheet", n, nn)
            elif k < .92 and d.Sheets.Count > 2: d.Sheets.removeByName(R.choice([x for x in d.Sheets.ElementNames if x[:5] == "Sheet"] or ["Sb"])); l = ("remove sheet",)
            elif k < .95:
                y = r[1]; f = sh.getCellRangeByPosition(0, y, NC - 1, NR + 4); fd = f.createFilterDescriptor(True); from com.sun.star.sheet import TableFilterField2; e = TableFilterField2(); e.Field = R.randrange(NC); e.IsNumeric = True; e.NumericValue = 3.0; e.Operator = 3; e.Connection = uno.Enum("com.sun.star.sheet.FilterConnection", "AND"); fd.setFilterFields2((e,)); fd.ContainsHeader = True; f.filter(fd); l = ("filter", n, y + 1, e.Field, "> 3")
            elif k < .97: d.NamedRanges.myname.Content if 0 else None; sh.Annotations.insertNew(CellAddress(a.Sheet, r[0], r[1]), f"note{i}"); l = ("note", nm(*r[:2]))
            else: sel(sh, *r); go("RemoveDuplicates") if 0 else go("Calculate"); l = ("calc",)
            un = len(d.UndoManager.getAllUndoActionTitles()) - u0; log.append(l + (f"undo+{un}",)); now = state(d); C["steps"] = C.get("steps", 0) + 1
            if "--norecalc" not in sys.argv:
                m = d.isModified(); d.calculateAll(); re = state(d); x = dif(values(now), values(re))
                if x: return "RECALC", l[0], log + [[(a, b, "formula", re[a].get(b, now[a].get(b)), "shown", c, "right", e) for a, b, c, e in x[:6]]]
        end = state(d); um = d.UndoManager; cnt = 0
        k = R.random()
        if k < .5:
            while um.isUndoPossible(): um.undo(); cnt += 1
            d.calculateAll(); x = dif(st[0], state(d))
            if x: return "UNDO", "", log + [x[:6]]
            while um.isRedoPossible(): um.redo()
            d.calculateAll(); x = dif(end, state(d))
            if x: return "REDO", "", log + [x[:6]]
        else:
            e, f = ("ods", "calc8") if k < .8 else ("xlsx", "Calc MS Excel 2007 XML"); p = f"file://{W}/x.{e}"; d.storeToURL(p, pv(FilterName=f)); d2 = desk.loadComponentFromURL(p, "_blank", 0, pv(Hidden=True)); d2.calculateAll(); x = dif(end if e == "ods" else values(end), state(d2) if e == "ods" else values(state(d2))); d2.close(True)
            if x: return "SAVE", e, log + [x[:6]]
        return "ok", "", log
    finally: d.close(True)
start()
if len(sys.argv) > 3 and sys.argv[3].isdigit():
    try: r = one(int(sys.argv[3])); print(*r[:2]); [print("  ", l) for l in r[2]]
    finally: P.terminate()
    sys.exit()
T = time.time(); n = 0; ex = {}
while time.time() - T < SECS:
    s = SEED + n; n += 1
    try: r, k, l = one(s)
    except Exception as e:
        r, k = "EXC", traceback.format_exc().strip().split("\n")[-1][:110]
        if P.poll() is not None or "Disposed" in k or "dispos" in k: k = "PROGRAM ENDED " + k[:40]; P.kill(); P.wait(); start()
    C[r] = C.get(r, 0) + 1
    if r != "ok": ex.setdefault((r, k), []).append(s)
print("rounds", n, C)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print(len(v), k, v[:6])
P.terminate()
