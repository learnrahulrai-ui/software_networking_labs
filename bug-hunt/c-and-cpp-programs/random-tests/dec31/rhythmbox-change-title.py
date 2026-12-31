import sys, os, shutil, mutagen, gi, hashlib
gi.require_version("RB", "3.0"); gi.require_version("Gst", "1.0"); from gi.repository import RB, GObject, Gst, GLib
Gst.init(None); D = "/tmp/rb/songs"
def show(f):
    m = mutagen.File(f); o = {}
    for k, v in (m.tags.items() if hasattr(m.tags, "items") else m.tags): o.setdefault(k, []).append(repr(v)[:120] if len(repr(v)) < 200 else repr(v)[:30] + "#" + hashlib.md5(repr(v).encode()).hexdigest()[:6])
    for p in getattr(m, "pictures", []): o.setdefault("PIC", []).append((p.type, p.mime, p.desc, len(p.data)))
    return o
for e in sys.argv[1:] or ["mp3", "flac", "ogg", "opus", "m4a"]:
    f = f"{D}/a.{e}"; g = f"{D}/b.{e}"; shutil.copy(f, g); a = show(g); md = RB.MetaData.new(); md.load("file://" + g); v = GObject.Value(str, "New title"); r = md.set(RB.MetaDataField.TITLE, v)
    try: s = md.save("file://" + g)
    except GLib.Error as x: s = x.message
    b = show(g); print("====", e, "saved", s)
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k): print("  ", k, a.get(k), "->", b.get(k))
