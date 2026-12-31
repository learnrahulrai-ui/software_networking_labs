import pikepdf, subprocess, os, sys, hashlib
from pikepdf import Dictionary as D, Array as A, Name as N, String as S
from reportlab.pdfgen import canvas
W = "/tmp/pdf-joining"; os.makedirs(W, exist_ok=True)
def base(name, texts):
    p = f"{W}/{name}.pdf"; c = canvas.Canvas(p, pagesize=(300, 200)); [(c.setFont("Helvetica", 14), c.drawString(20, 170, t), c.showPage()) for t in texts]; c.save(); return p
def layer(name, texts, off=True, asp=False):
    p = base(name, texts); q = pikepdf.open(p, allow_overwriting_input=True); o = q.make_indirect(D(Type=N.OCG, Name=S("Answers"))); hv = q.make_indirect(D(Type=N.Font, Subtype=N.Type1, BaseFont=N.Helvetica))
    for pg in q.pages:
        pg.Resources.Properties = D(L1=o); pg.Resources.Font["/HX"] = hv; pg.contents_add(b"/OC /L1 BDC BT /HX 20 Tf 20 100 Td (HIDDEN ANSWER 42) Tj ET EMC")
    q.Root.OCProperties = D(OCGs=A([o]), D=D(Order=A([o]), OFF=A([o]) if off else A([]), ON=A([]))); q.save(p); return p
def form(name, texts, val, need=False, ap=True):
    p = base(name, texts); q = pikepdf.open(p, allow_overwriting_input=True); hv = q.make_indirect(D(Type=N.Font, Subtype=N.Type1, BaseFont=N.Helvetica, Encoding=N.WinAnsiEncoding)); f = D(Type=N.Annot, Subtype=N.Widget, FT=N.Tx, T=S("name"), V=S(val), DA=S("/Helv 12 Tf 0 g"), F=4, P=q.pages[0].obj, Rect=A([20, 100, 200, 120]))
    if ap: f.AP = D(N=q.make_stream(f"/Tx BMC BT /Helv 12 Tf 2 5 Td ({val}) Tj ET EMC".encode(), Type=N.XObject, Subtype=N.Form, BBox=A([0, 0, 180, 20]), Resources=D(Font=D(Helv=hv))))
    f = q.make_indirect(f); q.pages[0].obj.Annots = A([f]); q.Root.AcroForm = D(Fields=A([f]), DR=D(Font=D(Helv=hv)), DA=S("/Helv 12 Tf 0 g")); 
    if need: q.Root.AcroForm.NeedAppearances = True
    q.save(p); return p
def link(name, n):
    p = base(name, [f"{name} contents"] + [f"{name} chapter {i}" for i in range(1, n)]); q = pikepdf.open(p, allow_overwriting_input=True); q.Root.Names = D(Dests=D(Names=A([S("ch1"), A([q.pages[n - 1].obj, N.Fit])]))); a = q.make_indirect(D(Type=N.Annot, Subtype=N.Link, Rect=A([20, 100, 200, 120]), Border=A([0, 0, 1]), A=D(S=N.GoTo, D=S("ch1")))); q.pages[0].obj.Annots = A([a]); q.save(p); return p
def txt(p, prog): 
    r = subprocess.run(["pdftotext", "-layout", p, "-"] if prog == "poppler" else ["mutool", "draw", "-q", "-F", "txt", p], capture_output=True, text=True); return [" ".join(x.split()) for x in r.stdout.split("\f")]
T = {"pdfunite": lambda o, *i: ["pdfunite", *i, o], "qpdf": lambda o, *i: ["qpdf", "--empty", "--pages", *i, "--", o], "mutool": lambda o, *i: ["mutool", "merge", "-o", o, *i], "gs": lambda o, *i: ["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite", f"-sOutputFile={o}", *i]}
plain = base("plain", ["plain page"]); H = layer("hid", ["quiz"]); H2 = layer("hid2", ["quiz two"]); V = layer("vis", ["open quiz"], False); F1, F2 = form("fa", ["form A"], "Anna"), form("fb", ["form B"], "Bob"); G1, G2 = form("ga", ["form GA"], "Anna", True, False), form("gb", ["form GB"], "Bob", True, False); L1, L2 = link("one", 3), link("two", 4)
for case, fs in {"plain+hidden": [plain, H], "hidden+plain": [H, plain], "hidden+hidden2": [H, H2], "visible+hidden": [V, H], "hidden+visible": [H, V], "forms": [F1, F2], "forms need": [G1, G2], "links": [L1, L2]}.items():
    want = {p: sum((txt(f, p)[:-1] if len(txt(f, p)) > 1 else txt(f, p) for f in fs), []) for p in ("poppler", "mupdf")}
    for t, cmd in T.items():
        o = f"{W}/o-{t}-{case.replace(' ', '_')}.pdf"; r = subprocess.run(cmd(o, *fs), capture_output=True, text=True)
        if not os.path.exists(o): print(case, t, "FAILED", r.stderr[:150]); continue
        got = {p: [x for x in txt(o, p)] for p in want}; res = []
        for p in want:
            g = got[p][:len(want[p])]; 
            if g != want[p]: res.append((p, "want", want[p], "got", g))
        if case == "links":
            import gi; gi.require_version("Poppler", "0.18"); from gi.repository import Poppler
            d = Poppler.Document.new_from_file("file://" + o, None); l = []
            for i in range(d.get_n_pages()):
                for m in d.get_page(i).get_link_mapping():
                    a = m.action; dd = a.any and a.goto_dest.dest; 
                    if dd and dd.named_dest: dd = d.find_dest(dd.named_dest)
                    l.append((i + 1, dd.page_num if dd else None))
            res.append(("links", l, "want [(1, 3), (4, 7)]"))
        print(f"{case:16} {t:9}", "same" if not res else res)
