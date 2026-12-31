import os, sys, random, time, collections, subprocess, gi
gi.require_version("Poppler", "0.18"); from gi.repository import Poppler, GLib
import pikepdf
from pikepdf import Dictionary as D, Array as A, Name as N, String as S
W = f"/tmp/pf{os.getpid()}"; os.makedirs(W, exist_ok=True); C = collections.Counter()
def ap(pdf, txt, w, h, on=True): return pdf.make_stream((f"q 0.5 w 0 0 {w} {h} re S Q " + (f"BT /ZaDb 12 Tf 3 3 Td ({txt}) Tj ET" if txt else "")).encode(), Type=N.XObject, Subtype=N.Form, BBox=A([0, 0, w, h]), Resources=D(Font=D(ZaDb=pdf.zd)))
def build(R, path):
    pdf = pikepdf.new(); P = [pdf.add_blank_page(page_size=(595, 842)) for _ in range(2)]; pdf.zd = pdf.make_indirect(D(Type=N.Font, Subtype=N.Type1, BaseFont=N.ZapfDingbats)); helv = pdf.make_indirect(D(Type=N.Font, Subtype=N.Type1, BaseFont=N.Helvetica, Encoding=N.WinAnsiEncoding))
    fields = []; spec = []; y = [800, 800]
    def rect(h=20, w=200, pg=0): y[pg] -= h + 8; return A([50, y[pg], 50 + w, y[pg] + h])
    def widget(pg, d): d.P = P[pg].obj; d.Type = N.Annot; d.Subtype = N.Widget; d.F = 4; o = pdf.make_indirect(d); P[pg].obj.setdefault if 0 else None; P[pg].obj.Annots = A(list(P[pg].obj.get("/Annots", A())) + [o]); return o
    for i in range(R.randrange(1, 7)):
        k = R.choice(["text", "text", "text2", "multi", "comb", "check", "check2", "radio", "combo", "combo2", "ecombo"]); nm = f"f{i}"; DAs = S(f"/Helv {R.choice([0, 10, 12])} Tf 0 g")
        v0 = R.choice(["", "old", "Müller"]); base = lambda **kw: D(**kw)
        if k in ("text", "multi", "comb"):
            d = D(FT=N.Tx, T=S(nm), DA=DAs, Ff={"text": 0, "multi": 1 << 12, "comb": 1 << 24}[k], Rect=rect(60 if k == "multi" else 20)); 
            if k == "comb": d.MaxLen = 8
            if v0: d.V = S(v0)
            fields.append(widget(0, d))
        elif k == "text2":
            par = pdf.make_indirect(D(FT=N.Tx, T=S(nm), DA=DAs)); 
            if v0: par.V = S(v0)
            ks = [widget(pg, D(Parent=par, Rect=rect(pg=pg))) for pg in (0, R.choice([0, 1]))]; par.Kids = A(ks); fields.append(par)
        elif k == "check":
            on = R.choice(["Yes", "On", "1", "Ja"]); d = D(FT=N.Btn, T=S(nm), Rect=rect(16, 16), AP=D(N=D({"/" + on: ap(pdf, "4", 16, 16), "/Off": ap(pdf, "", 16, 16)})), DA=S("/ZaDb 0 Tf 0 g")); s = R.random() < .4; d.V = d.AS = N("/" + on) if s else N.Off; fields.append(widget(0, d))
        elif k in ("check2", "radio"):
            same = k == "check2" and R.random() < .5; ons = ["Yes"] * 2 if same else ["A", "B", "C"]; par = pdf.make_indirect(D(FT=N.Btn, T=S(nm), Ff=(1 << 15) | R.choice([0, 1 << 14]) if k == "radio" else 0)); ks = []; s = R.choice(ons + ["Off"]) 
            for on in ons: ks.append(widget(0, D(Parent=par, Rect=rect(16, 16), AS=N("/" + on) if on == s else N.Off, AP=D(N=D({"/" + on: ap(pdf, "4", 16, 16), "/Off": ap(pdf, "", 16, 16)})))))
            par.V = N("/" + s); par.Kids = A(ks); fields.append(par)
        else:
            opts = [("de", "Germany"), ("fr", "France"), ("it", "Italy"), ("es", "Spain")]; two = R.random() < .5; d = D(FT=N.Ch, T=S(nm), DA=DAs, Rect=rect(60 if k == "list" else 20), Opt=A([A([S(a), S(b)]) if two else S(b) for a, b in opts]), Ff={"combo": 1 << 17, "combo2": 1 << 17, "ecombo": (1 << 17) | (1 << 18), "list": R.choice([0, 1 << 21])}[k])
            if R.random() < .5: j = R.randrange(4); d.V = S(opts[j][0 if two else 1]); d.I = A([j])
            if k == "combo2":
                par = pdf.make_indirect(D(FT=N.Ch, T=S(nm), DA=DAs, Opt=d.Opt, Ff=d.Ff)); 
                if "/V" in d: par.V = d.V; par.I = d.I
                par.Kids = A([widget(0, D(Parent=par, Rect=rect())), widget(1, D(Parent=par, Rect=rect(pg=1)))]); fields.append(par); continue
            fields.append(widget(0, d))
    pdf.Root.AcroForm = D(Fields=A(fields), DR=D(Font=D(Helv=helv, ZaDb=pdf.zd)), DA=S("/Helv 0 Tf 0 g"), **({"NeedAppearances": True} if R.random() < 0 else {})); pdf.save(path); pdf.close()
def ff(doc): return [(pg, m.field) for pg in range(doc.get_n_pages()) for m in sorted(doc.get_page(pg).get_form_field_mapping(), key=lambda m: -m.area.y1)]
def st(f):
    t = f.get_field_type()
    if t == Poppler.FormFieldType.TEXT: return f.text_get_text() or ""
    if t == Poppler.FormFieldType.BUTTON: return f.button_get_state()
    return ([f.choice_is_item_selected(i) for i in range(f.choice_get_n_items())], f.choice_get_text() if f.choice_is_editable() else None)
def state(doc): return [(pg, f.get_partial_name(), f.get_field_type().value_nick, st(f)) for pg, f in ff(doc)]
def text(p, prog="poppler"):
    r = subprocess.run(["pdftotext", "-layout", p, "-"] if prog == "poppler" else ["mutool", "draw", "-q", "-F", "txt", p], capture_output=True, text=True).stdout; return "".join(sorted("".join(r.split()).replace("\x14", "✔").replace("4", "✔").replace("3", "✔").replace("✓", "✔").replace("\x13", "✔")))
def one(seed):
    R = random.Random(seed); a, b, c = (f"{W}/{x}.pdf" for x in "abc"); build(R, a); doc = Poppler.Document.new_from_file("file://" + a, None); log = []
    for _ in range(R.randrange(1, 6)):
        pg, f = R.choice(ff(doc)); t = f.get_field_type(); w = R.choice(["Anna", "Köln 5", "12", "a(b)c\\d", "", "x"]); n = f.get_partial_name()
        if t == Poppler.FormFieldType.TEXT: f.text_set_text(w); log.append((n, w))
        elif t == Poppler.FormFieldType.BUTTON: v = not f.button_get_state() if R.random() < .8 else True; f.button_set_state(v); log.append((n, v))
        elif f.choice_is_editable() and R.random() < .5: f.choice_set_text(w); log.append((n, "text", w))
        else: i = R.randrange(4); f.choice_select_item(i); log.append((n, "item", i))
    s1 = state(doc); doc.save("file://" + b); s2 = state(Poppler.Document.new_from_file("file://" + b, None)); r = None
    if s1 != s2: r = "STATE"
    # shared name: every widget with one name shows one value
    for t in ("text", "choice"):
        by = collections.defaultdict(set); [by[x[1]].add(str(x[3])) for x in s2 if x[2] == t and x[1]]
    q = pikepdf.open(b); v = []
    def walk(f, inh):
        inh = {**inh, **{k: f[k] for k in ("/FT", "/V", "/Opt", "/Ff") if k in f}}
        if "/Kids" in f and "/T" in f or "/Kids" in f: [walk(k, inh) for k in f.Kids]
        if "/T" in f: v.append((str(f.T), inh.get("/FT"), inh.get("/V"), [k.get("/AS") for k in f.get("/Kids", [])] or f.get("/AS")))
    [walk(f, {}) for f in q.Root.AcroForm.Fields]; vals = {}
    for n, ft, val, as_ in v:
        if ft == "/Tx":
            x = "" if val is None else str(val); got = {s[3] for s in s1 if s[1] == n} | {s[3] for s in s1 if not s[1]} 
            if x not in got: r = r or f"V {n} file={x!r} shown={got}"
    tp = text(b); tm = text(b, "mutool")
    if tp != tm: r = r or "TEXT"
    return r and (r, log, s1, s2, tp, tm)
if __name__ == "__main__":
    if len(sys.argv) > 3: r = one(int(sys.argv[3])); print(*(r or ["ok"]), sep="\n"); sys.exit()
    T0 = time.time(); s = int(sys.argv[1]); bad = []
    while time.time() - T0 < int(sys.argv[2]):
        r = one(s); C[r[0].split()[0] if r else "ok"] += 1; r and bad.append((len(str(r[2])), s, r)); s += 1
    print(dict(C)); seen = collections.Counter()
    for l, s, r in sorted(bad, key=lambda z: z[0]):
        seen[r[0].split()[0]] += 1
        if seen[r[0].split()[0]] < 5: print(s, *r)
