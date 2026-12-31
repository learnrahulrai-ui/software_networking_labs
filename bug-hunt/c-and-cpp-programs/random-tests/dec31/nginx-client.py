import asyncio, gzip, hashlib, random, re, sys, time, collections, os, zlib
from origin import body
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); C = collections.Counter(); X = {}; N = 0; G = collections.Counter()
for i in range(12):
    n = [0, 1, 50, 5000, 5120, 5121, 15000, 70000, 200000, 16384, 4096, 300][i]; open(f"www/f{i}n{n}", "wb").write(body(f"/f{i}n{n}"))
FL = ["etag", "weak", "lm", "nocache", "age", "chunk", "close", "gz", "vary", "norange", "slow", "404", "early"]
async def req(R):
    loc = R.choice(["plain", "lock", "slice", "gz", "gun", "sub", "h2", "h2n", "nb", "min", "aio"]); 
    if loc[0:2] == "h2": p = "/" + R.choice(os.listdir("www")); F = set()
    else:
        Q = random.Random(R.randrange(60) + SEED * 1000); n = Q.choice([0, 1, 50, 5000, 5120, 5121, 10240, 15000, 70000, 200000]); F = set(Q.sample(FL, Q.choice([0, 1, 2, 3, 4]))); 
        if loc == "slice": F -= {"norange", "chunk", "404", "gz", "vary", "early"}
        p = f"/{Q.randrange(9)}n{n}" + "".join("_" + f for f in sorted(F))
    H = {}; me = R.choice(["GET"] * 6 + ["HEAD"]); lang = R.choice(["", "de", "fr"]); H["X-Lang"] = lang if lang else "none"; b = body(p, H["X-Lang"] if "vary" in F else ""); 
    if loc == "sub": b = b.replace(b"QQQ", b"WWWWW")
    if R.random() < .4: H["Accept-Encoding"] = "gzip"
    k = R.random(); L = len(b)
    if k < .15: H["Range"] = f"bytes={R.randrange(max(1, L + 5))}-"
    elif k < .3: a = R.randrange(max(1, L)); H["Range"] = f"bytes={a}-{a + R.choice([0, 10, 5119, 5120, 99999])}"
    elif k < .35: H["Range"] = f"bytes=-{R.choice([1, 100, 5120])}"
    elif k < .42: H["Range"] = f"bytes=0-{R.randrange(100)},{R.randrange(100, 9000)}-"
    if R.random() < .15: H["If-Modified-Since"] = R.choice(["Wed, 01 Jan 2020 00:00:00 GMT", "Mon, 01 Jan 2018 00:00:00 GMT"])
    if R.random() < .1: H["If-None-Match"] = '"zz"'
    if "Range" in H and R.random() < .2: H["If-Range"] = '"zz"'
    ka = R.choice([1, 1, 2]); r, w = await asyncio.open_connection("127.0.0.1", 8088); res = None
    try:
        for _ in range(ka):
            w.write((f"{me} /{loc}{p} HTTP/1.1\r\nHost: x\r\n" + "".join(f"{a}: {v}\r\n" for a, v in H.items()) + "\r\n").encode()); await w.drain()
            if R.random() < .06: await r.read(R.choice([1, 100, 5000])); w.close(); return None
            while True:
                st = await asyncio.wait_for(r.readline(), 8); st = int(st.split()[1]); h = {}
                while (x := await r.readline()) not in (b"\r\n", b""): a, v = x.decode("latin1").split(":", 1); h[a.lower()] = v.strip()
                if st >= 200: break
            if me == "HEAD" or st == 304: d = b""
            elif h.get("transfer-encoding") == "chunked":
                d = b""
                while (z := int(await r.readline(), 16)): d += await r.readexactly(z); await r.readline()
                await r.readline()
            elif "content-length" in h: d = await asyncio.wait_for(r.readexactly(int(h["content-length"])), 8)
            else: d = await r.read()
            G[st] += 1; enc = h.get("content-encoding"); tag = f"{loc} {me} {st}"; q = b if not enc else None
            if enc and "Accept-Encoding" not in H: res = "gzip sent to one who did not ask"
            elif st == 200:
                if me == "GET":
                    x = gzip.decompress(d) if enc else d
                    if x != b: res = f"wrong body, {'cut' if b.startswith(x) else 'other'}"
                elif "content-length" in h and not enc and int(h["content-length"]) != L: res = "HEAD: wrong length"
                if "404" in F: res = "200 for a 404"
                if "Range" in H and "If-Range" not in H and L > 5 and me == "GET" and loc in ("plain", "aio") and h.get("accept-ranges") == "bytes" and "," not in H["Range"]: pass
            elif st == 206 and me == "GET":
                full = b if not enc else None
                if h.get("content-type", "").startswith("multipart"):
                    bo = h["content-type"].split("boundary=")[1]
                    for part in d.split(b"\r\n--" + bo.encode())[1:-1]:
                        hh, pd = part.split(b"\r\n\r\n", 1); m = re.search(rb"bytes (\d+)-(\d+)/(\d+)", hh); a, z, t = map(int, m.groups())
                        if full is not None and (pd != full[a:z + 1] or t != L): res = "multipart: wrong part"
                else:
                    a, z, t = map(int, re.match(r"bytes (\d+)-(\d+)/(\d+)", h["content-range"]).groups())
                    if z - a + 1 != len(d): res = "206: length and range differ"
                    elif full is not None and (d != full[a:z + 1] or t != L): res = f"206: wrong bytes{' total' if t != L else ''}"
            elif st == 304 and not (H.get("If-Modified-Since", "").startswith("Wed, 01 Jan 2020") or loc[:2] == "h2"): res = "304 without a reason"
            elif st == 404 and "404" not in F: res = "404 for a good page"
            elif st >= 500: res = f"error {st}"
            elif st == 416 and "Range" in H and L and not H["Range"].startswith("bytes=-") and int(re.search(r"=(\d+)", H["Range"])[1]) < L and "," not in H["Range"]: res = "416 for a good range"
            if res: return f"{loc}: {res}", (tag, p, H, h, len(d), L)
    except (asyncio.IncompleteReadError, ConnectionError) as x: return f"{loc}: connection ended early", (me, p, H, str(x))
    except asyncio.TimeoutError: return f"{loc}: stuck", (me, p, H)
    finally: w.close()
async def main():
    global N; end = time.time() + SECS; R0 = random.Random(SEED)
    async def one():
        global N
        while time.time() < end:
            N += 1; r = await req(random.Random(R0.random()))
            if r: C[r[0]] += 1; X.setdefault(r[0], r[1])
    await asyncio.gather(*[one() for _ in range(12)])
asyncio.run(main()); print("requests", N, dict(G))
for k, v in C.most_common(20): print(v, k, str(X[k])[:420])
