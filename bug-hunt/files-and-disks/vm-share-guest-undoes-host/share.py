# share.py ROUNDS [cache modes...] : a folder of the host is shared with a guest over 9p. The host changes files, a guest program looks or writes. Host and guest are one machine here, the server is diod.
# NINEOPT=,ignoreqv in the environment: needed since Linux 6.4, because diod gives no version numbers. MORE=1: the cases that write.
import os, subprocess, sys, time, random
rounds = int(sys.argv[1]); modes = sys.argv[2:] or ['none', 'readahead', 'mmap', 'loose']
def sh(c): p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c): r = sh(c); assert r[0] == 0, (c, r); return r[1]
H = '/tmp/host'; G = '/tmp/guest'; os.makedirs(H, exist_ok=True); os.makedirs(G, exist_ok=True)
must(f'truncate -s 300M /tmp/i; mkfs.ext4 -q -F /tmp/i; mount -o loop /tmp/i {H}; chmod 777 {H}'); os.mkdir(H + '/run')
srv = subprocess.Popen(['diod', '-f', '-n', '-l', '127.0.0.1:5640', '-e', H, '-S'], stdout=subprocess.DEVNULL, stderr=open('/tmp/diod.log', 'w')); time.sleep(2)
def line(k): return f'line {k} of the log\n'.encode()
def rd(p):
    with open(p, 'rb') as f: return f.read()
def case_tail(k, hold):
    p = f't{k}'; t = b''.join(line(j) for j in range(20)); open(f'{H}/{p}', 'wb').write(t); f = open(f'{G}/{p}', 'rb', buffering=0); assert f.read(1 << 20) == t; time.sleep(.2)
    new = b''.join(line(j) for j in range(20, 40))
    with open(f'{H}/{p}', 'ab') as h: h.write(new)
    time.sleep(1.1); os.stat(f'{G}/{p}'); os.fstat(f.fileno()); got = f.read(1 << 20); f.close(); return got, new
def case_open(k, hold):
    p = f'o{k}'; t = b'old text, 30 letters long....\n' * 100; n = b'NEW TEXT, 30 LETTERS LONG....\n' * 100; open(f'{H}/{p}', 'wb').write(t); f = open(f'{G}/{p}', 'rb', buffering=0); f.read()
    if not hold: f.close()
    time.sleep(1.1)
    with open(f'{H}/{p}', 'r+b') as h: h.write(n)
    time.sleep(1.1); got = rd(f'{G}/{p}'); f.close(); return got, n
def case_grow(k, hold):
    p = f'g{k}'; t = b'old text, 30 letters long....\n' * 100; n = t + b'one more line\n' * 100; open(f'{H}/{p}', 'wb').write(t); f = open(f'{G}/{p}', 'rb', buffering=0); f.read()
    if not hold: f.close()
    time.sleep(1.1); open(f'{H}/{p}', 'ab').write(n[len(t):]); time.sleep(1.1); got = rd(f'{G}/{p}'); f.close(); return got, n
def case_back(k, hold):
    p = f'b{k}'; open(f'{H}/{p}', 'wb').write(b'old\n' * 500); os.chmod(f'{H}/{p}', 0o666); f = open(f'{G}/{p}', 'rb', buffering=0); f.read(); 
    if not hold: f.close()
    with open(f'{G}/{p}', 'ab') as g: g.write(b'added by the guest\n' * 50)
    time.sleep(.3); got = rd(f'{H}/{p}'); f.close(); return got, b'old\n' * 500 + b'added by the guest\n' * 50
def case_log2(k, hold):
    p = f'e{k}'; t = b''.join(line(j) for j in range(20)); open(f'{H}/{p}', 'wb').write(t); os.chmod(f'{H}/{p}', 0o666); f = open(f'{G}/{p}', 'rb', buffering=0); f.read()
    if not hold: f.close()
    time.sleep(.3); add = b''.join(line(j) for j in range(20, 40)); open(f'{H}/{p}', 'ab').write(add); time.sleep(1.2)
    sh(f'echo "a line of the guest" >> {G}/{p}'); time.sleep(.5); f.close(); os.sync(); time.sleep(.3); return rd(f'{H}/{p}'), t + add + b'a line of the guest\n'
def case_conf(k, hold):
    p = f'h{k}'; t = b''.join(b'setting%02d = old\n' % j for j in range(50)); open(f'{H}/{p}', 'wb').write(t); os.chmod(f'{H}/{p}', 0o666); f = open(f'{G}/{p}', 'rb', buffering=0); f.read()
    if not hold: f.close()
    time.sleep(1.1); n = t.replace(b'setting10 = old', b'setting10 = NEW')
    with open(f'{H}/{p}', 'r+b') as h: h.write(n)
    time.sleep(1.2)
    with open(f'{G}/{p}', 'r+b', buffering=0) as g: g.seek(t.index(b'setting40 = old')); g.write(b'setting40 = GST')
    time.sleep(.5); f.close(); os.sync(); time.sleep(.3); return rd(f'{H}/{p}'), n.replace(b'setting40 = old', b'setting40 = GST')
def case_realtail(k, hold):
    p = f'r{k}'; t = b''.join(line(j) for j in range(20)); open(f'{H}/{p}', 'wb').write(t); out = open('/tmp/tail.out', 'wb'); q = subprocess.Popen(['tail', '---disable-inotify', '-s', '0.3', '-n', '+1', '-f', f'{G}/{p}'], stdout=out, stderr=subprocess.STDOUT); time.sleep(1.5); w = t
    for j in range(20, 30): open(f'{H}/{p}', 'ab').write(line(j)); w += line(j); time.sleep(.4)
    time.sleep(1.5); q.kill(); q.wait(); out.close(); return rd('/tmp/tail.out'), w
def say(got, want): return 'right' if got == want else f'{got.count(0)} zero bytes of {len(got)}' if 0 in got else 'nothing' if not got else 'old text' if len(got) == len(want) or want.startswith(got) or got[:20] == b'old text, 30 letters' else 'the edit of the host is gone' if b'setting10 = old' in got else f'wrong, {len(got)} of {len(want)} bytes'
for m in modes:
    r = sh(f'mount -t 9p -n 127.0.0.1 {G} -o trans=tcp,port=5640,version=9p2000.L,aname={H},cache={m},access=user,msize=65536' + os.environ.get('NINEOPT', ''))
    if r[0]: print('RESULT mount', m, r, open('/tmp/diod.log').read()[-300:]); continue
    for name, c, hold in ([('the program tail -f, the host adds 10 lines, one every 0.4 s', case_realtail, 1), ('host adds 20 lines, then the guest adds one; a guest program holds the file open. The file on the host', case_log2, 1), ('the same, nobody holds it', case_log2, 0), ('host edits setting 10, then the guest edits setting 40; a guest program holds it open. The file on the host', case_conf, 1), ('the same, nobody holds it', case_conf, 0)] if os.environ.get('MORE') else [('tail -f, the host adds 20 lines', case_tail, 1), ('same size, new text; a guest program holds the file open, another opens it', case_open, 1), ('the same, nobody holds it', case_open, 0), ('longer; one holds it open, another opens it', case_grow, 1), ('the same, nobody holds it', case_grow, 0), ('the guest adds lines, the host reads', case_back, 1)]):
        res = {}
        for k in range(rounds): x = say(*c(f'{m}{k}{c.__name__}{hold}', hold)); res[x] = res.get(x, 0) + 1
        print(f'RESULT {os.uname().release} cache={m:9} {name:75} {res}', flush=True)
    must(f'umount {G}')
srv.kill()
