#!/usr/bin/env python3
# usage: ffr.py <ffmpeg> <first seed> <seconds> [seeds]    lossless codecs: what goes in must come out
import os, random, re, subprocess, sys, time, functools
F, SEED, SECS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); W = f"/dev/shm/ff{os.getpid()}"
def ff(*a, t=40):
    try: return subprocess.run([F, "-hide_banner", "-nostdin", "-v", "error", "-y", *map(str, a)], capture_output=True, text=True, errors="replace", timeout=t)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a, 99, "", "TIMEOUT")
@functools.lru_cache(None)
def info(c): h = subprocess.run([F, "-hide_banner", "-h", "encoder=" + c], capture_output=True, text=True).stdout; g = lambda k: (re.search(k + r": *(.*)", h) or [0, ""])[1].split(); return g("Supported pixel formats"), g("Supported sample formats"), g("Supported sample rates"), re.findall(r"(\S+)", (re.search("Supported channel layouts: *(.*)", h) or ["", ""])[1])
V = {"ffv1": [["-level", "1"], ["-level", "3"], ["-level", "3", "-slices", "4"], ["-level", "3", "-slices", "9", "-slicecrc", "1"], ["-level", "3", "-coder", "1"], ["-level", "3", "-coder", "2"], ["-level", "4", "-strict", "-2"], ["-context", "1", "-level", "3"], ["-g", "1"], ["-level", "4", "-strict", "-2", "-coder", "0"], ["-qtable", "2"], ["-remap_mode", "1", "-level", "4", "-strict", "-2"], ["-remap_mode", "2", "-level", "4", "-strict", "-2"]], "huffyuv": [["-pred", "left"], ["-pred", "plane"], ["-pred", "median"]], "ffvhuff": [["-pred", "left"], ["-pred", "plane"], ["-pred", "median"], ["-context", "1"], ["-non_deterministic", "1"]], "utvideo": [["-pred", "none"], ["-pred", "left"], ["-pred", "gradient"], ["-pred", "median"], ["-slices", "3"]], "magicyuv": [["-pred", "left"], ["-pred", "gradient"], ["-pred", "median"]], "png": [["-pred", "none"], ["-pred", "paeth"], ["-pred", "mixed"], ["-pred", "avg"], ["-flags", "+ildct"]], "apng": [["-pred", "mixed"], []], "tiff": [["-compression_algo", x] for x in ("packbits", "raw", "lzw", "deflate")], "qtrle": [[]], "rawvideo": [[]], "zlib": [[]], "zmbv": [[], ["-me_range", "8"]], "flashsv": [[]], "targa": [[], ["-rle", "0"]], "bmp": [[]], "pam": [[]], "sgi": [[], ["-rle", "0"]], "sunrast": [[], ["-rle", "0"]], "pcx": [[]], "dpx": [[]], "qoi": [[]], "jpegls": [["-pred", "left"], ["-pred", "median"], ["-pred", "plane"]], "jpeg2000": [["-pred", "1", "-q:v", "0"], ["-pred", "1", "-q:v", "0", "-format", "j2k"]], "libx264": [["-qp", "0"], ["-qp", "0", "-preset", "ultrafast"], ["-qp", "0", "-tune", "zerolatency"]], "libx264rgb": [["-qp", "0"]], "v210": [[]], "v308": [[]], "v408": [[]], "v410": [[]], "r210": [[]], "r10k": [[]], "avrp": [[]], "yuv4": [[]], "wrapped_avframe": [[]], "xwd": [[]], "ljpeg": [["-pred", "left", "-strict", "-1"], ["-pred", "median", "-strict", "-1"]], "ppm": [[]], "pgm": [[]], "pfm": [[]], "phm": [[]], "exr": [["-compression", x] for x in ("none", "rle", "zip1", "zip16")], "fits": [[]], "hdr": [[]], "gif": [[]], "msrle": [[]], "snow": [["-pred", "1", "-qscale", "0", "-strict", "-2"]], "dxv": [[]], "alias_pix": [[]], "xbm": [[]]}
A = {"flac": [["-compression_level", str(i)] for i in (0, 5, 8, 12)] + [["-lpc_type", "cholesky"], ["-ch_mode", "mid_side"], ["-multi_dim_quant", "1", "-lpc_coeff_precision", "15"], ["-frame_size", "4000"], ["-exact_rice_parameters", "1"]], "alac": [[], ["-min_prediction_order", "1"], ["-compression_level", "0"]], "tta": [[]], "wavpack": [[], ["-compression_level", "0"], ["-compression_level", "8"], ["-joint_stereo", "1"], ["-optimize_mono", "1"]], "mlp": [["-strict", "-2"], ["-strict", "-2", "-max_interval", "8"]], "truehd": [["-strict", "-2"]], "pcm_s16le": [[]], "pcm_s24le": [[]], "pcm_s24be": [[]], "pcm_s32le": [[]], "pcm_f32le": [[]], "pcm_f64le": [[]], "pcm_u8": [[]], "pcm_u24le": [[]], "pcm_s8": [[]], "pcm_bluray": [[]], "pcm_dvd": [[]], "s302m": [["-strict", "-2"]], "sonicls": [["-strict", "-2"]], "pcm_s16be_planar": [[]], "pcm_s24le_planar": [[]], "pcm_s64le": [[]], "pcm_u16be": [[]], "pcm_u32le": [[]]}
def md5(*a): r = ff(*a, "-f", "framemd5", "-"); return [l.split(",")[-1].strip() for l in r.stdout.splitlines() if l and l[0] != "#"], r.stderr
def round_(s, show=False):
    R = random.Random(s); os.makedirs(W, exist_ok=True); aud = R.random() < .3; log = []
    if aud:
        c = R.choice(list(A)); o = R.choice(A[c]); _, sf, sr, cl = info(c)
        if not sf: return "none", None, log
        f = R.choice(sf); rate = R.choice([x for x in sr if x.isdigit()] or ["8000", "44100", "48000", "96000", "22050"]); ch = R.choice(["mono", "stereo", "2.1", "4.0", "5.0", "5.1", "7.1"]); src = R.choice(["anoisesrc=c=white:a=0.9", "anoisesrc=c=brown:a=0.3", "sine=f=440", "anullsrc", "aevalsrc=sin(t*3000)*exp(-t*9)", "anoisesrc=a=1,volume=9"])
        x = ff("-f", "lavfi", "-i", src, "-t", R.choice(["0.2", "0.7", "1.31"]), "-ar", rate, "-af", f"aformat=channel_layouts={ch}", "-c:a", {"u8": "pcm_u8", "s16": "pcm_s16le", "s32": "pcm_s32le", "flt": "pcm_f32le", "dbl": "pcm_f64le", "s64": "pcm_s64le"}[f.rstrip("p")], W + "/s.nut"); raw = {"u8": "u8", "s16": "s16le", "s32": "s32le", "flt": "f32le", "dbl": "f64le", "s64": "s64le"}[f.rstrip("p")]
        dec = ["-map", "0:a", "-f", raw]; extra = ["-sample_fmt", f] + (["-bits_per_raw_sample", R.choice(["24", "20", "32"])] if c in ("flac", "alac", "mlp", "truehd", "wavpack", "tta") and f[:3] == "s32" and R.random() < .6 else []); cont = R.choice(["nut", "mkv"] + {"flac": ["flac", "ogg", "mp4"], "alac": ["mov", "caf"], "tta": ["tta"], "wavpack": ["wv"], "mlp": ["mlp"], "truehd": ["thd"], "pcm_s16le": ["wav", "w64"], "pcm_s24le": ["wav", "mov"], "pcm_f32le": ["wav", "mov"], "s302m": ["ts"]}.get(c, []))
        e = ff("-i", W + "/s.nut", "-c:a", c, *o, *extra, W + "/o." + cont); log.append(f"{c} {o} {f} {extra} {rate} {ch} {src} {cont}")
        if e.returncode: return "refused", None, log + [e.stderr[-300:]]
        a = subprocess.run([F, "-v", "error", "-i", W + "/s.nut", *dec, "-"], capture_output=True).stdout; z = subprocess.run([F, "-v", "error", "-i", W + "/o." + cont, *dec, "-"], capture_output=True); b = z.stdout
        if a != b and len(b) >= len(a) and b[:len(a)] == a and c in ("mlp", "truehd", "s302m", "pcm_bluray", "pcm_dvd"): return "ok", None, log
        if a != b: i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), -1); return "BAD", f"{c} {f}: {'bytes differ' if len(a) == len(b) else 'length differs'}", log + [f"{len(a)} {len(b)} first {i}", z.stderr.decode()[-300:]]
        return "ok", None, log
    c = R.choice(list(V)); o = R.choice(V[c]); pf = info(c)[0]
    if not pf: return "none", None, log
    p = R.choice(pf); w, h = R.choice([(64, 48), (352, 288), (128, 96), (720, 576), (1280, 64), (176, 144), (33, 17), (16, 16), (130, 70)]); n = R.choice([1, 3, 9]); src = R.choice([f"testsrc2=s={w}x{h}", f"testsrc2=s={w}x{h},noise=alls=60:allf=t", f"color=s={w}x{h}", f"nullsrc=s={w}x{h},geq=random(1)*255:128:128", f"mandelbrot=s={w}x{h}", f"testsrc2=s={w}x{h},format=rgba,colorchannelmixer=aa=0.4"])
    x = ff("-f", "lavfi", "-i", src, "-frames:v", n, "-pix_fmt", p, "-c:v", "rawvideo", W + "/s.nut")
    if x.returncode: return "refused", None, [p + x.stderr[-200:]]
    cont = R.choice(["nut", "nut", "mkv", "avi", "mov"]); th = R.choice([[], ["-threads", "1"], ["-threads", "4"], ["-thread_type", "slice", "-threads", "4"], ["-flags", "+global_header"]]); log.append(f"{c} {o} {p} {w}x{h} {n} {src} {cont} {th}")
    e = ff("-i", W + "/s.nut", "-c:v", c, *o, *th, "-pix_fmt", p, "-fps_mode", "passthrough", W + "/o." + cont)
    if e.returncode in (99,) or e.returncode < 0: return "BAD", f"{c} {p}: encoder died or hangs", log + [e.stderr[-300:]]
    if e.returncode: return "refused", None, log + [e.stderr[-300:]]
    dt = R.choice([[], ["-threads", "1"], ["-threads", "4"]]); a, _ = md5("-i", W + "/s.nut", "-pix_fmt", p, "-fps_mode", "passthrough"); b, er = md5(*dt, "-i", W + "/o." + cont, "-pix_fmt", p, "-fps_mode", "passthrough"); pr = subprocess.run([F, "-hide_banner", "-i", W + "/o." + cont], capture_output=True, text=True).stderr; q = re.search(r"Video: \S+.*?, (\w+)[(,]", pr); q = q and q[1]
    if a != b: return "BAD", f"{c} {p}->{q}: {'frames differ' if len(a) == len(b) else f'{len(b)} frames of {len(a)}'}", log + [er[-300:], str([x == y for x, y in zip(a, b)])]
    return "ok", None, log
if SHOW:
    for s in SHOW: print("=====", s, *round_(s, True), sep="\n")
    sys.exit()
end = time.time() + SECS; s = SEED; C = {}; T = {}; rf = {}
while time.time() < end:
    k, b, l = round_(s); T[k] = T.get(k, 0) + 1
    if b: C.setdefault(b, []).append(s)
    s += 1
print("rounds", s - SEED, T)
for k, v in sorted(C.items(), key=lambda a: -len(a[1]))[:60]: print(len(v), k, v[:4])
import shutil; shutil.rmtree(W, ignore_errors=True)
