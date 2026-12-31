import sys, itertools, json; MODE = sys.argv[1]; PART = int(sys.argv[2]); sys.argv = ["x", "1", "1"]; src = open("writer-reject-all.py").read().split("if __name__")[0]; exec(src); start()
def mk(rec): 
    d = new(); t = d.Text; c = t.createTextCursor()
    for i, x in enumerate(("One one.", "Two two.", "Three three.", "Four four.")):
        t.insertString(c, x, False); i < 3 and t.insertControlCharacter(c, 0, False)
    d.RecordChanges = rec; return d
def do(d, op):
    k, i = op; ps = paras(d); vc = d.CurrentController.ViewCursor
    if i >= len(ps): return
    p = ps[i]; vc.gotoRange(p.getStart(), False)
    if k in ("MoveUp", "MoveDown"): go(d, k)
    if k == "del word": vc.goRight(3, True); go(d, "Delete")
    if k == "type": vc.goRight(3, False); go(d, "InsertText", Text="NEW")
    if k == "enter": vc.goRight(3, False); go(d, "InsertPara")
    if k == "join": go(d, "SwBackspace")
    if k == "del para": vc.gotoEndOfLine(True); vc.goRight(1, True); go(d, "Delete")
    if k == "cut para to end": vc.gotoEndOfLine(True); vc.goRight(1, True); go(d, "Cut"); vc.gotoEnd(False); go(d, "Paste")
    if k == "cut para to start": vc.gotoEndOfLine(True); vc.goRight(1, True); go(d, "Cut"); vc.gotoStart(False); go(d, "Paste")
    if k == "delete to next": vc.goRight(4, False); vc.goRight(8, True); go(d, "Delete")
K = ["MoveUp", "MoveDown", "del word", "type", "enter", "join", "del para", "cut para to end", "cut para to start", "delete to next"]; O = [(k, i) for k in K for i in range(4)]
seqs = [(o,) for o in O] if PART == 0 else [s for n, s in enumerate(itertools.product(O, O)) if n % 6 == PART - 1]; T0 = time.time(); n = 0
F = {"odt": "writer8", "docx": "MS Word 2007 XML"}
for s in seqs:
    if time.time() - T0 > 75: break
    n += 1; print("TRY", s, flush=True) if MODE == "none" else None; d = mk(True); a = text(d); [do(d, o) for o in s]
    if MODE in F: u = f"file://{W}/a.{MODE}"; d.storeToURL(u, pv(FilterName=F[MODE])); d.close(True); d = desk.loadComponentFromURL(u, "_blank", 0, pv(Hidden=True))
    if MODE == "accept": e = mk(False); [do(e, o) for o in s]; a = text(e); e.close(True)
    go(d, "AcceptAllTrackedChanges" if MODE == "accept" else "RejectAllTrackedChanges"); b = text(d); d.close(True)
    if a != b: print(MODE, s, "->", b, "" if MODE != "accept" else f"right: {a}")
print("tried", n, "of", len(seqs)); P.terminate()
