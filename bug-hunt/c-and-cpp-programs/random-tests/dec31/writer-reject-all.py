import os, sys, random, subprocess, time, uno, collections, shutil
from com.sun.star.beans import PropertyValue
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); ID = f"wr{os.getpid()}"; W = f"/tmp/{ID}"; os.makedirs(W, exist_ok=True); C = collections.Counter()
def pv(**k): return tuple(PropertyValue(a, 0, b, 0) for a, b in k.items())
def start():
    global P, ctx, desk, disp
    P = subprocess.Popen(["soffice", "--headless", "--norestore", "--nologo", f"-env:UserInstallation=file://{W}/prof", f"--accept=pipe,name={ID};urp;"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "HOME": W, "SAL_USE_VCLPLUGIN": "svp"})
    lc = uno.getComponentContext(); r = lc.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lc)
    for _ in range(300):
        try: ctx = r.resolve(f"uno:pipe,name={ID};urp;StarOffice.ComponentContext"); break
        except Exception: time.sleep(.1)
    m = lambda n: ctx.ServiceManager.createInstanceWithContext(n, ctx); desk, disp = m("com.sun.star.frame.Desktop"), m("com.sun.star.frame.DispatchHelper")
def text(d):
    o = []
    def walk(x, pre):
        e = x.createEnumeration()
        while e.hasMoreElements():
            p = e.nextElement()
            if p.supportsService("com.sun.star.text.TextTable"):
                o.append(pre + "TABLE " + ",".join(p.CellNames))
                for n in p.CellNames: walk(p.getCellByName(n), pre + n + ":")
            else: o.append(pre + p.String)
    walk(d.Text, ""); fn = d.Footnotes; [o.append("FN:" + fn.getByIndex(i).String) for i in range(fn.Count)]; return o
WORDS = "alpha beta gamma delta one two three four red blue Mr. X, 42".split()
def build(R, d):
    t = d.Text; c = t.createTextCursor(); n = R.randrange(3, 8); tb = R.random() < .5
    for i in range(n):
        t.insertString(c, " ".join(R.choice(WORDS) for _ in range(R.randrange(0 if i else 1, 7))), False)
        if i < n - 1: t.insertControlCharacter(c, 0, False)
    if tb:
        T = d.createInstance("com.sun.star.text.TextTable"); T.initialize(R.randrange(2, 4), R.randrange(2, 4)); pc = t.createTextCursor(); pc.gotoStart(False)
        for _ in range(R.randrange(1, n)): pc.gotoNextParagraph(False)
        t.insertTextContent(pc, T, False)
        for k in T.CellNames: T.getCellByName(k).String = k.lower() + R.choice(["", " x", " y z"])
def go(d, cmd, **k): disp.executeDispatch(d.CurrentController.Frame, ".uno:" + cmd, "", 0, pv(**k))
def paras(d): return [p for p in d.Text if not p.supportsService("com.sun.star.text.TextTable")]
def edit(R, d, log):
    vc = d.CurrentController.ViewCursor; ps = paras(d); tabs = [d.TextTables.getByIndex(i) for i in range(d.TextTables.Count)]; k = R.random(); intab = tabs and R.random() < .35
    if intab: T = R.choice(tabs); cell = R.choice(T.CellNames); txt = T.getCellByName(cell); where = T.Name + "." + cell
    else: i = R.randrange(len(ps)); txt = ps[i]; where = f"p{i}"
    tc = txt.getText().createTextCursorByRange(txt.getStart()) if not intab else txt.createTextCursor(); L = len(txt.String); o = R.randrange(L + 1); tc.gotoStart(False) if intab else None; tc.goRight(o, False); vc.gotoRange(tc, False)
    if k < .22: s = R.choice(["NEW", "a", " word ", "9"]); go(d, "InsertText", Text=s); log.append(("type", where, o, s))
    elif k < .45: n = R.choice([1, 2, 5, 12, 30]); vc.goRight(n, True); go(d, R.choice(["Delete", "SwBackspace"])); log.append(("delete", where, o, n))
    elif k < .53: go(d, "InsertPara"); log.append(("enter", where, o))
    elif k < .57: go(d, "SwBackspace"); log.append(("backspace", where, o))
    elif k < .60: go(d, "Delete"); log.append(("del key", where, o))
    elif k < .66: n = R.choice([3, 10, 25]); vc.goRight(n, True); s = R.choice(["REPL", "x"]); go(d, "InsertText", Text=s); log.append(("type over", where, o, n, s))
    elif k < .71 and not intab: c = R.choice(["MoveUp", "MoveDown"]); go(d, c); log.append((c, where))
    elif k < .77: n = R.choice([3, 9, 20]); vc.goRight(n, True); go(d, "Cut"); ps2 = paras(d); j = R.randrange(len(ps2)); vc.gotoRange(ps2[j].getStart(), False); go(d, "Paste"); log.append(("cut, paste at", where, o, n, f"p{j}"))
    elif k < .84 and intab: c = R.choice(["InsertRowsAfter", "InsertRowsBefore", "DeleteRows", "InsertColumnsAfter", "DeleteColumns", "DeleteRows"]); go(d, c); log.append((c, where))
    elif k < .87 and intab: go(d, "DeleteTable"); log.append(("DeleteTable", where))
    elif k < .91: n = R.choice([4, 9]); vc.goRight(n, True); c = R.choice(["Bold", "Italic", "ChangeCaseToUpper"]); go(d, c); log.append((c, where, o, n))
    elif k < .94: go(d, "InsertFootnote"); go(d, "InsertText", Text="note"); log.append(("footnote", where, o))
    elif k < .97: c = R.choice(["DefaultBullet", "DefaultNumbering"]); go(d, c); log.append((c, where))
    else: go(d, "SelectAll"); go(d, "Delete"); log.append(("select all, delete",))
def new(): return desk.loadComponentFromURL("private:factory/swriter", "_blank", 0, pv(Hidden=True))
def one(seed, steps=None):
    R = random.Random(seed); d = new(); log = []; out = []
    try:
        build(R, d); go(d, "TrackChanges", TrackChanges=True) if 0 else setattr(d, "RecordChanges", True); a = text(d); n = R.randrange(1, 7) if steps is None else steps
        for _ in range(n): edit(R, d, log)
        fmt = R.choice([None, None, "odt", "docx"]); mode = "Reject" if fmt or R.random() < .99 else "Accept"
        if fmt:
            u = f"file://{W}/a.{fmt}"; d.storeToURL(u, pv(FilterName={"odt": "writer8", "docx": "MS Word 2007 XML"}[fmt])); d.close(True); d = desk.loadComponentFromURL(u, "_blank", 0, pv(Hidden=True))
        go(d, "RejectAllTrackedChanges"); b = text(d); left = d.Redlines.createEnumeration().hasMoreElements(); C[(fmt, "same" if a == b else "DIFF")] += 1
        if a != b or left: return (fmt, left, log, a, b)
    finally: d.close(True)
if __name__ == "__main__":
    start()
    if len(sys.argv) > 3: r = one(int(sys.argv[3])); print(r and "\n".join(map(str, r))); P.terminate(); sys.exit()
    T0 = time.time(); s = SEED; bad = []
    while time.time() - T0 < SECS:
        try: r = one(s)
        except Exception as e: C["EXC " + str(e)[:60]] += 1; r = None
        if r: bad.append((len(r[2]), s, r[0], r[2]))
        s += 1
    print(s - SEED, dict(C)); [print(x[1], x[2], x[3]) for x in sorted(bad, key=lambda z: z[0])[:14]]; P.terminate(); shutil.rmtree(W)
