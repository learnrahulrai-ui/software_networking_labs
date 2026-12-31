"""Makes a 2 page form: the same question on the copy for you and on the copy for the office. usage: form.py out.pdf yesno|tick"""
import sys, pikepdf
from reportlab.pdfgen import canvas
from pikepdf import Dictionary as D, Array as A, Name as N, String as S
out = sys.argv[1]; BOX = {"yesno": [(48, "Yes", "Yes"), (128, "No", "No")], "tick": [(48, "Agree", "I agree to the extra insurance")]}[sys.argv[2]]; t = out + ".tmp"; c = canvas.Canvas(t, pagesize=(420, 300))
for who in ("Copy 1, for you", "Copy 2, for the office"):
    c.setFont("Helvetica-Bold", 16); c.drawString(40, 250, "Moving in: extra insurance"); c.setFont("Helvetica", 12); c.drawString(40, 225, who); c.drawString(40, 180, "I want the extra insurance for 40 euros a month:"); [c.drawString(x + 22, 142, label) for x, on, label in BOX]; c.showPage()
c.save(); pdf = pikepdf.open(t); zd = pdf.make_indirect(D(Type=N.Font, Subtype=N.Type1, BaseFont=N.ZapfDingbats))
def ap(txt): return pdf.make_stream(("q 0.8 w 0.4 0.4 15 15 re S Q " + (f"BT /ZaDb 14 Tf 2 3 Td ({txt}) Tj ET" if txt else "")).encode(), Type=N.XObject, Subtype=N.Form, BBox=A([0, 0, 16, 16]), Resources=D(Font=D(ZaDb=zd)))
f = pdf.make_indirect(D(FT=N.Btn, T=S("insurance"), V=N.Off)); kids = []
for p in pdf.pages:
    k = [pdf.make_indirect(D(Type=N.Annot, Subtype=N.Widget, F=4, P=p.obj, Parent=f, Rect=A([x, 138, x + 16, 154]), AS=N.Off, MK=D(CA=S("4"), BC=A([0])), AP=D(N=D({"/" + on: ap("4"), "/Off": ap("")})))) for x, on, label in BOX]; p.obj.Annots = A(k); kids += k
f.Kids = A(kids); pdf.Root.AcroForm = D(Fields=A([f]), DR=D(Font=D(ZaDb=zd)), DA=S("/ZaDb 0 Tf 0 g")); pdf.save(out); __import__("os").remove(t)
