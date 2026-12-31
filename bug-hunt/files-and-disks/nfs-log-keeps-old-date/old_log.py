# old_log.py [4.2|4.1] [ROUNDS] : an NFS server, one client that writes to a log all the time, and three everyday programs on the server that go by a file's date
import os, subprocess, sys, time
vers = sys.argv[1] if len(sys.argv) > 1 else '4.2'; rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 5; HERE = os.path.dirname(os.path.abspath(__file__)); W = '/tmp/w'; B = W + '/b'; S = B + '/share'; M = W + '/m/share'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {W}/m {W}/bk; truncate -s 500M {W}/disk; mkfs.ext4 -q -F {W}/disk; mount -o loop {W}/disk {B}; mkdir {S}; chmod 777 {S}')
# client and server are one kernel here. Since 6.12 such a client can go round the server ("localio"). Two real machines never do, so switch it off
if os.path.exists('/sys/module/nfs/parameters/localio_enabled'): open('/sys/module/nfs/parameters/localio_enabled', 'w').write('N')
d = HERE + '/../nfs-on-btrfs-nobody-saves/server.sh'; d = d if os.path.exists(d) else os.environ['NFS_SERVER_SH']; sh(f'sh {d} {B}')
for r in range(2 * rounds): os.makedirs(f'{S}/d{r}'), os.chmod(f'{S}/d{r}', 0o777), open(f'{S}/d{r}/a.log', 'w').write(''.join(f'last week, line {k}\n' for k in range(100)))
must(f'cd {S}; touch -d "8 days ago" d*/a.log; sleep 1.2; for r in d*; do tar -c -f {W}/bk/$r.full -g {W}/bk/$r.list $r; done; for r in d*; do tar -c -f {W}/bk/$r.second -g {W}/bk/$r.list $r; done'); assert 'a.log' in must(f'tar tf {W}/bk/d0.full') and 'a.log' not in must(f'tar tf {W}/bk/d0.second')          # the backup knows them all, and skips what did not change
for k in range(20):
    r = sh(f'mount -i -t nfs4 -o vers={vers},addr=127.0.0.1,clientaddr=127.0.0.1 127.0.0.1:/ {W}/m')
    if r[0] == 0: break
    time.sleep(1)
assert r[0] == 0, r
time.sleep(12); os.listdir(M)
def lines(p): return open(p).read().count('today')
P = [subprocess.Popen(['bash', '-c', f'k=0; while [ ! -e {r}.stop ]; do k=$((k+1)); echo "today, line $k"; sleep .2; done >> d{r}/a.log'], cwd=M, stderr=subprocess.PIPE, text=True) for r in range(2 * rounds)]
time.sleep(8); must('sync'); res = {'ls -l shows a date from last week': 0, 'incremental tar skips it': 0, 'find -mtime +7 calls it old': 0}; size = []
for r in range(rounds):
    f = f'{S}/d{r}/a.log'; s = os.stat(f); size.append(s.st_size); res['ls -l shows a date from last week'] += time.time() - s.st_mtime > 7 * 86400
    res['find -mtime +7 calls it old'] += bool(must(f'find {f} -mtime +7')); x = sh(f'cd {S}; tar -c -f {W}/bk/{r}.incr -g {W}/bk/d{r}.list d{r}'); res['incremental tar skips it'] += x[0] == 0 and 'a.log' not in must(f'tar tf {W}/bk/{r}.incr')
print(f'RESULT {os.uname().release} NFS {vers}: a log that a client adds to 5 times a second, sizes on the server {size[:3]}: ' + ', '.join(f'{k} {v} of {rounds}' for k, v in res.items()), flush=True)
lost = 0; n = 0
for r in range(rounds, 2 * rounds):                                                              # the weekly clean-up on the server
    f = f'{S}/d{r}/a.log'; must(f'find {S}/d{r} -name "*.log" -mtime +7 -delete'); time.sleep(.5); open(f'{M}/{r}.stop', 'w').close(); P[r].wait(timeout=20); time.sleep(.3); gone = not os.path.exists(f); lost += gone
print(f'RESULT {os.uname().release} NFS {vers}: find -mtime +7 -delete on the server: the log in use is gone {lost} of {rounds}. What the program said: {(P[rounds].stderr.read().strip().splitlines() or ["nothing"])[0][:120]!r}', flush=True)
for r in range(rounds): open(f'{M}/{r}.stop', 'w').close()
