# alive.py lock|touch nfs ROUNDS [vers=4.1 or -] [seconds]
# Two machines (network name spaces) and one NFS server, all in one kernel, so: root, a throwaway machine.
# lock : Debian's own lock program (package lockfile-progs). A takes a lock and touches it once a minute, as its manual says. B asks for the same lock after 5 and a half minutes.
# touch: A says "I am alive" every 2 seconds, in four ways. B calls A dead when the file is older than 15 seconds.
import os, subprocess, sys, time
which, how, rounds = sys.argv[1], sys.argv[2], int(sys.argv[3]); mo = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != '-' else ''; gap = float(sys.argv[5]) if len(sys.argv) > 5 else {'lock': 420, 'touch': 60}[which]
W = '/tmp/w'; B = W + '/b'; S = B + '/share'; HERE = os.path.dirname(os.path.abspath(__file__))
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {W}/m1 {W}/m2 /tmp/out; truncate -s 300M {W}/disk; mkfs.ext4 -q -F {W}/disk; mount -o loop {W}/disk {B}; mkdir {S} {S}/in {S}/done; chmod -R 777 {S}; ip link set lo up')
for i in (1, 2): must(f'ip netns add c{i}; ip link add v{i} type veth peer name e0 netns c{i}; ip addr add 10.9.{i}.1/24 dev v{i}; ip link set v{i} up; ip -n c{i} addr add 10.9.{i}.2/24 dev e0; ip -n c{i} link set e0 up; ip -n c{i} link set lo up')
if how == 'nfs':
    d = HERE + '/../nfs-on-btrfs-nobody-saves/server.sh'; d = d if os.path.exists(d) else os.environ['NFS_SERVER_SH']
    srv = open(d).read().replace('echo 10 > /proc/fs/nfsd/nfsv4leasetime; echo 10 > /proc/fs/nfsd/nfsv4gracetime', 'echo 90 > /proc/fs/nfsd/nfsv4leasetime; echo 10 > /proc/fs/nfsd/nfsv4gracetime').replace('"127.0.0.1:$1"', '"10.9.0.0/16:$1"'); open('/tmp/server.sh', 'w').write(srv); sh(f'sh /tmp/server.sh {B} ext4'); mnt = 'mount -i -t nfs4 -o ' + (mo or 'vers=4.2') + ',addr=10.9.{i}.1,clientaddr=10.9.{i}.2 10.9.{i}.1:/share'; time.sleep(3)
else: sh(f'sh {HERE}/{how}.sh {S}'); mnt = 'mount -i -t cifs -o username=root,password=secret,vers=3.1.1,ip=10.9.{i}.1' + (',' + mo if mo else '') + ' //10.9.{i}.1/share'
P = []
for i in (1, 2):
    open(f'/tmp/c{i}.sh', 'w').write(f'hostname client{i}; for a in $(seq 40); do {mnt.replace("{i}", str(i))} {W}/m{i} 2>/dev/null && break; sleep .5; done; mountpoint -q {W}/m{i} || exit 1; echo ready; exec sleep 100000\n')
    p = subprocess.Popen(['ip', 'netns', 'exec', f'c{i}', 'unshare', '--uts', 'sh', f'/tmp/c{i}.sh'], stdout=subprocess.PIPE, text=True); assert p.stdout.readline() == 'ready\n'; P.append(p.pid)
A, Bm = 0, 1
def on(i, c):
    if i == 1 and os.environ.get('B_IS_THE_SERVER'): r = sh(f'cd {S}; umask 0; {c}'); assert r[0] == 0, (c, r); return
    open('/tmp/cmd.sh', 'w').write(f'cd {W}/m{i + 1} || exit 9\n{c}\n'); r = sh(f'nsenter --mount=/proc/{P[i]}/ns/mnt --net=/proc/{P[i]}/ns/net --uts=/proc/{P[i]}/ns/uts sh /tmp/cmd.sh'); assert r[0] == 0, (c, r)
vers = mo or 'vers=4.2'
if os.path.exists('/sys/module/nfs/parameters/localio_enabled'): open('/sys/module/nfs/parameters/localio_enabled', 'w').write('N')
os.makedirs('/tmp/out', exist_ok=True); on(A, 'echo > probe'); on(Bm, 'echo > probe2'); time.sleep(3)
if which == 'lock':
    L = [f'job{r}.lock' for r in range(rounds)]; t0 = time.time(); prog = []
    for f in L:
        on(A, f'lockfile-create --retry 0 --lock-name {f}')
        prog.append(subprocess.Popen(['nsenter', f'--mount=/proc/{P[A]}/ns/mnt', f'--net=/proc/{P[A]}/ns/net', f'--uts=/proc/{P[A]}/ns/uts', 'sh', '-c', f'cd {W}/m1; exec lockfile-touch --lock-name {f}']))
    got = {}; ages = []
    while time.time() - t0 < gap:
        time.sleep(20)
        for f in L:
            if f in got or time.time() - t0 < 335: continue   # B asks for the first time after more than 5 minutes
            r = subprocess.run(['nsenter', f'--mount=/proc/{P[Bm]}/ns/mnt', f'--net=/proc/{P[Bm]}/ns/net', f'--uts=/proc/{P[Bm]}/ns/uts', 'sh', '-c', f'cd {W}/m2; lockfile-create --retry 0 --lock-name {f}'], capture_output=True).returncode
            if r == 0: got[f] = round(time.time() - t0)
        ages.append(f'{time.time() - t0:.0f}: {time.time() - os.stat(f"{S}/{L[0]}").st_mtime:.0f}')
    alive = sum(p.poll() is None for p in prog)
    print(f'RESULT {os.uname().release} {vers}: A holds {len(L)} locks and touches each once a minute, still running {alive}. B got {len(got)} of {len(L)} of them' + (f', after {sorted(got.values())} s' if got else '') + f'. Age of the first lock on the server, every 20 s: ' + ', '.join(ages), flush=True)
    [p.kill() for p in prog]; sys.exit()

LIMIT = 15
W3 = {'touch': 'touch F', 'echo a date into it': 'date > F', 'echo >>': 'echo alive >> F', 'touch, new file each time': 'rm -f F; touch F'}
prog = []; names = {}
for r in range(rounds):
    for k, (n, c) in enumerate(W3.items()):
        f = f'alive{k}_{r}'; names[f] = n; prog.append(subprocess.Popen(['nsenter', f'--mount=/proc/{P[A]}/ns/mnt', f'--net=/proc/{P[A]}/ns/net', f'--uts=/proc/{P[A]}/ns/uts', 'sh', '-c', f'cd {W}/m1; while [ ! -e /tmp/out/stop ]; do {c.replace("F", f)}; sleep 2; done']))
t0 = time.time(); took = {}; oldest = {f: 0 for f in names}; sold = dict(oldest)
while time.time() - t0 < gap:
    time.sleep(3); on(Bm, "stat -c '%n %Y' alive* > /tmp/out/b"); now = time.time()
    for l in open('/tmp/out/b').read().split('\n'):
        if l: f, t = l.split(); age = now - int(t); oldest[f] = max(oldest[f], age); sold[f] = max(sold[f], now - os.stat(f'{S}/{f}').st_mtime if os.path.exists(f'{S}/{f}') else 0); age > LIMIT and took.setdefault(f, round(now - t0))
open('/tmp/out/stop', 'w').close(); lease = '90 (default)'
for n in W3: fs = [f for f in names if names[f] == n]; print(f'RESULT {os.uname().release} {vers}, server lease {lease} s, A alive the whole {gap:.0f} s, sign of life every 2 s: {n:26} B calls A dead: {sum(f in took for f in fs)} of {rounds}' + (f', first after {min(took[f] for f in fs if f in took)} s' if any(f in took for f in fs) else '') + f'. Oldest date seen by B {max(oldest[f] for f in fs):.0f} s, on the server {max(sold[f] for f in fs):.0f} s', flush=True)
[p.wait() for p in prog]; sys.exit()
