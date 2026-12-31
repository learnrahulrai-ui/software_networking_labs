# host and guest change the same file, one after the other. Rule: whoever looks next sees it. random_steps.py SECONDS SEED
import mmap, os, random, subprocess, sys, time
secs, seed = float(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed)
def sh(c): p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c): r = sh(c); assert r[0] == 0, (c, r); return r[1]
H = '/tmp/host'; G = '/tmp/guest'; os.makedirs(H, exist_ok=True); os.makedirs(G, exist_ok=True)
must(f'truncate -s 200M /tmp/i; mkfs.ext4 -q -F /tmp/i; mount -o loop /tmp/i {H}; chmod 777 {H}; mount -t vboxsf -o ttl=0 share {G}')
f = 'x'; M = bytearray(b'start\n'); open(f'{H}/{f}', 'wb').write(M); t0 = time.time(); n = 0; bad = {}; hist = []; held = None
def data(k): return bytes(R.getrandbits(7) | 1 for _ in range(k))
while time.time() - t0 < secs:
    side = R.choice('HG'); root = H if side == 'H' else G; op = R.choice(['write', 'append', 'trunc', 'mmapw', 'read', 'read', 'mmapr', 'stat', 'rewrite', 'hold']); n += 1; e = [side, op]; got = want = None
    if side == 'H': time.sleep(.004)   # another date than the last one
    try:
        if op == 'write': o = R.randrange(0, len(M) + 1); d = data(R.choice([1, 100, 5000])); fd = os.open(f'{root}/{f}', os.O_RDWR); os.pwrite(fd, d, o); os.close(fd); M[o:o + len(d)] = d; e += [o, len(d)]
        elif op == 'append': d = data(R.choice([1, 100, 5000])); fd = os.open(f'{root}/{f}', os.O_WRONLY | os.O_APPEND); os.write(fd, d); os.close(fd); M += d; e += [len(d)]
        elif op == 'trunc': k = R.randrange(0, len(M) + 1) if len(M) > 40000 or R.random() < .6 else len(M) + R.choice([10, 5000]); os.truncate(f'{root}/{f}', k); M = M[:k] + bytes(max(0, k - len(M))); e += [k]
        elif op == 'rewrite': d = data(R.choice([20, 3000, 9000])); open(f'{root}/{f}', 'wb').write(d); M = bytearray(d); e += [len(d)]
        elif op == 'mmapw' and len(M) > 10:
            o = R.randrange(0, len(M) - 5); d = data(5); fd = os.open(f'{root}/{f}', os.O_RDWR); m = mmap.mmap(fd, len(M)); m[o:o + 5] = d; m.flush(); m.close(); os.close(fd); M[o:o + 5] = d; e += [o, 5]
        elif op == 'read': got = open(f'{root}/{f}', 'rb').read(); want = bytes(M)
        elif op == 'mmapr' and len(M): fd = os.open(f'{root}/{f}', os.O_RDONLY); m = mmap.mmap(fd, 0, prot=mmap.PROT_READ); got = m[:]; m.close(); os.close(fd); want = bytes(M)
        elif op == 'stat': got = os.stat(f'{root}/{f}').st_size; want = len(M)
        elif op == 'hold' and side == 'G': os.close(held) if held else None; held = None if held else os.open(f'{G}/{f}', os.O_RDWR)
    except Exception as x: got, want = repr(x), 'no error'
    hist.append(tuple(e))
    if got != want:
        k = f'{side} {op}' + (', a guest program holds it' if held else ''); 
        if k not in bad: 
            d0 = next((i for i in range(min(len(got), len(want))) if got[i] != want[i]), min(len(got), len(want))) if isinstance(got, bytes) else 0
            print('RESULT first', k, 'after', hist[-5:], (len(got), len(want), 'first difference at', d0, got[d0:d0 + 8], want[d0:d0 + 8]) if isinstance(got, bytes) else (got, want), flush=True)
        bad[k] = bad.get(k, 0) + 1
    if open(f'{H}/{f}', 'rb').read() != bytes(M):
        k = f'host file wrong after {side} {op}' + (', a guest program holds it' if held else ''); g = open(f'{H}/{f}', 'rb').read()
        if k not in bad: d0 = next((i for i in range(min(len(g), len(M))) if g[i] != M[i]), min(len(g), len(M))); print('RESULT first', k, hist[-5:], len(g), len(M), d0, flush=True)
        bad[k] = bad.get(k, 0) + 1; M = bytearray(g)
print('RESULT', n, 'steps, wrong:', bad, flush=True)
