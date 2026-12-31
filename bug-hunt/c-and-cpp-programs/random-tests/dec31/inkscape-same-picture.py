import sys, os, random, subprocess, time, collections, shutil, numpy as np
from PIL import Image
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/dev/shm/ink{os.getpid()}"; os.makedirs(W, exist_ok=True); C = collections.Counter()
def svg(R):
    N = [0]; D = []; ids = []; col = lambda: R.choice(["#e01b24", "#33d17a", "#3584e4", "#f6d32d", "#9141ac", "#000000", "#813d9c"])
    def nid(p): N[0] += 1; return p + str(N[0])
    def tr(p=.4):
        if R.random() > p: return ""
        k = R.choice(["translate(%d,%d)" % (R.randrange(-30, 30), R.randrange(-30, 30)), "rotate(%d)" % R.choice([90, 30, -15]), "scale(%s)" % R.choice(["1.5", "0.5", "-1,1"]), "matrix(0.866,0.5,-0.5,0.866,%d,5)" % R.randrange(20)]); return f' transform="{k}"'
    def grad():
        s = nid("lg"); st = "".join(f'<stop offset="{o}" style="stop-color:{col()};stop-opacity:{R.choice([1, 1, .3])}"/>' for o in (0, .5, 1)[:R.choice([2, 3])] ); D.append(f'<linearGradient id="{s}">{st}</linearGradient>'); g = nid("gr"); u = True
        gt = R.choice(["", "", ' gradientTransform="rotate(20)"', ' gradientTransform="matrix(1,0,0.5,1,3,4)"'])
        if R.random() < .6: D.append(f'<linearGradient id="{g}" xlink:href="#{s}"' + (f' gradientUnits="userSpaceOnUse" x1="{R.randrange(100)}" y1="{R.randrange(100)}" x2="{R.randrange(100, 200)}" y2="{R.randrange(200)}"' if u else "") + gt + R.choice(["", ' spreadMethod="reflect"']) + "/>")
        else: D.append(f'<radialGradient id="{g}" xlink:href="#{s}"' + (f' gradientUnits="userSpaceOnUse" cx="{R.randrange(40, 160)}" cy="{R.randrange(40, 160)}" r="{R.randrange(20, 90)}" fx="{R.randrange(60, 100)}" fy="80"' if u else "") + gt + "/>")
        return f"url(#{g})"
    def patt(): p = nid("pt"); D.append(f'<pattern id="{p}" patternUnits="userSpaceOnUse" width="14" height="10"{R.choice(["", f" patternTransform=" + chr(34) + "rotate(30)" + chr(34)])}><rect width="7" height="5" style="fill:{col()}"/><circle cx="10" cy="7" r="2" style="fill:{col()}"/></pattern>'); return f"url(#{p})"
    def mark(): m = nid("mk"); D.append(f'<marker id="{m}" orient="auto" refX="2" refY="2" markerWidth="5" markerHeight="5" style="overflow:visible"><path d="M0,0 L4,2 L0,4 z" style="fill:{R.choice(["context-stroke", col()])}"/></marker>'); return f"url(#{m})"
    def sty(top=False):
        s = {}; k = R.random(); s["fill"] = col() if k < .5 else grad() if k < .75 else patt() if k < .85 else "none"
        if R.random() < .5 or s["fill"] == "none": s["stroke"] = R.choice([col(), col(), grad()]); s["stroke-width"] = R.choice([1, 3, 8]); 
        if "stroke" in s and R.random() < .3: s["stroke-dasharray"] = R.choice(["6,3", "2,2,8,2"]); s["stroke-dashoffset"] = R.choice([0, 3])
        if "stroke" in s and R.random() < .3: s["stroke-linejoin"] = R.choice(["round", "bevel"]); s["stroke-linecap"] = "round"
        if "stroke" in s and R.random() < .3: s["marker-end"] = mark(); s["marker-start"] = mark() if R.random() < .4 else "none"
        if R.random() < .15: s["opacity"] = R.choice([.5, .3])
        if R.random() < .1: s["fill-opacity"] = .5
        if R.random() < .1: s["paint-order"] = "stroke fill markers"
        if R.random() < .12: f = nid("fl"); D.append(f'<filter id="{f}" x="-0.3" y="-0.3" width="1.6" height="1.6"><feGaussianBlur stdDeviation="{R.choice([2, 5])}"/></filter>'); s["filter"] = f"url(#{f})"
        return ";".join(f"{a}:{b}" for a, b in s.items())
    def clip():
        k = R.random()
        if k < .12: c = nid("cp"); D.append(f'<clipPath id="{c}" clipPathUnits="userSpaceOnUse">{shape(True)}</clipPath>'); return f' clip-path="url(#{c})"'
        if k < .2: c = nid("ms"); D.append(f'<mask id="{c}" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200"><rect x="{R.randrange(50)}" y="20" width="120" height="90" style="fill:{R.choice(["#ffffff", "#888888"])}"/></mask>'); return f' mask="url(#{c})"'
        return ""
    def shape(plain=False):
        i = nid("s"); x, y, w, h = R.randrange(10, 120), R.randrange(10, 120), R.randrange(20, 70), R.randrange(20, 70); st = "fill:#000000" if plain else sty(); t = tr(); k = R.choice(["rect", "rrect", "circle", "ellipse", "path", "path", "poly", "arc", "text"] if not plain else ["rect", "circle", "path"]); cl = "" if plain else clip()
        if not plain: ids.append(i)
        a = f'id="{i}" style="{st}"{t}{cl}'
        return {"rect": f'<rect {a} x="{x}" y="{y}" width="{w}" height="{h}"/>', "rrect": f'<rect {a} x="{x}" y="{y}" width="{w}" height="{h}" ry="8"/>', "circle": f'<circle {a} cx="{x + 20}" cy="{y + 20}" r="{w // 2}"/>', "ellipse": f'<ellipse {a} cx="{x + 20}" cy="{y + 20}" rx="{w // 2}" ry="{h // 2}"/>', "path": f'<path {a} d="M {x},{y} C {x + 40},{y - 10} {x + 50},{y + 60} {x + 10},{y + 50} L {x + w},{y + h}{R.choice([" Z", "", " M 20,20 L 60,30 L 30,60 Z"])}"/>', "poly": f'<path {a} d="M {x},{y} {x + w},{y + 5} {x + w - 10},{y + h}{R.choice([" Z", ""])}"/>', "arc": f'<path {a} d="M {x},{y} A {w},{h} 0 0 1 {x + w // 2},{y + h // 2} Z"/>', "text": f'<text {a} x="{x}" y="{y}" xml:space="preserve"><tspan style="font-size:{R.choice([12, 24])}px;font-family:\'DejaVu Sans\'">Ab{R.randrange(9)}</tspan></text>'}[k]
    def item(d):
        k = R.random()
        if k < .22 and d < 3:
            i = nid("g"); inh = R.choice(["", "", ' style="stroke:#613583;stroke-width:2"', ' style="fill:#1a5fb4"']); body = "".join(item(d + 1) for _ in range(R.randrange(1, 4)))
            if inh and R.random() < .7: body += f'<rect id="{nid("s")}" x="{R.randrange(100)}" y="{R.randrange(100)}" width="30" height="20"/>'
            t, c = tr(), clip(); ids.append(i); return f'<g id="{i}"{inh}{t}{c}>{body}</g>'
        if k < .38 and ids: i = nid("u"); r = R.choice(ids); s = f'<use id="{i}" xlink:href="#{r}" x="0" y="0"{tr(1)}{clip()}{R.choice(["", "", " style=" + chr(34) + "opacity:0.6" + chr(34)])}/>'; ids.append(i); return s
        return shape()
    body = "".join(item(0) for _ in range(R.randrange(1, 5))); vb = R.choice(["0 0 200 200", "0 0 200 200", "0 0 100 100"]); return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="200" height="200" viewBox="{vb}"><defs>{"".join(D)}</defs>{body}</svg>'
OPS = {"group+ungroup": "select-all;selection-group;selection-ungroup", "to path": "select-all;object-to-path", "unlink clones": "select-all;clone-unlink-recursively", "flip twice": "select-all;object-flip-horizontal;object-flip-horizontal", "rotate and back": "select-all;object-rotate-90-cw;object-rotate-90-ccw", "duplicate+delete": "select-all;duplicate;delete-selection", "move and back": "select-all;transform-translate:13,7;transform-translate:-13,-7", "ungroup": "select-all;selection-ungroup", "save": "", "group": "select-all;selection-group"}
if os.environ.get("OPS"): OPS = {k: v for k, v in OPS.items() if k in os.environ["OPS"].split(",")}
import re
def top(sv):
    d = 0; o = []; b = sv[sv.index("</defs>") + 7:]
    for m in re.finditer(r'<(/?)(\w+)([^>]*?)(/?)>', b):
        if m[1]: d -= 1; continue
        if d == 0 and m[2] != "svg": o.append(re.search(r' id="(\w+)"', " " + m[3])[1])
        if not m[4]: d += 1
    return ",".join(o)
def batch(seeds):
    L = []; J = []
    for s in seeds:
        R = random.Random(s); f = f"{W}/{s}.svg"; sv = svg(R); open(f, "w").write(sv); sel = "select-by-id:" + top(sv); L.append(f"file-open:{f};export-type:png;export-filename:{W}/{s}.png;export-overwrite;export-do;file-close")
        ops = R.sample(list(OPS), min(4, len(OPS)))
        for o in ops: g = f"{W}/{s}-{o.replace(' ', '_')}"; L.append(f"file-open:{f};{OPS[o].replace('select-all', sel) + ';' if OPS[o] else ''}export-type:svg;export-filename:{g}.svg;export-overwrite;export-do;file-close"); L.append(f"file-open:{g}.svg;export-type:png;export-filename:{g}.png;export-overwrite;export-do;file-close"); J.append((s, o, g))
    e = dict(os.environ, HOME=f"{W}/h", DISPLAY=":78"); os.makedirs(W + "/h", exist_ok=True); p = subprocess.run(["inkscape", "--shell"], input="\n".join(L) + "\nquit\n", capture_output=True, text=True, env=e, timeout=300); return J
def cmp(a, b):
    if not os.path.exists(a) or not os.path.exists(b): return None
    x, y = [np.asarray(Image.open(z).convert("RGBA")).astype(int) for z in (a, b)]
    if x.shape != y.shape: return 99999
    x, y = [np.concatenate([z[..., :3] * z[..., 3:] // 255 + 255 - z[..., 3:], z[..., 3:]], 2) for z in (x, y)]; return int((np.abs(x - y).max(2) > 60).sum())
if __name__ == "__main__":
    T0 = time.time(); sd = SEED; ex = {}
    while time.time() - T0 < SECS:
        J = batch(range(sd, sd + 12)); sd += 12
        for s, o, g in J:
            d = cmp(f"{W}/{s}.png", g + ".png"); C[o + (" MISSING" if d is None else "")] += 1
            if d and d > 60: ex.setdefault(o, []).append((d, s, os.path.getsize(f"{W}/{s}.svg")))
        for f in os.listdir(W): os.path.isfile(W + "/" + f) and os.unlink(W + "/" + f)
    print(dict(C)); [print(o, len(v), sorted(v, key=lambda z: z[2])[:8]) for o, v in ex.items()]; shutil.rmtree(W)
