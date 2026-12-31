# LibreOffice Calc: delete a cell inside the range of a sum. usage: python3 sum.py        needs libreoffice-calc and python3-uno
import os, subprocess, tempfile, time, uno
from com.sun.star.beans import PropertyValue
W = tempfile.mkdtemp(); ID = f"sum{os.getpid()}"; pv = lambda **k: tuple(PropertyValue(a, 0, b, 0) for a, b in k.items())
P = subprocess.Popen(["soffice", "--headless", "--norestore", f"-env:UserInstallation=file://{W}/profile", f"--accept=pipe,name={ID};urp;"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "HOME": W})
lc = uno.getComponentContext(); r = lc.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lc)
for _ in range(300):
    try: ctx = r.resolve(f"uno:pipe,name={ID};urp;StarOffice.ComponentContext"); break
    except Exception: time.sleep(.1)
new = lambda n: ctx.ServiceManager.createInstanceWithContext(n, ctx); desk = new("com.sun.star.frame.Desktop"); disp = new("com.sun.star.frame.DispatchHelper")
cfg = new("com.sun.star.configuration.ConfigurationProvider").createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", pv(nodepath="/org.openoffice.Setup/Product")); print("LibreOffice", cfg.ooSetupVersionAboutBox)
def case(title, rows, at, formula, cell, way):
    d = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, pv(Hidden=True)); s = d.Sheets.getByIndex(0); f = d.CurrentController.Frame; c = s.getCellRangeByName(at)
    for y, row in enumerate(rows):
        for x, v in enumerate(row): s.getCellByPosition(x, y).Value = v
    c.Formula = formula; a = c.Value; go = lambda n, **k: disp.executeDispatch(f, ".uno:" + n, "", 0, pv(**k))
    d.CurrentController.select(s.getCellRangeByName(cell)); go("DeleteCell", Flags=way[0].upper()); b = c.Value; go("Calculate"); f9 = c.Value
    d.storeToURL(f"file://{W}/x.csv", pv(FilterName="Text - txt - csv (StarCalc)")); csv = [l for l in open(W + "/x.csv").read().split("\n") if str(int(b)) in l.split(",")]
    d.calculateAll(); print(f"{title}\n   {formula} in {at}: {a:g}. Delete {cell}, shift {way}: {b:g}. F9: {f9:g}. In a CSV file: {'the same' if csv else 'other'}. Right (Ctrl+Shift+F9): {c.Value:g}", "" if b == c.Value else "  <-- wrong until then"); d.close(True)
col = [[i * 10, i] for i in range(1, 7)]; tab = [[100 * y + x for x in range(1, 7)] for y in range(1, 5)]
case("a list with its total below", col, "A8", "=SUM(A1:A6)", "A3", "left")
case("the same list, other direction", col, "A8", "=SUM(A1:A6)", "A3", "up")
case("a row with its total at the end", tab, "G1", "=SUM(A1:F1)", "C1", "up")
case("the same row, other direction", tab, "G1", "=SUM(A1:F1)", "C1", "left")
case("a block, 2 cells", col, "D1", "=SUM(A1:B6)", "B5:B6", "up")
case("average", col, "A8", "=AVERAGE(A1:A6)", "A3", "left")
case("whole row deleted", col, "D1", "=SUM(A1:A6)", "A3:AMJ3", "up")
P.terminate()
