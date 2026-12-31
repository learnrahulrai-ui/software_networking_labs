import os, sys, random, time, traceback, gi
gi.require_version("Gimp", "3.0"); gi.require_version("Gegl", "0.4")
from gi.repository import Gimp, Gegl, Gio, GLib
SEED, SECS, ONE = int(os.environ["SEED"]), int(os.environ["SECS"]), os.environ.get("ONE"); W = "/tmp"; C = {}; ex = {}
M = [Gimp.LayerMode.NORMAL] * 6 + [Gimp.LayerMode.MULTIPLY, Gimp.LayerMode.SCREEN, Gimp.LayerMode.OVERLAY, Gimp.LayerMode.ADDITION, Gimp.LayerMode.DIFFERENCE, Gimp.LayerMode.DISSOLVE if 0 else Gimp.LayerMode.NORMAL_LEGACY, Gimp.LayerMode.GRAIN_MERGE, Gimp.LayerMode.SPLIT, Gimp.LayerMode.ERASE, Gimp.LayerMode.LUMINANCE, Gimp.LayerMode.HSV_HUE, Gimp.LayerMode.PASS_THROUGH if 0 else Gimp.LayerMode.NORMAL]
POINT = [("gegl:invert-linear", {}), ("gegl:invert-gamma", {}), ("gegl:brightness-contrast", {"contrast": 1.3, "brightness": .1}), ("gegl:hue-chroma", {"hue": 40.0, "chroma": 10.0}), ("gegl:exposure", {"exposure": .5}), ("gimp:threshold", {}), ("gimp:posterize", {"levels": 4}), ("gimp:colorize", {}), ("gegl:sepia", {}), ("gimp:desaturate", {}), ("gegl:color-to-alpha", {})]
AREA = [("gegl:gaussian-blur", {"std-dev-x": 3.0, "std-dev-y": 2.0}), ("gegl:dropshadow", {"x": 5.0, "y": 5.0, "radius": 3.0}), ("gegl:pixelize", {"size-x": 5, "size-y": 5}), ("gegl:edge-sobel", {}), ("gegl:unsharp-mask", {}), ("gegl:mosaic", {}), ("gegl:motion-blur-linear", {"length": 7.0}), ("gegl:emboss", {}), ("gegl:cartoon", {}), ("gegl:border-align", {}), ("gegl:tile-seamless", {}), ("gegl:vignette", {}), ("gegl:styles" if 0 else "gegl:softglow", {})]
def render(im):
    l = Gimp.Layer.new_from_visible(im, im, "v"); w, h = l.get_width(), l.get_height(); d = l.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "R'G'B'A u8", Gegl.AbyssPolicy.NONE); l.delete(); return w, h, bytes(d)
def diff(a, b):
    if a[:2] != b[:2]: return "size %s %s" % (a[:2], b[:2])
    if a[2] == b[2]: return ""
    x, y = a[2], b[2]; n = 0; m = 0
    for i in range(0, len(x), 4):
        if x[i:i+4] != y[i:i+4]:
            if x[i+3] == 0 and y[i+3] == 0: continue
            d = max(abs(p - q) for p, q in zip(x[i:i+4], y[i:i+4])); 
            if d > 3: n += 1; m = max(m, d)
    return f"{n} pixels, max {m}" if n else ""
def where(a, b):
    if a[:2] != b[:2]: return ""
    q = [(i // 4 % a[0], i // 4 // a[0], tuple(a[2][i:i+4]), tuple(b[2][i:i+4])) for i in range(0, len(a[2]), 4) if max(abs(p - q) for p, q in zip(a[2][i:i+4], b[2][i:i+4])) > 3 and (a[2][i+3] or b[2][i+3])]
    return q and "x %d-%d y %d-%d of %dx%d, first %s" % (min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q), a[0], a[1], q[:2])
def tree(im):
    o = []
    def w(l, d):
        f = l.get_offsets(); m = l.get_mask(); o.append("  " * d + f"[{l.get_name()} {type(l).__name__} {l.get_width()}x{l.get_height()}+{f.offset_x}+{f.offset_y} {l.get_mode().value_nick} op{l.get_opacity():.0f}{'' if l.get_visible() else ' hidden'}{' mask' if m else ''} {[x.get_operation_name() for x in l.get_filters()] or ''}]")
        if l.is_group(): [w(c, d + 1) for c in l.get_children()]
    [w(l, 0) for l in im.get_layers()]; return " / ".join(o)
def crop(a, x, y, w, h): return w, h, b"".join(a[2][((y + j) * a[0] + x) * 4: ((y + j) * a[0] + x + w) * 4] for j in range(h))
def layers(im):
    out = []
    def w(l):
        out.append(l)
        if l.is_group(): [w(c) for c in l.get_children()]
    [w(l) for l in im.get_layers()]; return out
def rc(R): return [R.random(), R.random(), R.random(), R.choice([1, 1, .5])]
def setfg(R): c = Gegl.Color.new("black"); v = rc(R); c.set_rgba(*v); Gimp.context_set_foreground(c)
def one(seed):
    R = random.Random(seed); log = []; w, h = R.choice([64, 80, 100]), R.choice([48, 70, 90]); im = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB if R.random() < .8 else Gimp.ImageBaseType.GRAY)
    if R.random() < .3: p = R.choice([Gimp.Precision.U16_NON_LINEAR, Gimp.Precision.FLOAT_LINEAR, Gimp.Precision.HALF_NON_LINEAR, Gimp.Precision.U8_LINEAR]); im.convert_precision(p); log.append(("precision", p.value_nick))
    ty = Gimp.ImageType.RGBA_IMAGE if im.get_base_type() == Gimp.ImageBaseType.RGB else Gimp.ImageType.GRAYA_IMAGE; Gimp.context_set_defaults(); area = [False]; cnt = [0]
    def paint(d):
        for _ in range(R.randrange(1, 4)):
            x, y = R.randrange(-5, d.get_width()), R.randrange(-5, d.get_height()); o = d.get_offsets(); im.select_rectangle(Gimp.ChannelOps.REPLACE, x + o.offset_x, y + o.offset_y, R.randrange(5, 60), R.randrange(5, 60)) if R.random() < .5 else im.select_ellipse(Gimp.ChannelOps.REPLACE, x + o.offset_x, y + o.offset_y, R.randrange(5, 60), R.randrange(5, 60))
            if not Gimp.Selection.is_empty(im): setfg(R); d.edit_fill(Gimp.FillType.FOREGROUND)
        Gimp.Selection.none(im)
    def add(kind=None):
        cnt[0] += 1; n = f"L{cnt[0]}"; gs = [l for l in layers(im) if l.is_group()]; par = R.choice(gs + [None, None]); k = kind or R.choice(["layer"] * 5 + ["group", "group", "text", "text", "link", "vector", "copy"])
        if k == "layer": l = Gimp.Layer.new(im, n, R.randrange(20, w + 20), R.randrange(20, h + 20), ty, R.choice([100, 100, 60]), R.choice(M))
        elif k == "group": l = Gimp.GroupLayer.new(im, n); l.set_opacity(R.choice([100, 100, 70])); l.set_mode(R.choice([Gimp.LayerMode.PASS_THROUGH] + M))
        elif k == "text": setfg(R); l = Gimp.TextLayer.new(im, R.choice(["Hi", "Été 日", "two\nlines", "Abc def"]), Gimp.context_get_font(), R.choice([12.0, 20.0, 31.5]), Gimp.Unit.pixel())
        elif k == "link": l = Gimp.LinkLayer.new(im, Gio.File.new_for_path("/tmp/link%d.png" % R.randrange(2)))
        elif k == "vector":
            p = Gimp.Path.new(im, n); im.insert_path(p, None, 0); s = p.bezier_stroke_new_moveto(R.randrange(w), R.randrange(h)); [p.bezier_stroke_lineto(s, R.randrange(w), R.randrange(h)) for _ in range(3)]; R.random() < .6 and p.stroke_close(s, ); setfg(R); l = Gimp.VectorLayer.new(im, p)
        else:
            c = layers(im)
            if not c: return
            l = R.choice(c).copy()
        im.insert_layer(l, par, 0 if par or not im.get_layers() else R.randrange(len(im.get_layers()) + 1)); log.append(("add", k, n, par and par.get_name()))
        if k == "layer": l.set_offsets(R.randrange(-10, 20), R.randrange(-10, 20)); paint(l)
        elif k in ("text", "link", "vector") and R.random() < .5: l.set_offsets(R.randrange(-10, 30), R.randrange(-10, 30))
        return l
    def fil(kinds=None):
        l = R.choice([x for x in layers(im) if os.environ.get("VEC") or not isinstance(x, Gimp.VectorLayer)] or [None]); op, a = R.choice(kinds or (POINT + AREA))
        if l is None: return
        f = Gimp.DrawableFilter.new(l, op, op); 
        if f is None: return
        c = f.get_config()
        for k, v in a.items():
            try: c.set_property(k, v)
            except Exception: pass
        if R.random() < .3: f.set_opacity(.6)
        if R.random() < .15: f.set_blend_mode(R.choice([Gimp.LayerMode.MULTIPLY, Gimp.LayerMode.SCREEN, Gimp.LayerMode.NORMAL]))
        if R.random() < .35: im.select_rectangle(Gimp.ChannelOps.REPLACE, R.randrange(-5, w - 10), R.randrange(-5, h - 10), R.randrange(5, w), R.randrange(5, h))
        f.update(); l.append_filter(f); Gimp.Selection.none(im)
        if R.random() < .1: f.set_visible(False)
        if (op, a) in AREA: area[0] = True
        log.append(("filter", op, l.get_name()))
    def change():
        ls = layers(im); k = R.random()
        if k < .4 or not ls: add()
        elif k < .65: fil()
        elif k < .75:
            l = R.choice(ls); 
            if not l.get_mask(): m = l.create_mask(R.choice([Gimp.AddMaskType.WHITE, Gimp.AddMaskType.ALPHA, Gimp.AddMaskType.COPY, Gimp.AddMaskType.BLACK])); l.add_mask(m); log.append(("mask", l.get_name())); paint(m) if not l.is_group() else None; R.random() < .2 and l.set_apply_mask(False)
        elif k < .8: l = R.choice(ls); l.set_visible(not l.get_visible()); log.append(("visible", l.get_name()))
        elif k < .86: l = R.choice(ls); o = l.get_offsets(); l.set_offsets(o.offset_x + R.randrange(-9, 9), o.offset_y + R.randrange(-9, 9)); log.append(("moved", l.get_name()))
        elif k < .9: l = R.choice(ls); l.set_opacity(R.choice([30, 80, 100])); log.append(("opacity", l.get_name()))
        elif k < .93: l = R.choice(ls); l.transform_rotate_simple(R.choice([Gimp.RotationType.DEGREES90, Gimp.RotationType.DEGREES180]), True, 0, 0); log.append(("rotate", l.get_name()))
        elif k < .96: l = R.choice(ls); l.scale(max(1, int(l.get_width() * R.choice([.5, 1.3]))), max(1, int(l.get_height() * .8)), False); log.append(("scale", l.get_name()))
        else: l = R.choice(ls); l.set_mode(R.choice(M)); log.append(("mode", l.get_name(), l.get_mode().value_nick))
    for _ in range(R.randrange(2, 9)): change()
    for l in layers(im):
        if l.is_group() and not l.get_children(): im.remove_layer(l)
    if not layers(im): return "none", "", log
    for _ in range(R.randrange(1, 4)):
        if R.random() < .4: change()
        for l in layers(im):
            if l.is_group() and not l.get_children(): im.remove_layer(l)
        if not layers(im): return "none", "", log
        a = render(im); a1 = render(im)
        for l in im.get_layers(): l.set_visible(not l.get_visible()); l.set_visible(not l.get_visible())
        a2 = render(im); d = diff(a, a1) or diff(a1, a2); C["stable"] = C.get("stable", 0) + 1
        if d: log.append(tree(im)); im.delete(); return "BAD", "unstable", log + [where(a, a2), d]
        k = R.choice(["xcf", "xcf", "xcf", "dup", "crop", "flip2", "rot4", "mergefilters", "mergegroup", "resize", "mergevis", "layercopy", "prec"]); want = a; log.append(("TEST", k)); im2 = None; tr0 = tree(im)
        if k == "xcf": f = Gio.File.new_for_path(f"{W}/g{os.getpid()}.xcf"); Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, im, f, None); im2 = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, f)
        elif k == "dup": im2 = im.duplicate()
        elif k == "crop":
            if area[0]: continue
            cw, ch = R.randrange(10, a[0]), R.randrange(10, a[1]); x, y = R.randrange(a[0] - cw + 1), R.randrange(a[1] - ch + 1); im.crop(cw, ch, x, y); want = crop(a, x, y, cw, ch)
        elif k == "flip2": t = R.choice([Gimp.OrientationType.HORIZONTAL, Gimp.OrientationType.VERTICAL]); im.flip(t); im.flip(t)
        elif k == "rot4": im.rotate(Gimp.RotationType.DEGREES90); im.rotate(Gimp.RotationType.DEGREES270)
        elif k == "mergefilters":
            l = R.choice(layers(im)); 
            if l.is_group() or l.get_mode() != Gimp.LayerMode.NORMAL: continue
            log.append(l.get_name()); l.merge_filters()
        elif k == "mergegroup":
            g = [l for l in layers(im) if l.is_group() and l.get_mode() != Gimp.LayerMode.PASS_THROUGH]
            if not g: continue
            l = R.choice(g); log.append(l.get_name()); l.merge()
        elif k == "resize": im.resize(a[0] + 20, a[1] + 20, 10, 10); im.crop(a[0], a[1], 10, 10) if not area[0] else im.resize(a[0], a[1], -10, -10)
        elif k == "mergevis":
            if any(l.get_mode() == Gimp.LayerMode.PASS_THROUGH for l in layers(im)) or not any(l.get_visible() for l in im.get_layers()): continue
            im.merge_visible_layers(Gimp.MergeType.CLIP_TO_IMAGE)
        elif k == "layercopy":
            l = R.choice(im.get_layers()); c = l.copy(); im.insert_layer(c, None, im.get_item_position(l)); im.remove_layer(l)
        elif k == "prec":
            if im.get_precision() != Gimp.Precision.U8_NON_LINEAR: continue
            im.convert_precision(Gimp.Precision.U16_NON_LINEAR); im.convert_precision(Gimp.Precision.U8_NON_LINEAR)
        b = render(im2 or im); d = diff(want, b)
        if d:
            for l in (im2 or im).get_layers(): l.set_visible(not l.get_visible()); l.set_visible(not l.get_visible())
            b2 = render(im2 or im)
            if not diff(want, b2): k = "STALE-" + k
            else: b = b2; d = diff(want, b)
        C[k] = C.get(k, 0) + 1
        if d: log.append(tr0); log.append(tree(im2 or im)); log.append(where(want, b))
        if im2: im2.delete()
        if d:
            ops = sorted({x[1] for x in log if x[0] == "filter"}); im.delete(); return "BAD", k, log + [d]
    im.delete(); return "ok", "", log
im = Gimp.Image.new(40, 30, Gimp.ImageBaseType.RGB)
for i in range(2):
    if not os.path.exists(f"/tmp/link{i}.png"): l = Gimp.Layer.new(im, "x", 40 - 10 * i, 30, Gimp.ImageType.RGBA_IMAGE, 100, Gimp.LayerMode.NORMAL); im.insert_layer(l, None, 0); im.select_ellipse(Gimp.ChannelOps.REPLACE, 5, 5, 20 + 5 * i, 20); setfg(random.Random(i)); l.edit_fill(Gimp.FillType.FOREGROUND); Gimp.Selection.none(im); Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, im, Gio.File.new_for_path(f"/tmp/link{i}.png"), None)
im.delete(); out = open(os.environ.get("OUT", "/dev/stdout"), "w")
if ONE: r = one(int(ONE)); print(*r[:2], file=out); [print(l, file=out) for l in r[2]]
else:
    T = time.time(); n = 0
    while time.time() - T < SECS:
        s = SEED + n; n += 1; print('seed', s, C, file=open(os.environ['OUT'] + '.s', 'w'))
        try: r, k, l = one(s)
        except Exception as e: r, k, l = "EXC", traceback.format_exc().strip().split("\n")[-1][:120], []
        C[r] = C.get(r, 0) + 1
        if r not in ("ok", "none"): ex.setdefault((r, k), []).append(s)
        if r == "BAD": print(s, k, l[-1], [x[1] if x[0] != "add" else "+" + x[1] for x in l if x[0] in ("filter", "add", "mask", "scale", "rotate", "precision", "mode")], file=out, flush=True)
    print("rounds", n, C, file=out)
    for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print(len(v), k, v[:6], file=out)
out.close()
