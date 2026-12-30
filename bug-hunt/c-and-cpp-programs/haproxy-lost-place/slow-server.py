import asyncio,sys
# servers that hold each request for HOLD seconds, and count the ones running at the same time
HOLD=float(sys.argv[1]); PORTS=[int(p) for p in sys.argv[2:]]
now={p:0 for p in PORTS}; peak=dict(now)
async def h(r,w,p):
    try:
        await r.readuntil(b"\r\n\r\n"); now[p]+=1; peak[p]=max(peak[p],now[p])
        await asyncio.sleep(HOLD); w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\nConnection: close\r\n\r\nok\n"); await w.drain()
        now[p]-=1
    except Exception: pass
    w.close()
async def main():
    for p in PORTS: await asyncio.start_server(lambda r,w,p=p:h(r,w,p),"127.0.0.1",p)
    while 1: await asyncio.sleep(3600)
asyncio.run(main())
