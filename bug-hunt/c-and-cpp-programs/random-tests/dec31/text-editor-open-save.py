import gi, sys, random, os, collections
gi.require_version("Gtk", "4.0"); gi.require_version("GtkSource", "5"); from gi.repository import Gtk, GtkSource, Gio, GLib
GtkSource.init(); W = "/dev/shm/te"; os.makedirs(W, exist_ok=True); L = GLib.MainLoop()
def run(start, finish):
    r = []
    def cb(o, res, *a):
        try: r.append(finish(res))
        except GLib.Error as e: r.append(e.message)
        L.quit()
    start(cb); 
    if not r: L.run()
    return r[0]
def one(data):
    p = W + "/a.txt"; open(p, "wb").write(data); b = GtkSource.Buffer(); f = GtkSource.File(); f.set_location(Gio.File.new_for_path(p)); l = GtkSource.FileLoader.new(b, f)
    a = run(lambda cb: l.load_async(0, None, None, None, cb), l.load_finish)
    if a is not True: return "LOADERR " + str(a)[:50], None
    s = GtkSource.FileSaver.new(b, f); c = run(lambda cb: s.save_async(0, None, None, None, cb), s.save_finish)
    if c is not True: return "SAVEERR " + str(c)[:50], None
    return (f.get_encoding().get_charset(), f.get_newline_type().value_nick, f.get_compression_type().value_nick), open(p, "rb").read()
R = random.Random(int(sys.argv[1])); C = collections.Counter(); ex = {}
for i in range(int(sys.argv[2])):
    k = R.random(); A = ["a", " ", "\t", "é", "日", "\n", "\r\n", "\u2028", "\u00a0", "\ufeff", "€", "\x0c", "ß", "x" * 50]
    if k < .3: A = ["a", "é", "\n", "b "]
    elif k < .5: A = ["a", "\r\n", "é"]
    elif k < .6: A = ["a", "\r", "b"]
    elif k < .7: A = ["a", "\u2029", "\n"]
    t = "".join(R.choice(A) for _ in range(R.randrange(0, 40))); enc = R.choice(["utf-8", "utf-8", "utf-8", "latin-1", "cp1252", "utf-16", "utf-8-sig", "iso8859-15", "shift-jis", "gb18030"])
    try: d = t.encode(enc)
    except UnicodeError: continue
    inf, o = one(d); key = "same" if o == d else ("ERR" if o is None else "DIFF"); nl = "+".join(n for n, x in (("crlf", "\r\n" in t), ("lf", "\n" in t.replace("\r\n", "")), ("cr", "\r" in t.replace("\r\n", "")), ("ps", "\u2029" in t)) if x); C[key] += 1
    if key != "same": ex.setdefault((key, enc, nl, inf if key == "DIFF" else inf[:45]), []).append((d[:60], o and o[:60]))
print(C)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1]))[:40]: print(len(v), k, min(v, key=lambda z: len(z[0])))
