# hand_over.py HOW SIZE ROUNDS [fsync] [close] [cache=none] [pause=2] : machine A locks a file, writes a new version, unlocks, and only THEN tells B.
# B opens the file, locks it and reads. Rule: B must see A's version. HOW: samba, ksmbd or nfs.
import json, os, subprocess, sys, time
how, size, rounds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); extra = sys.argv[4:]; W = '/tmp/w'; B = W + '/b'; HERE = os.path.dirname(os.path.abspath(__file__))
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {W}/m1 {W}/m2; truncate -s 600M {W}/disk; mkfs.ext4 -q -F {W}/disk; mount -o loop {W}/disk {B}; mkdir {B}/share; chmod -R 777 {B}/share; ip link set lo up')
for i in (1, 2): must(f'ip netns add c{i}; ip link add v{i} type veth peer name e0 netns c{i}; ip addr add 10.9.{i}.1/24 dev v{i}; ip link set v{i} up; ip -n c{i} addr add 10.9.{i}.2/24 dev e0; ip -n c{i} link set e0 up; ip -n c{i} link set lo up')
if how == 'nfs':
    srv = open(os.path.dirname(os.path.abspath(__file__)) + '/../nfs-on-btrfs-nobody-saves/server.sh').read().replace('"127.0.0.1:$1"', '"10.9.0.0/16:$1"'); open('/tmp/server.sh', 'w').write(srv); sh(f'sh /tmp/server.sh {B} ext4'); mnt = 'mount -i -t nfs4 -o vers=4.2,addr=10.9.{i}.1,clientaddr=10.9.{i}.2 10.9.{i}.1:/share'; time.sleep(12)
else: sh(f'sh {HERE}/{how}.sh {B}/share'); mnt = 'mount -i -t cifs -o username=root,password=secret,vers=3.1.1,ip=10.9.{i}.1' + ''.join(',' + a for a in extra if a.startswith('cache=')) + ' //10.9.{i}.1/share'
open('/tmp/worker.py', 'w').write('''
import fcntl, os, sys
root = sys.argv[1]; f = None
for line in sys.stdin:
    op, name, size, v, flags = line.split(); size = int(size)
    try:
        if op == 'make': g = os.open(f'{root}/{name}', os.O_CREAT | os.O_RDWR, 0o666); os.write(g, b'version0' * (size // 8)); os.fsync(g); os.close(g); r = 'ok'
        elif op == 'write':
            f = os.open(f'{root}/{name}', os.O_RDWR); fcntl.lockf(f, fcntl.LOCK_EX); os.pread(f, 8, 0); n = os.pwrite(f, b'version1' * (size // 8), 0); assert n == size
            if 'fsync' in flags: os.fsync(f)
            fcntl.lockf(f, fcntl.LOCK_UN)
            if 'close' in flags: os.close(f); f = None
            r = 'unlocked'
        elif op == 'read':
            g = os.open(f'{root}/{name}', os.O_RDWR); fcntl.lockf(g, fcntl.LOCK_EX); d = bytearray()
            while len(d) < size:
                x = os.pread(g, size - len(d), len(d))
                if not x: break
                d += x
            fcntl.lockf(g, fcntl.LOCK_UN); os.close(g); new = sum(d[i:i+8] == b'version1' for i in range(0, len(d), 4096)); old = sum(d[i:i+8] == b'version0' for i in range(0, len(d), 4096)); r = f'{new} {old} {len(d)}'
        elif op == 'end': (os.close(f) if f is not None else 0); f = None; r = 'ok'
    except OSError as e: r = f'error {e}'.replace(chr(10), ' ')
    print(r, flush=True)
''')
P = []
for i in (1, 2):
    m = mnt.replace('{i}', str(i)); open(f'/tmp/c{i}.sh', 'w').write(f'for a in $(seq 40); do {m} {W}/m{i} 2>/dev/null && break; sleep .5; done; mountpoint -q {W}/m{i} || exit 1; exec python3 /tmp/worker.py {W}/m{i}\n')
    P.append(subprocess.Popen(['ip', 'netns', 'exec', f'c{i}', 'unshare', '--uts', 'sh', '-c', f'hostname client{i}; exec sh /tmp/c{i}.sh'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
def ask(i, op, name): P[i].stdin.write(f'{op} {name} {size} 0 {",".join(["x"] + extra)}\n'); P[i].stdin.flush(); return P[i].stdout.readline().strip()
res = {}; shown = 0
for r in range(rounds):
    n = f'f{r}'; a = ask(0, 'make', n); assert a == 'ok', a
    a = ask(0, 'write', n)                     # A: lock, write, unlock. Returned before B starts
    time.sleep(next((float(x[6:]) for x in extra if x.startswith('pause=')), 0))
    b = ask(1, 'read', n) if a == 'unlocked' else a; e = ask(0, 'end', n)
    if b[:5] == 'error': k = 'B: ' + b
    else:
        new, old, ln = map(int, b.split()); k = 'new version' if not old and ln == size else 'OLD VERSION' if not new else 'MIXED, part old and part new'
        if new and old and shown < 3: shown += 1; print(f'    mixed: {new} blocks new, {old} blocks old', flush=True)
    if e != 'ok': k += ', A at close: ' + e
    res[k] = res.get(k, 0) + 1
print(f'RESULT {how} {size} bytes {" ".join(extra)}: B read {res}', flush=True)
