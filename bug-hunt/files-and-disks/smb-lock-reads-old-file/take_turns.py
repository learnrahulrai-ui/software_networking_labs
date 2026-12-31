# take_turns.py HOW SECONDS SEED [PROGRAMS PER MACHINE] : two machines, one program each, take turns on one file with a waiting write lock (fcntl), over ksmbd|samba|nfs
import os, subprocess, sys, threading, time
how, secs, seed = sys.argv[1], float(sys.argv[2]), sys.argv[3]; per = int(sys.argv[4]) if len(sys.argv) > 4 else 1; W = '/tmp/w'; B = W + '/b'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {W}/m1 {W}/m2; truncate -s 100M {W}/disk; mkfs.ext4 -q -F {W}/disk; mount -o loop {W}/disk {B}; mkdir {B}/share; printf 00000000 > {B}/share/n; chmod -R 777 {B}/share; ip link set lo up')
open('/tmp/worker.py', 'w').write('''
import fcntl, os, random, sys, time
FMT = b'%d' if 'grow' in sys.argv else b'%08d'
K = open('/dev/kmsg', 'w', buffering=1) if 'trace' in sys.argv else None
def k(x):
    if K: K.write('LK ' + name + ' ' + x + chr(10))
p, name, secs, R = sys.argv[1], sys.argv[2], float(sys.argv[3]), random.Random(sys.argv[4]); t0 = time.time(); n = 0
while time.time() - t0 < secs:
    f = os.open(p, os.O_RDWR); print('W', name, n, flush=True)
    try: fcntl.lockf(f, fcntl.LOCK_EX); k('GOT THE LOCK')
    except OSError as e: print('E', name, e, flush=True); os.close(f); time.sleep(.01); continue
    try:
        raw = os.pread(f, 20, 0); t1 = time.time(); k('read ' + str(raw)); v = int(raw.replace(b'\\0', b'') or b'-1'); (print('Z', name, raw, flush=True) if b'\\0' in raw or len(raw) not in (1, 2, 3, 4, 8) else 0); time.sleep(R.choice([0, .001, .01])); os.pwrite(f, FMT % (v + 1), 0); n += 1; t2 = time.time(); k('wrote %d' % (v + 1)); (os.fsync(f) if 'fsync' in sys.argv else None)
        k('unlocks'); fcntl.lockf(f, fcntl.LOCK_UN); k('unlocked, closes'); os.close(f); k('closed'); print('D', name, n, v, f'{t1:.4f} {t2:.4f} {time.time():.4f}', flush=True); time.sleep(R.choice([0, .001, .01]))
    except OSError as e: k('ERROR ' + str(e)); raise
print('S', name, n, flush=True)
''')
for i in (1, 2): must(f'ip netns add c{i}; ip link add v{i} type veth peer name e0 netns c{i}; ip addr add 10.9.{i}.1/24 dev v{i}; ip link set v{i} up; ip -n c{i} addr add 10.9.{i}.2/24 dev e0; ip -n c{i} link set e0 up; ip -n c{i} link set lo up')
if how == 'nfs':
    srv = open(os.path.dirname(os.path.abspath(__file__)) + '/../nfs-on-btrfs-nobody-saves/server.sh').read().replace('"127.0.0.1:$1"', '"10.9.0.0/16:$1"'); open('/tmp/server.sh', 'w').write(srv); sh(f'sh /tmp/server.sh {B} ext4'); mnt = 'mount -i -t nfs4 -o vers=4.2,addr=10.9.{i}.1,clientaddr=10.9.{i}.2 10.9.{i}.1:/share'; time.sleep(12)
else: sh(f'sh {os.path.dirname(os.path.abspath(__file__))}/{how}.sh {B}/share'); mnt = 'mount -i -t cifs -o username=root,password=secret,vers=3.1.1,ip=10.9.{i}.1' + ''.join(',' + a for a in sys.argv if a.startswith('cache=')) + ' //10.9.{i}.1/share'
state, end, err, done = {}, {}, 0, {}; turns = []
def pump(p):
    global err
    for l in p.stdout:
        f = l.split()
        if not f: continue
        if f[0] == 'Z': print('BAD read', l.strip()[:80], flush=True)
        elif f[0] == 'W': state[f[1]] = time.time()
        elif f[0] == 'D': state.pop(f[1], None); done[f[1]] = int(f[2]); turns.append((float(f[4]), float(f[5]), float(f[6]), f[1], int(f[3])))
        elif f[0] == 'E': err += 1; state.pop(f[1], None); (print(l.strip(), flush=True) if err == 1 else 0)
        elif f[0] == 'S': state.pop(f[1], None); end[f[1]] = 1
        else: print('out', l.rstrip()[:200], flush=True)
T = []
if 'trace' in sys.argv: open('/proc/sys/kernel/printk_devkmsg', 'w').write('on'); subprocess.Popen('cat /dev/kmsg > /tmp/k', shell=True)
for i in (1, 2):
    m = mnt.replace('{i}', str(i)); open(f'/tmp/c{i}.sh', 'w').write(f'for a in $(seq 40); do {m} {W}/m{i} 2>/dev/null && break; sleep .5; done; mountpoint -q {W}/m{i} || echo no mount; sleep 1; for k in $(seq {per}); do python3 /tmp/worker.py {W}/m{i}/n c{i}.$k {secs} {seed}{i}$k {' '.join(sys.argv[5:])} & done; wait\n')
    p = subprocess.Popen(['ip', 'netns', 'exec', f'c{i}', 'unshare', '--uts', 'sh', '-c', f'hostname client{i}; exec sh /tmp/c{i}.sh'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); t = threading.Thread(target=pump, args=(p,), daemon=True); t.start(); T.append(t)
t0 = time.time(); stuck = 0
while time.time() - t0 < secs + 40 and any(t.is_alive() for t in T):
    time.sleep(.5); w = {k: round(time.time() - v, 1) for k, v in dict(state).items()}
    if w and max(w.values()) > 8:
        stuck = 1; print(f'STUCK after {sum(done.values())} turns: waiting for the lock, seconds: {w}', flush=True)
        print(sh(f'echo inode of the file on the server: $(stat -c %i {B}/share/n), seen by the clients: $(stat -c %i {W}/m1/n) ; cat /proc/locks; for p in /proc/[0-9]*; do n=$(cat $p/comm); case $n in ksmbd*|smbd*|python3) echo "$n $(cat $p/wchan)";; esac; done | sort | uniq -c')[1], flush=True); break
turns.sort(key=lambda x: x[4]); seen = {}
for a in turns:
    if a[4] in seen: b = seen[a[4]]; print('BAD both read', a[4], ':', b[3], f'read {b[0] % 1000:.4f} wrote {b[1] % 1000:.4f} closed {b[2] % 1000:.4f};', a[3], f'read {a[0] % 1000:.4f} wrote {a[1] % 1000:.4f} closed {a[2] % 1000:.4f}', flush=True)
    seen[a[4]] = a
if 'trace' in sys.argv:
    time.sleep(.5); L = [x.split(',', 3)[2] + ' ' + x.split('LK ', 1)[1].rstrip() for x in open('/tmp/k', errors='replace') if 'LK ' in x]; bad = [a[4] for a in turns if sum(b[4] == a[4] for b in turns) > 1]
    for i in [n for n, x in enumerate(L) if ' ERROR ' in x][:2]: print('--- error to a lock owner'); print(chr(10).join(L[max(0, i - 45):i + 6]), flush=True)
    for v in sorted(set(bad))[:0 if 'errors' in sys.argv else 2]:
        i = [n for n, x in enumerate(L) if f"read b'{v:08d}'" in x]; print(f'--- both read {v}'); print(chr(10).join(L[max(0, i[0] - 34):i[-1] + 16]), flush=True)
print(f'RESULT {how} seed {seed} x{per}: {"STUCK" if stuck else "finished"}, turns {done} = {sum(done.values())}, number in the file {open(B + "/share/n").read()}, waiting locks refused with an error: {err}', flush=True)
if stuck: time.sleep(60 if 'wait' in sys.argv else 1); print('60 s later still waiting:', dict(state) and {k: round(time.time() - v) for k, v in dict(state).items()} if 'wait' in sys.argv else '', flush=True)
