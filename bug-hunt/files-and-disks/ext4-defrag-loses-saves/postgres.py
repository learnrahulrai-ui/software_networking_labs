# postgres.py defrag|none 1 SEED    PostgreSQL with its default settings: are committed orders still there after a power cut?
import os, sys, subprocess, time, random, pwd
mode, rounds = sys.argv[1], int(sys.argv[2]); W = '/tmp/w'; M = W + '/m'; M2 = W + '/m2'; R = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 5); B = '/usr/lib/postgresql/16/bin'
def sh(c, t=60):
    p = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t); return p.returncode, (p.stdout + p.stderr).strip()
def pg(c): return sh(f"setpriv --reuid=65534 --regid=65534 --clear-groups sh -c \"cd /tmp; {c}\"")
sh(f'chmod 1777 /tmp; mkdir -p {M} {M2}; truncate -s 300M {W}/disk; mkfs.ext4 -q -F {W}/disk'); loop = sh(f'losetup -f --show {W}/disk')[1]
sh(f'dmsetup create --noudevsync z --table "0 {300*2048} linear {loop} 0"; dmsetup mknodes z'); sh(f'mount -t ext4 /dev/mapper/z {M}; mkdir {M}/db; chown 65534:65534 {M}/db; chmod 700 {M}/db')
N = 0
try:
    while True: open(f'{M}/fill{N}', 'wb').write(b'f' * 65536); N += 1
except OSError: os.unlink(f'{M}/fill{N}')
      # a disk that was used for a while: free space in small holes
sh(f'sync -f {M}'); [os.unlink(f'{M}/fill{k}') for k in range(0, 2400, 2)]; sh(f'sync -f {M}')
print('initdb', pg(f'{B}/initdb -D {M}/db --wal-segsize=1 -A trust -U shop')[1][-60:], flush=True)
open(M + '/db/postgresql.conf', 'a').write("listen_addresses=''\nunix_socket_directories='/tmp'\nshared_buffers=8MB\nmin_wal_size=8MB\nmax_wal_size=12MB\nautovacuum=off\ncheckpoint_timeout=30s\n")
sh(f'sync -f {M}')
def start(d, port): return pg(f"{B}/pg_ctl -D {d} -o '-p {port}' -l /tmp/pg{port}.log -w -t 40 start")
print('start', start(M + '/db', 5555)[1][-20:], flush=True)
def one(): return subprocess.Popen(['psql', '-h', '/tmp', '-p', '5555', '-U', 'shop', '-d', 'postgres', '-tAq'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
s = one(); n = 0
def q(x): s.stdin.write(x + ';\n'); s.stdin.flush(); return s.stdout.readline().strip()
print(q("select current_setting('wal_sync_method')||' '||current_setting('synchronous_commit')||' '||current_setting('fsync')"), flush=True)
q("create table orders(id int, note text); select 1"); junk = open(M + '/junk', 'wb')
def order():
    global n
    r = q(f"insert into orders values({n + 1}, repeat('x', 500)) returning id"); n += 1; assert r == str(n), r
for k in range(500):
    order()
    if k % 3 == 0: junk.write(b'j' * 5000); junk.flush(); os.fsync(junk.fileno())
print('orders', n, 'pieces per wal file', sh(f"for f in {M}/db/pg_wal/0*; do filefrag $f; done | awk '{{print $2}}' | sort | uniq -c | tr '\\n' ' '")[1], flush=True)
[os.unlink(f'{M}/fill{k}') for k in range(2500, 3300)]; sh(f'sync -f {M}')      # somebody deletes a big folder
lost = []
def pieces(f): return int(sh(f'filefrag {f}')[1].split(':')[-1].split()[0])
def active(): return f'{M}/db/pg_wal/' + q('select pg_walfile_name(pg_current_wal_insert_lsn())')
for r in range(rounds):
    for _ in range(14):                                    # go on until the log file in use is one that lies in pieces, as on any old disk
        A = active()
        if pieces(A) > 1: break
        q('select pg_switch_wal()'); order(); order()
    before = pieces(A)
    if mode == 'defrag': d = sh(f'e4defrag -v {M}/db/pg_wal | grep -a extents | sed "s/.*pg_wal.//"')
    for _ in range(R.randrange(1, 30)): order()
    ack = n; print('log file in use', A[-4:], 'pieces', before, '->', pieces(A), 'same file still in use', active() == A); 0
    sh(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s; dmsetup resume --noudevsync z')
    l = sh(f'losetup -f --show {W}/s')[1]; sh(f'mount -t ext4 {l} {M2}; rm -f {M2}/db/postmaster.pid'); sh('rm -f /tmp/pg5556.log'); a = start(M2 + '/db', 5556); LOG = open('/tmp/pg5556.log').read() if os.path.exists('/tmp/pg5556.log') else a
    have = sh("psql -h /tmp -p 5556 -U shop -d postgres -tAqc 'select count(*) from orders'")[1]
    pg(f'{B}/pg_ctl -D {M2}/db -m immediate stop'); lost.append(ack - int(have) if have.isdigit() else have[-60:])
    print('  after the cut:', have[-40:], '|', ' / '.join(x[30:160] for x in str(LOG).splitlines() if 'redo' in x or 'FATAL' in x or 'PANIC' in x or 'WARN' in x or 'invalid' in x)[:400], flush=True)
    sh(f'umount {M2}; losetup -d {l}')
    for k in range(60):
        order()
        if k % 3 == 0: junk.write(b'j' * 5000); junk.flush(); os.fsync(junk.fileno())
pg(f'{B}/pg_ctl -D {M}/db -m immediate stop')
print(f'RESULT postgres {mode}: orders that PostgreSQL said were committed: {ack}, after the power cut: {ack - lost[0] if isinstance(lost[0], int) else lost[0]}, missing {lost[0]}')
