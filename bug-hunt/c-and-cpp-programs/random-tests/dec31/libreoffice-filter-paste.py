#!/usr/bin/env python3
# A price list, filtered to 1 kind of goods. One number is pasted on the visible prices with Paste Special and an operation.
# Shows what happens to the prices that the filter hides. Needs LibreOffice Calc and python3-uno. usage: python3 filter-paste.py
import os, subprocess, tempfile, time, uno
from com.sun.star.beans import PropertyValue
from com.sun.star.table import CellRangeAddress
from com.sun.star.sheet import TableFilterField
from com.sun.star.sheet.FilterOperator import EQUAL

pv = lambda **k: tuple(PropertyValue(a, 0, b, 0) for a, b in k.items())
home = tempfile.mkdtemp(); pipe = f"paste{os.getpid()}"
P = subprocess.Popen(["soffice", "--headless", "--norestore", "--nologo", f"-env:UserInstallation=file://{home}/p", f"--accept=pipe,name={pipe};urp;"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
lc = uno.getComponentContext(); res = lc.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lc)
for _ in range(400):
    try: ctx = res.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext"); break
    except Exception: time.sleep(.1)
make = lambda n: ctx.ServiceManager.createInstanceWithContext(n, ctx); desk, disp = make("com.sun.star.frame.Desktop"), make("com.sun.star.frame.DispatchHelper")
acc = make("com.sun.star.configuration.ConfigurationProvider").createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", pv(nodepath="/org.openoffice.Setup/Product"))
print("LibreOffice", acc.ooSetupVersionAboutBox if hasattr(acc, "ooSetupVersionAboutBox") else acc.ooSetupVersion)
cfg = make("com.sun.star.configuration.ConfigurationProvider").createInstanceWithArguments("com.sun.star.configuration.ConfigurationUpdateAccess", pv(nodepath="/org.openoffice.Office.Calc/Input"))
cfg.ReplaceCellsWarning = False; cfg.commitChanges()                    # says yes to "the cells already hold data", which only a plain paste asks
GOODS = [("apple", "fruit", 10), ("pear", "fruit", 20), ("milk", "dairy", 30), ("plum", "fruit", 40), ("fig", "fruit", 50), ("butter", "dairy", 60)]

def run(operation, filtered, undo=False):
    d = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, pv(Hidden=True)); sh = d.Sheets.getByIndex(0); fr = d.CurrentController.Frame
    go = lambda cmd, **k: disp.executeDispatch(fr, ".uno:" + cmd, "", 0, pv(**k)); sel = lambda r: d.CurrentController.select(sh.getCellRangeByName(r))
    for x, t in enumerate(("goods", "kind", "price")): sh.getCellByPosition(x, 0).String = t
    for y, (a, b, c) in enumerate(GOODS, 1): sh.getCellByPosition(0, y).String = a; sh.getCellByPosition(1, y).String = b; sh.getCellByPosition(2, y).Value = c
    sh.getCellRangeByName("F1").Value = 2
    if filtered:                                                       # the same as the AutoFilter arrow on "kind", with only "fruit" ticked
        d.DatabaseRanges.addNewByName("list", CellRangeAddress(0, 0, 0, 2, len(GOODS))); db = d.DatabaseRanges.getByName("list"); db.AutoFilter = True
        f = db.getFilterDescriptor(); f.ContainsHeader = True; t = TableFilterField(); t.Field = 1; t.Operator = EQUAL; t.StringValue = "fruit"; f.setFilterFields((t,)); db.refresh()
    sel("F1"); go("Copy"); sel("C2:C7")
    go("InsertContents", Flags="V", FormulaCommand=operation, SkipEmptyCells=False, Transpose=False, AsLink=False, MoveMode=4)
    if undo: go("Undo")
    r = [int(v) if v == int(v) else round(v, 3) for v in (sh.getCellByPosition(2, y).Value for y in range(1, len(GOODS) + 1))]; d.close(True); return r

print("goods:        ", [g[0] for g in GOODS], " milk and butter are hidden by the filter. The pasted number is 2.")
print("before:       ", [g[2] for g in GOODS])
for n, name in enumerate(("none", "add", "subtract", "multiply", "divide")):
    a, b = run(n, True), run(n, False); print(f"{name:9} filter:   ", a, "  <-- hidden prices changed" if (a[2], a[5]) != (30, 60) else ""); print(f"{'':9} no filter:", b)
print("multiply, then Undo:", run(3, True, True)); P.terminate()
