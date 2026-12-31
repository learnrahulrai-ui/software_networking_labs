# records.py HOW ROUNDS [mount options or -] [records op=end|lockend|add|record] [gap] [middle] : machine B makes a file longer and closes it, then machine A changes a few bytes in the new part. What is in the file on the server?
import json, os, subprocess, sys, time
how, rounds = sys.argv[1], int(sys.argv[2]); mo = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != '-' else ''; W = '/tmp/w'; B = W + '/b'; HERE = os.path.dirname(os.path.abspath(__file__))
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {W}/m1 {W}/m2; truncate -s 300M {W}/disk; mkfs.ext4 -q -F {W}/disk; mount -o loop {W}/disk {B}; mkdir {B}/share; chmod -R 777 {B}/share; ip link set lo up')
for i in (1, 2): must(f'ip netns add c{i}; ip link add v{i} type veth peer name e0 netns c{i}; ip addr add 10.9.{i}.1/24 dev v{i}; ip link set v{i} up; ip -n c{i} addr add 10.9.{i}.2/24 dev e0; ip -n c{i} link set e0 up; ip -n c{i} link set lo up')
if how == 'nfs':
    srv = open(HERE + '/../nfs-on-btrfs-nobody-saves/server.sh').read().replace('"127.0.0.1:$1"', '"10.9.0.0/16:$1"'); open('/tmp/server.sh', 'w').write(srv); sh(f'sh /tmp/server.sh {B} ext4'); mnt = 'mount -i -t nfs4 -o vers=4.2,addr=10.9.{i}.1,clientaddr=10.9.{i}.2 10.9.{i}.1:/share'; time.sleep(12)
else: sh(f'sh {HERE}/{how}.sh {B}/share'); mnt = 'mount -i -t cifs -o username=root,password=secret,vers=3.1.1,ip=10.9.{i}.1' + (',' + mo if mo else '') + ' //10.9.{i}.1/share'
open('/tmp/worker.py', 'w').write('''
import fcntl, os, sys
for line in sys.stdin:
    op, name, off, ln, ch = line.split(); off = int(off); ln = int(ln)
    try:
        f = os.open(name, os.O_RDWR | os.O_CREAT, 0o666)
        if op == 'add':
            os.close(f); f = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666); os.write(f, ch.encode() * ln); r = 'ok'
        elif op == 'end': os.lseek(f, 0, 2); os.write(f, ch.encode() * ln); r = 'ok'
        elif op == 'lockend': fcntl.lockf(f, fcntl.LOCK_EX); os.lseek(f, 0, 2); os.write(f, ch.encode() * ln); fcntl.lockf(f, fcntl.LOCK_UN); r = 'ok'
        elif op == 'record': fcntl.lockf(f, fcntl.LOCK_EX); os.pwrite(f, ch.encode() * ln, off); fcntl.lockf(f, fcntl.LOCK_UN); r = 'ok'
        elif op == 'write': os.pwrite(f, ch.encode() * ln, off); r = 'ok'
        elif op == 'read': r = str(len(os.pread(f, 1 << 20, 0)))
        elif op == 'open': r = 'ok'
        os.close(f)
    except OSError as e: r = 'error ' + str(e)
    print(r, flush=True)
''')
P = []
for i in (1, 2):
    m = mnt.replace('{i}', str(i)); open(f'/tmp/c{i}.sh', 'w').write(f'for a in $(seq 40); do {m} {W}/m{i} 2>/dev/null && break; sleep .5; done; mountpoint -q {W}/m{i} || exit 1; cd {W}/m{i}; exec python3 /tmp/worker.py\n')
    P.append(subprocess.Popen(['ip', 'netns', 'exec', f'c{i}', 'unshare', '--uts', 'sh', '-c', f'hostname client{i}; exec sh /tmp/c{i}.sh'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
def ask(i, op, name, off=0, ln=0, ch='x'): P[i].stdin.write(f'{op} {name} {off} {ln} {ch}\n'); P[i].stdin.flush(); r = P[i].stdout.readline().strip(); assert r[:5] != 'error', r; return r
def show(d):
    out, i = [], 0
    while i < len(d):
        j = i
        while j < len(d) and d[j] == d[i]: j += 1
        out.append(f'{j - i} x {chr(d[i]) if d[i] else "ZERO"}'); i = j
    return ', '.join(out)
A, Bm = 0, 1
cases = {'A made it, B adds 9000, A changes 100': [(A, 'write', 0, 5000, 'a'), (Bm, 'write', 5000, 9000, 'b'), (A, 'write', 13500, 100, 'c')],
         'A made and read it, B adds 9000, A changes 100': [(A, 'write', 0, 5000, 'a'), (A, 'read', 0, 0, 'x'), (Bm, 'write', 5000, 9000, 'b'), (A, 'write', 13500, 100, 'c')],
         'A made it, B adds 9000, A reads, A changes 100': [(A, 'write', 0, 5000, 'a'), (Bm, 'write', 5000, 9000, 'b'), (A, 'read', 0, 0, 'x'), (A, 'write', 13500, 100, 'c')],
         'A made it, B adds 9000, 3 s pause, A changes 100': [(A, 'write', 0, 5000, 'a'), (Bm, 'write', 5000, 9000, 'b'), 3, (A, 'write', 13500, 100, 'c')],
         'A made it, B adds 9000, A adds 100': [(A, 'write', 0, 5000, 'a'), (Bm, 'write', 5000, 9000, 'b'), (A, 'write', 14000, 100, 'c')]}
def turns(gap, ln, n=6):
    st = []
    for k in range(n): st += [(k % 2, 'add', 0, ln, chr(97 + k))] + ([gap] if gap else [])
    return st
if 'log' in sys.argv: cases = {f'a log file, 6 lines of {ln} bytes, A and B in turn, {gap} s apart': turns(gap, ln) for ln in (60, 3000) for gap in (0, .3, .8, 1.5)}
if 'gap' in sys.argv: cases = {f'A made it, B adds 9000, {g} s pause, A changes 100': [(A, 'write', 0, 5000, 'a'), (Bm, 'write', 5000, 9000, 'b'), g, (A, 'write', 13500, 100, 'c')] for g in (0, .01, .05, .1, .2, .4, .7, 1.1)}
if 'append' in sys.argv: cases = {f'A >> 5000, B >> 9000, {g} s pause, A >> 100': [(A, 'add', 0, 5000, 'a'), (Bm, 'add', 0, 9000, 'b'), g, (A, 'add', 0, 100, 'c')] for g in (0, .01, .05, .1, .2, .4, .7, 1.1)}
if 'records' in sys.argv:
    cases = {}
    for op in [x[3:] for x in sys.argv if x[:3] == 'op=']:
        for g in (0, .05, .5, 1.5): cases[f'{op}: A and B add 900 bytes in turn, 12 times, {g} s apart'] = [x for k in range(12) for x in ((k % 2, op, 900 * k if op == 'record' else 0, 900, chr(97 + k)), g)]
if 'middle' in sys.argv:
    cases = {}
    for rd in (0, 1):
        for g in (0, .01, .1, .5, .9, 1.3, 2.5): cases[f'A made it{" and read it" if rd else ""}, B changes 100 bytes, {g} s later A changes 100 others'] = [(A, 'write', 0, 4000, 'a')] + ([(A, 'read', 0, 0, 'x')] if rd else []) + [(Bm, 'write', 100, 100, 'b'), g, (A, 'write', 3000, 100, 'c')]
for num, (name, steps) in enumerate(cases.items()):
    res = {}; want = bytearray()
    for s in steps:
        if isinstance(s, tuple) and s[1] in ('add', 'end', 'lockend'): want.extend(s[4].encode() * s[3])
        if isinstance(s, tuple) and s[1] in ('write', 'record'): want.extend(bytes(max(0, s[2] + s[3] - len(want)))); want[s[2]:s[2] + s[3]] = s[4].encode() * s[3]
    for r in range(rounds if not any(not isinstance(s, tuple) for s in steps) else (rounds if 'gap' in sys.argv or 'middle' in sys.argv or 'append' in sys.argv or 'records' in sys.argv else min(rounds, 5))):
        n = f'f{num}_{r}'
        for s in steps:
            if isinstance(s, tuple): ask(s[0], s[1], n, *s[2:])
            else: time.sleep(s)
        d = open(f'{B}/share/{n}', 'rb').read(); k = 'right' if d == want else 'WRONG, %d of %d bytes are zero' % (d.count(0), len(want)) if d.count(0) and len(d) == len(want) and 'records' in sys.argv else 'WRONG: ' + show(d); res[k] = res.get(k, 0) + 1
    print(f'RESULT {how} {name:62} {res}', flush=True)
