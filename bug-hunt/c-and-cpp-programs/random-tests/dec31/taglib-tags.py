import sys, os, random, subprocess, hashlib, time, re, shutil
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); OP = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else os.path.abspath("op"); W = f"/dev/shm/tl{os.getpid()}"; os.makedirs(W); C = {}; FF = "/usr/bin/ffmpeg"; NF = "ffmpeg"
def run(*a, **k): return subprocess.run([str(x) for x in a], capture_output=True, **k)
FM = {"mp3": ["libmp3lame"], "m4a": ["aac", "alac"], "ogg": ["libvorbis", "flac"], "opus": ["libopus"], "flac": ["flac"], "wav": ["pcm_s16le", "pcm_s24le"], "aiff": ["pcm_s16be"], "wv": ["wavpack"], "tta": ["tta"],
      "mka": ["libopus", "flac", "libvorbis", "aac"], "mkv": ["libopus", "aac"], "webm": ["libopus"], "wma": ["wmav2"], "mp4": ["aac"], "mov": ["aac"], "oga": ["flac"]}
KEYS = ["TITLE", "ARTIST", "ALBUM", "COMMENT", "GENRE", "DATE", "TRACKNUMBER", "DISCNUMBER", "ALBUMARTIST", "COMPOSER", "LYRICS", "BPM", "COPYRIGHT", "MOOD", "ISRC", "REPLAYGAIN_TRACK_GAIN", "MYOWN", "PERFORMER", "TITLESORT", "LANGUAGE", "RELEASEDATE", "ORIGINALDATE", "COMPILATION", "URL", "ENCODEDBY", "SUBTITLE", "LABEL", "GROUPING", "WORK"]
def val(R, k):
    if k in ("TRACKNUMBER", "DISCNUMBER"): return R.choice(["3", "3/12", "1"])
    if k == "BPM": return "120"
    if k in ("DATE", "RELEASEDATE", "ORIGINALDATE"): return R.choice(["1999", "2003-04-05"])
    if k == "COMPILATION": return "1"
    n = R.choice([1, 5, 12, 40, 200, 1500, 5000, 70000] if k in ("LYRICS", "COMMENT", "MYOWN") else [1, 5, 12, 40, 120])
    s = "".join(R.choice("abcdefgh ijkl mnop ABC 123 .,-é日ü") for _ in range(n)).strip() or "x"
    if R.random() < .15 and n < 200: s += "|" + "".join(R.choice("abcdef") for _ in range(4))
    return s
def content(f):
    o = run(NF, "-v", "error", "-i", f, "-map", "0:a?", "-map", "0:V?", "-c", "copy", "-f", "streamhash", "-hash", "md5", "-"); o2 = run(FF, "-v", "error", "-i", f, "-map", "0:a:0", "-f", "s16le", "-"); return re.sub(r', S=.*', '', o.stdout.decode()), hashlib.md5(o2.stdout).hexdigest(), len(o2.stdout), (o.stderr + o2.stderr).decode()[-300:]
def seek(f, t): o = run(NF, "-v", "error", "-ss", t, "-i", f, "-map", "0:a:0", "-c", "copy", "-frames:a", 3, "-f", "framemd5", "-"); return "\n".join(l.split(",")[-1] for l in o.stdout.decode().split("\n") if l and l[0] != "#")
def get(f): return {l.split("=", 1)[0]: l.split("=", 1)[1] for l in run(OP, f, "get").stdout.decode("utf8", "replace").split("\n") if "=" in l and not l.startswith(("PIC", "LEN", "UNS"))}, [l for l in run(OP, f, "get").stdout.decode("utf8", "replace").split("\n") if l.startswith("PIC")]
for i in range(3): run(FF, "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={64*(i+1)*4}x{48*4*(i+1)}", "-frames:v", 1, f"{W}/p{i}.jpg")
def one(seed):
    R = random.Random(seed); ext = R.choice(list(FM)); c = R.choice(FM[ext]); f = f"{W}/f.{ext}"; d = R.choice([.3, 2, 7, 20]); log = [(ext, c, d)]
    src = f"anoisesrc=d={d}:c=pink:seed={seed % 1000}:r=48000"; A = []; meta = []
    if R.random() < .6:
        for k in R.sample(["title", "artist", "album", "comment", "genre", "date", "lyrics", "composer", "mykey"], R.randrange(1, 6)): meta += ["-metadata", f"{k}=orig {k} {R.randrange(100)}"]
    vid = ext in ("mkv", "mp4", "mov") and R.random() < .6; opt = []
    if ext in ("m4a", "mp4", "mov"): opt = R.choice([[], ["-movflags", "+faststart"], ["-movflags", "+frag_keyframe+empty_moov"], ["-movflags", "+use_metadata_tags"]])
    if ext == "mp3": opt = R.choice([[], ["-id3v2_version", "3"], ["-write_id3v1", "1"], ["-id3v2_version", "0"], ["-write_apetag", "1"] if 0 else []])
    if ext in ("mka", "mkv", "webm"): opt = R.choice([[], ["-reserve_index_space", "5000"], ["-cues_to_front", "1"], ["-live", "1"] if ext == "webm" else [], ["-cluster_time_limit", "500"]])
    run(FF, "-v", "error", "-y", "-f", "lavfi", "-i", src, *(["-f", "lavfi", "-i", f"testsrc2=d={d}:s=160x120:r=10"] if vid else []), "-c:a", c, *(["-c:v", "libx264"] if vid else []), *meta, *opt, "-strict", "-2", f); log.append((opt, meta, vid))
    if ext in ("mka", "mkv", "webm") and R.random() < .5:
        run("mkvmerge", "-q", "-o", f + "2", *(["--webm"] if ext == "webm" else []), *R.choice([[], ["--cluster-length", "500ms"], ["--no-cues"], ["--title", "seg title"], ["--attach-file", W + "/p0.jpg"] if ext != "webm" else []]), f)
        if os.path.exists(f + "2"): os.replace(f + "2", f); log.append("mkvmerge")
    if not os.path.exists(f) or os.path.getsize(f) < 200: return "none", ext, log
    c0 = content(f); ts = [round(d * x, 2) for x in (.3, .8)]; s0 = [seek(f, t) for t in ts]; m0, p0 = get(f); want = dict(m0); wp = p0
    for st in range(R.randrange(1, 7)):
        k = R.random()
        if k < .55:
            a = []
            for key in R.sample(KEYS, R.randrange(1, 5)): a += [key, val(R, key)]
            o = run(OP, f, "set", *a); L = ("set", [x[:20] + f"~{len(x)}" for x in a]); u = {a[i]: a[i + 1] + "|" for i in range(0, len(a), 2)}
        elif k < .7: key = R.choice(list(want) or ["TITLE"]); o = run(OP, f, "del", key); L = ("del", key); u = {key: None}
        elif k < .8: o = run(OP, f, "tag", *(z := R.choice([("title", "T2"), ("artist", "A2"), ("genre", "Rock"), ("comment", "C2")]))); L = ("tag",) + z; u = {z[0].upper(): z[1] + "|"}
        elif k < .92: o = run(OP, f, "pic", z := f"{W}/p{R.randrange(3)}.jpg"); L = ("pic", z[-6:]); u = {}; wp = "new" if b"nopic" not in o.stdout else wp
        else: o = run(OP, f, "nopic"); L = ("nopic",); u = {}; wp = []
        log.append((L, o.returncode, o.stdout.decode()[:60]))
        if o.returncode: return "refused", ext, log
        c1 = content(f); m, p = get(f)
        if c1[:3] != c0[:3]: return "BAD", ext + ": sound changed", log + [c0, c1]
        s1 = [seek(f, t) for t in ts]
        if s1 != s0: return "BAD", ext + ": seek changed", log + [s0, s1]
        lost = [k for k in want if k not in m and k not in u]; ch = [k for k in want if k in m and k not in u and m[k] != want[k]]
        if lost and ext != "wav": return "BAD", ext + ": other tag lost", log + [lost]
        if ch and set(ch) != {"COMMENT"}: return "BAD", ext + ": other tag changed", log + [(k, want[k][:60], m[k][:60]) for k in ch]
        bad = [k for k, v in u.items() if v and m.get(k) != v and "rejected" not in o.stdout.decode()]
        if bad: return "WARN", ext + ": written differs " + bad[0], log + [(u[bad[0]][:60], str(m.get(bad[0]))[:60])]
        if wp == [] and p or (wp not in ([], "new") and p != wp): return "BAD", ext + ": picture", log + [wp, p]
        want = m; wp = p
    return "ok", ext, log
if len(sys.argv) > 4: print(one(int(sys.argv[4]))); shutil.rmtree(W); sys.exit()
T = time.time(); n = 0; ex = {}
while time.time() - T < SECS:
    s = SEED + n; n += 1; r, k, l = one(s); C[r] = C.get(r, 0) + 1
    if r != "ok": ex.setdefault((r, k), []).append(s)
print("rounds", n, C)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print(len(v), *k, v[:4])
shutil.rmtree(W)
