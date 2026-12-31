import os, gi
gi.require_version("Gimp", "3.0"); gi.require_version("Gegl", "0.4")
from gi.repository import Gimp, Gegl, Gio
out = open(os.environ.get("OUT", "/dev/stdout"), "w"); NI = Gimp.RunMode.NONINTERACTIVE; F = lambda n: Gio.File.new_for_path(os.environ.get("DIR", "/tmp") + "/photo-" + n); print("GIMP", Gimp.version(), file=out)
# a "photo": white, with a black and white chess pattern at x 60 to 119, y 40 to 59 (the part to hide)
import struct, zlib
W, H = 200, 120; raw = b"".join(b"\0" + b"".join((b"\0\0\0" if (x // 2 + y // 2) % 2 else b"\xff\xff\xff") if 60 <= x < 120 and 40 <= y < 60 else b"\xff\xff\xff" for x in range(W)) for y in range(H))
ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)); open(F("in.png").get_path(), "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
def black(im):   # black pixels = the pattern still readable
    l = Gimp.Layer.new_from_visible(im, im, "v"); d = bytes(l.get_buffer().get(Gegl.Rectangle.new(0, 0, l.get_width(), l.get_height()), 1.0, "R'G'B'A u8", Gegl.AbyssPolicy.NONE)); l.delete(); return sum(1 for i in range(0, len(d), 4) if d[i] < 60 and d[i + 3] > 200)
STEPS = {"no further step": lambda i, l: None, "Image, Transform, Rotate 90": lambda i, l: i.rotate(Gimp.RotationType.DEGREES90), "Image, Transform, Rotate 180": lambda i, l: i.rotate(Gimp.RotationType.DEGREES180), "Image, Transform, Flip": lambda i, l: i.flip(Gimp.OrientationType.HORIZONTAL), "Move the layer by 40": lambda i, l: l.set_offsets(40, 0), "Image, Scale to 50%": lambda i, l: i.scale(W // 2, H // 2), "Image, Crop": lambda i, l: i.crop(100, 60, 40, 20), "Image, Canvas Size": lambda i, l: i.resize(W + 40, H + 40, 20, 20), "Rotate 90 and back": lambda i, l: (i.rotate(Gimp.RotationType.DEGREES90), i.rotate(Gimp.RotationType.DEGREES270)), "Image, Fit Canvas to Layers": lambda i, l: i.resize_to_layers(), "Layer, Rotate 5 degrees": lambda i, l: l.transform_rotate(.087, True, 0, 0), "Crop, then move": lambda i, l: (i.crop(150, 100, 30, 10), l.set_offsets(3, 3)), "Move by 30 down, then up": lambda i, l: (l.set_offsets(0, 30), l.set_offsets(0, 0)), "* Layer to Image Size": lambda i, l: l.resize_to_image_size(), "* Move the layer by 40": lambda i, l: l.set_offsets(60, 0), "* no further step": lambda i, l: None, "Layer to Image Size after move": lambda i, l: (l.set_offsets(20, 0), l.resize_to_image_size())}
print(f"{'after the blur':32} {'black pixels on screen':24} {'in the PNG':12} {'in the JPEG':12} {'XCF opened again':17}", file=out)
for eff, cfg in (("gegl:pixelize", {"size-x": 20, "size-y": 20}), ("gegl:gaussian-blur", {"std-dev-x": 12.0, "std-dev-y": 12.0})):
    print("--", eff, "on a selected area", file=out)
    for n, f in STEPS.items():
        im = Gimp.file_load(NI, F("in.png")); l = im.get_layers()[0]; b0 = black(im); o = 20 if n[0] == "*" else 0; l.set_offsets(o, 0); im.select_rectangle(Gimp.ChannelOps.REPLACE, 50 + o, 30, 80, 40)
        e = Gimp.DrawableFilter.new(l, eff, "hide"); c = e.get_config(); [c.set_property(k, v) for k, v in cfg.items()]; e.update(); l.append_filter(e); Gimp.Selection.none(im); f(im, im.get_layers()[0]); r = [black(im)]
        for x in ("png", "jpg", "xcf"): Gimp.file_save(NI, im, F("out." + x), None); m = Gimp.file_load(NI, F("out." + x)); r.append(black(m)); m.delete()
        print(f"{n:32} {r[0]:<24} {r[1]:<12} {r[2]:<12} {r[3]:<17}", ("" if r[1:] == [r[0]] * 3 else "<-- the file is not what the screen shows ") + ("<-- also on the screen" if r[0] else ""), file=out); im.delete()
print("black pixels in the photo without the blur:", b0, file=out); print("* = the photo layer was moved by 20 before the blur", file=out); out.close()
