# Tries every order of up to 4 clicks (3 for 3 pages) and checks the rule "the picture of each box is the value of the field".
# Ubuntu 26.04: apt install gir1.2-poppler-0.18 python3-gi python3-pikepdf
# With another poppler: LD_LIBRARY_PATH=/path/to/build:/path/to/build/glib python3 all-clicks.py
import itertools, tempfile, gi
gi.require_version("Poppler", "0.18"); from gi.repository import Poppler
import pikepdf
from pikepdf import Dictionary as D, Array as A, Name as N, String as S
T = tempfile.mkdtemp()
def ap(pdf, txt, w, h, on=True): return pdf.make_stream((f"q 0.5 w 0 0 {w} {h} re S Q " + (f"BT /ZaDb 12 Tf 3 3 Td ({txt}) Tj ET" if txt else "")).encode(), Type=N.XObject, Subtype=N.Form, BBox=A([0, 0, w, h]), Resources=D(Font=D(ZaDb=pdf.zd)))
def ff(doc): return [(pg, m.field) for pg in range(doc.get_n_pages()) for m in sorted(doc.get_page(pg).get_form_field_mapping(), key=lambda m: -m.area.y1)]
def mk(path, ons, s, radio=False, off_ap=True, flags=0):
    pdf = pikepdf.new(); P = pdf.add_blank_page(page_size=(300, 200)); pdf.zd = pdf.make_indirect(D(Type=N.Font, Subtype=N.Type1, BaseFont=N.ZapfDingbats)); par = pdf.make_indirect(D(FT=N.Btn, T=S("f0"), Ff=(1 << 15) | flags if radio else 0)); ks = []
    for i, on in enumerate(ons):
        a = D({"/" + on: ap(pdf, "4", 16, 16)}); 
        if off_ap: a["/Off"] = ap(pdf, "", 16, 16)
        ks.append(pdf.make_indirect(D(Type=N.Annot, Subtype=N.Widget, F=4, P=P.obj, Parent=par, Rect=A([50, 150 - 30 * i, 66, 166 - 30 * i]), AS=N("/" + on) if on == s else N.Off, AP=D(N=a))))
    P.obj.Annots = A(ks); par.V = N("/" + s); par.Kids = A(ks); pdf.Root.AcroForm = D(Fields=A([par]), DR=D(Font=D(ZaDb=pdf.zd)), DA=S("/ZaDb 0 Tf 0 g")); pdf.save(path)
print("poppler", Poppler.get_version())
for name, ons in (("1 page, Yes/No", ["Yes", "No"]), ("2 pages, tick", ["A", "A"]), ("2 pages, Yes/No", ["Yes", "No"] * 2), ("3 pages, Yes/No", ["Yes", "No"] * 3)):
    bad = tot = 0; first = None
    for k in range(1, 5 if len(ons) < 5 else 4):
        for seq in itertools.product(range(len(ons)), repeat=k):
            mk(T + "/a.pdf", ons, "Off"); doc = Poppler.Document.new_from_file("file://" + T + "/a.pdf", None); fs = [x[1] for x in ff(doc)]
            for i in seq: fs[i].button_set_state(not fs[i].button_get_state())
            doc.save("file://" + T + "/b.pdf"); q = pikepdf.open(T + "/b.pdf"); fl = q.Root.AcroForm.Fields[0]; v = str(fl.V); tot += 1
            if any(str(x.AS) != ("/" + on if "/" + on == v else "/Off") for x, on in zip(fl.Kids, ons)): bad += 1; first = first or (seq, v, [str(x.AS) for x in fl.Kids])
    print(f"{name}: {bad} of {tot} wrong", first)
