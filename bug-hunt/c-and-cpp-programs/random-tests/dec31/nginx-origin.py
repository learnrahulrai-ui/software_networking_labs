import asyncio, gzip, hashlib, random, re
def body(p, lang="", ver=0):
    R = random.Random(p + "|" + lang + "|" + str(ver)); m = re.search(r"n(\d+)", p); n = int(m[1]) if m else 100
    b = b""
    while len(b) < n: b += b"%s:%d:%s;" % (p.encode(), len(b), R.choice([b"QQQ", b"QQ", b"abcdefg", b"0123456789" * 9]))
    return b[:n]
async def h(r, w):
    try:
        while True:
            l = await r.readline()
            if not l: break
            me, p, _ = l.decode("latin1").split(" ", 2); H = {}
            while (x := await r.readline()) not in (b"\r\n", b""): k, v = x.decode("latin1").split(":", 1); H[k.lower()] = v.strip()
            p = "/" + p.split("/", 1)[1]; F = set(re.findall(r"_([a-z0-9]+)", p)); lang = H.get("x-lang", "") if "vary" in F else ""; b = body(p, lang); ae = "gzip" in H.get("accept-encoding", ""); e = []
            if "gz" in F and ae: b = gzip.compress(b, mtime=0); e.append("Content-Encoding: gzip")
            if "gz" in F: e.append("Vary: Accept-Encoding")
            if "vary" in F: e.append("Vary: X-Lang")
            et = '"' + hashlib.md5(b).hexdigest()[:8] + '"'; 
            if "etag" in F: e.append("ETag: " + et)
            if "weak" in F: et = "W/" + et; e.append("ETag: " + et)
            if "lm" in F: e.append("Last-Modified: Wed, 01 Jan 2020 00:00:00 GMT")
            if "nocache" in F: e.append("Cache-Control: no-cache")
            if "age" in F: e.append("Cache-Control: max-age=1")
            st, out = "200 OK", b
            if "404" in F: st, out = "404 Not Found", b
            elif ("etag" in F or "weak" in F) and H.get("if-none-match") == et or ("lm" in F and "if-none-match" not in H and H.get("if-modified-since", "").startswith("Wed, 01 Jan 2020")): st, out = "304 Not Modified", None
            elif "range" in H and "norange" not in F and (m := re.fullmatch(r"bytes=(\d+)-(\d*)", H["range"])):
                a, z = int(m[1]), min(int(m[2] or len(b)), len(b) - 1)
                if a >= len(b): st, out = "416 Range", b""; e.append(f"Content-Range: bytes */{len(b)}")
                elif H.get("if-range") in (None, et): st, out = "206 Partial Content", b[a:z + 1]; e.append(f"Content-Range: bytes {a}-{z}/{len(b)}")
            if "early" in F and out is not None: w.write(b"HTTP/1.1 103 Early Hints\r\nLink: </a.css>; rel=preload\r\n\r\n"); await w.drain(); await asyncio.sleep(.003)
            ch = "chunk" in F and out is not None; o = "HTTP/1.1 " + st + "\r\n" + "".join(x + "\r\n" for x in e) + "Content-Type: text/plain\r\n" + ("Transfer-Encoding: chunked\r\n" if ch else "" if out is None else f"Content-Length: {len(out)}\r\n") + ("Connection: close\r\n" if "close" in F else "") + "\r\n"
            w.write(o.encode())
            if out is not None and me != "HEAD":
                q = 3000 if "slow" in F else 1 << 20
                for i in range(0, len(out), q):
                    c = out[i:i + q]; w.write(b"%x\r\n%s\r\n" % (len(c), c) if ch else c); await w.drain()
                    if "slow" in F: await asyncio.sleep(.004)
                if ch: w.write(b"0\r\n\r\n")
            await w.drain()
            if "close" in F or H.get("connection") == "close": break
    except (ConnectionError, ValueError, IndexError): pass
    w.close()
async def main():
    s = await asyncio.start_server(h, "127.0.0.1", 9001, backlog=500); await s.serve_forever()
if __name__ == "__main__": asyncio.run(main())
