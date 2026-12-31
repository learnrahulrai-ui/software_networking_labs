import sys, os, random, subprocess, time, collections, numpy as np
from PIL import Image
W = f"/tmp/im{os.getpid()}"; os.makedirs(W, exist_ok=True); C = collections.Counter(); Image.MAX_IMAGE_PIXELS = None
F = {"tiff": [], "webp": ["-define", "webp:lossless=true", "-define", "webp:exact=true"], "bmp": [], "tga": [], "qoi": [], "jxl": ["-quality", "100"], "jp2": ["-quality", "0"], "psd": [], "pcx": [], "sgi": [], "pam": [], "miff": [], "png": [], "gif": [], "ppm": [], "sun": [], "ico": [], "tif lzw": ["-compress", "lzw"], "tif zip": ["-compress", "zip"], "png8": [], "bmp3": [], "dds": ["-define", "dds:compression=none"], "fits": [], "xpm": []}
def mk(R, p):
    r = np.random.RandomState(R.randrange(1 << 30)); w, h = R.randrange(8, 90), R.randrange(8, 60); k = R.choice(["rgb", "rgba", "gray", "ga", "gray16", "rgb16", "rgba16", "bw", "pal", "palt", "fewrgb", "rgba-soft", "gray-few"]); a = None
    if k == "rgb": a = r.randint(0, 256, (h, w, 3), "u1"); m = "RGB"
    elif k == "fewrgb": a = r.randint(0, 256, (6, 3), "u1")[r.randint(0, 6, (h, w))]; m = "RGB"
    elif k in ("rgba", "rgba-soft"): a = r.randint(0, 256, (h, w, 4), "u1"); a[..., 3] = r.choice([0, 255, 255, 128], (h, w)) if k == "rgba" else np.linspace(0, 255, w).astype("u1"); m = "RGBA"
    elif k == "gray": a = r.randint(0, 256, (h, w), "u1"); m = "L"
    elif k == "gray-few": a = r.choice([0, 100, 255], (h, w)).astype("u1"); m = "L"
    elif k == "ga": a = r.randint(0, 256, (h, w, 2), "u1"); a[..., 1] = r.choice([0, 255, 77], (h, w)); m = "LA"
    elif k == "bw": Image.fromarray((r.randint(0, 2, (h, w)) * 255).astype("u1")).convert("1").save(p); return k
    elif k in ("pal", "palt"):
        im = Image.fromarray(r.randint(0, 40, (h, w)).astype("u1"), "P"); im.putpalette(r.randint(0, 256, 768).astype("u1").tobytes()); im.save(p, **({"transparency": bytes([0, 128] + [255] * 38)} if k == "palt" else {})); return k
    elif k == "gray16": Image.fromarray(r.randint(0, 65536, (h, w)).astype("u2")).save(p); return k
    else:
        ch = 3 if k == "rgb16" else 4; a = r.randint(0, 65536, (h, w, ch)).astype(">u2"); 
        if ch == 4: a[..., 3] = r.choice([0, 65535, 30000], (h, w))
        import zlib, struct; raw = b"".join(b"\0" + a[y].tobytes() for y in range(h)); c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)); open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2 if ch == 3 else 6, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b"")); return k
    Image.fromarray(a, m).save(p); return k
def raw(p):   # a third program reads the picture as 16 bit RGBA
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgba64le", "-"], capture_output=True); return np.frombuffer(r.stdout, "<u2").reshape(-1, 4) if r.stdout else None
def cmpr(x, y, alpha=True, tol=0):
    if y is None or x.shape != y.shape: return f"size {None if y is None else y.shape} for {x.shape}"
    d = np.abs(x.astype(int) - y.astype(int)); vis = x[:, 3] > 0; d = d if alpha else d[:, :3]; m = d[vis].max() if vis.any() else 0; a = d[:, 3].max() if alpha else 0
    return None if max(m, a) <= tol else f"colour off by {m}, alpha by {a}"
def one(seed, fmt=None):
    R = random.Random(seed); a = f"{W}/a.png"; k = mk(R, a); f = fmt or R.choice(list(F)); ext = f.split()[0]; b = f"{W}/b.{ext}" if ext != "png8" else f"PNG8:{W}/b.png"; o = f"{W}/o.png"; [os.path.exists(x) and os.remove(x) for x in (b.replace("PNG8:", ""), o)]
    lim8 = f in ("webp", "bmp", "bmp3", "tga", "qoi", "pcx", "gif", "ico", "png8", "avif", "dds", "xpm", "sun"); noalpha = f in ("ppm", "pcx", "bmp3", "sun", "sgi" if 0 else "", "fits"); pal = f in ("gif", "png8")
    if (k.endswith("16") and lim8) or (noalpha and k in ("rgba", "ga", "palt", "rgba16", "rgba-soft")) or (pal and k in ("rgb", "rgba", "rgba-soft", "palt", "ga")): return "skip"
    r1 = subprocess.run(["magick", a, *F[f], b], capture_output=True, text=True); r2 = subprocess.run(["magick", b.replace("PNG8:", ""), "PNG64:" + o], capture_output=True, text=True); e = (r1.stderr + r2.stderr)[:200]
    x, y = raw(a), raw(o); v = cmpr(x, y, tol=800)
    if not v and f in ("tiff", "webp", "bmp", "tga", "qoi", "psd", "png", "tif lzw", "tif zip", "gif", "pam", "ppm", "jp2", "jxl"): z = raw(b.replace("PNG8:", "")); v = cmpr(x, z, alpha=f not in ("psd",), tol=800); v = v and "read by ffmpeg: " + v
    return v and (f, k, v, e)
if __name__ == "__main__":
    s = int(sys.argv[1]); T0 = time.time(); bad = collections.defaultdict(list)
    if len(sys.argv) > 3: print(one(s, sys.argv[3])); sys.exit()
    while time.time() - T0 < int(sys.argv[2]):
        r = one(s); s += 1
        if r == "skip": continue
        C["same" if not r else "diff"] += 1; r and bad[(r[0], r[1])].append((s - 1, r[2], r[3]))
    print(dict(C)); [print(k, len(v), v[0]) for k, v in sorted(bad.items())]
