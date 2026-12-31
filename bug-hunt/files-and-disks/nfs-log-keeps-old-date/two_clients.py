# two_clients.py nfs ROUNDS [vers=4.1] : A adds lines to logs on an NFS share, B is another client (network name spaces). What date does each see?


import os, subprocess, sys, time
how, rounds = sys.argv[1], int(sys.argv[2]); mo = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != '-' else ''; gap = float(sys.argv[4]) if len(sys.argv) > 4 else 2
W = '/tmp/w'; B = W + '/b'; S = B + '/share'; HERE = os.path.dirname(os.path.abspath(__file__))
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {W}/m1 {W}/m2 /tmp/out; truncate -s 300M {W}/disk; mkfs.ext4 -q -F {W}/disk; mount -o loop {W}/disk {B}; mkdir {S} {S}/in {S}/done; chmod -R 777 {S}; ip link set lo up')
for i in (1, 2): must(f'ip netns add c{i}; ip link add v{i} type veth peer name e0 netns c{i}; ip addr add 10.9.{i}.1/24 dev v{i}; ip link set v{i} up; ip -n c{i} addr add 10.9.{i}.2/24 dev e0; ip -n c{i} link set e0 up; ip -n c{i} link set lo up')
if how == 'nfs':
    d = HERE + '/../nfs-on-btrfs-nobody-saves/server.sh'; d = d if os.path.exists(d) else os.environ['NFS_SERVER_SH']
    srv = open(d).read().replace('"127.0.0.1:$1"', '"10.9.0.0/16:$1"'); open('/tmp/server.sh', 'w').write(srv); sh(f'sh /tmp/server.sh {B} ext4'); mnt = 'mount -i -t nfs4 -o ' + (mo or 'vers=4.2') + ',addr=10.9.{i}.1,clientaddr=10.9.{i}.2 10.9.{i}.1:/share'; time.sleep(12)
else: sh(f'sh {HERE}/{how}.sh {S}'); mnt = 'mount -i -t cifs -o username=root,password=secret,vers=3.1.1,ip=10.9.{i}.1' + (',' + mo if mo else '') + ' //10.9.{i}.1/share'
P = []
for i in (1, 2):
    open(f'/tmp/c{i}.sh', 'w').write(f'hostname client{i}; for a in $(seq 40); do {mnt.replace("{i}", str(i))} {W}/m{i} 2>/dev/null && break; sleep .5; done; mountpoint -q {W}/m{i} || exit 1; echo ready; exec sleep 100000\n')
    p = subprocess.Popen(['ip', 'netns', 'exec', f'c{i}', 'unshare', '--uts', 'sh', f'/tmp/c{i}.sh'], stdout=subprocess.PIPE, text=True); assert p.stdout.readline() == 'ready\n'; P.append(p.pid)
A, Bm = 0, 1
def on(i, c):
    if i == 1 and os.environ.get('B_IS_THE_SERVER'): r = sh(f'cd {S}; umask 0; {c}'); assert r[0] == 0, (c, r); return
    open('/tmp/cmd.sh', 'w').write(f'cd {W}/m{i + 1} || exit 9\n{c}\n'); r = sh(f'nsenter --mount=/proc/{P[i]}/ns/mnt --net=/proc/{P[i]}/ns/net --uts=/proc/{P[i]}/ns/uts sh /tmp/cmd.sh'); assert r[0] == 0, (c, r)
old = ''.join(f'line {k} old text\n' for k in range(300)).encode(); new = old.replace(b'line 100 old', b'line 100 NEW').replace(b'line 200 old', b'line 200 NEW') + b'one more line\n'
more = old + b''.join(b'line %d added later\n' % k for k in range(300, 900))
open('/tmp/more', 'wb').write(more); open('/tmp/old', 'wb').write(old); open('/tmp/new', 'wb').write(new)
T = {'old': old, 'new': new, 'more': more}
def what(d, new): return 'the new text' if d == new else 'THE OLD TEXT' if d == old else 'THE OLD TEXT and %d zero bytes' % d.count(0) if d[:len(old)] == old else f'something else, {len(d)} bytes'
vers = mo or 'vers=4.2'
if os.path.exists('/sys/module/nfs/parameters/localio_enabled'): open('/sys/module/nfs/parameters/localio_enabled', 'w').write('N')
for k in range(rounds): open(f'{S}/{k}.log', 'w').write('last week\n'); os.chmod(f'{S}/{k}.log', 0o666); os.utime(f'{S}/{k}.log', (time.time() - 8 * 86400,) * 2)
time.sleep(1.5); prog = [subprocess.Popen(['nsenter', f'--mount=/proc/{P[A]}/ns/mnt', f'--net=/proc/{P[A]}/ns/net', f'--uts=/proc/{P[A]}/ns/uts', 'bash', '-c', f'cd {W}/m1; while [ ! -e /tmp/out/stop ]; do date; sleep 1; done >> {k}.log']) for k in range(rounds)]
time.sleep(7); on(A, 'sync'); sees = {'A, which writes': 0, 'B, another client': 0, 'the server itself': 0}; old = lambda t: time.time() - int(t) > 7 * 86400
for k in range(rounds):
    on(A, f'sync; stat -c %Y {k}.log > /tmp/out/a'); on(Bm, f'stat -c %Y {k}.log > /tmp/out/b'); sees['A, which writes'] += old(open('/tmp/out/a').read()); sees['B, another client'] += old(open('/tmp/out/b').read()); sees['the server itself'] += old(os.stat(f'{S}/{k}.log').st_mtime)
print(f'RESULT {os.uname().release} {vers}: a log that A adds to once a second. Last week\'s date is seen by ' + ', '.join(f'{k}: {v} of {rounds}' for k, v in sees.items()), flush=True)
on(Bm, 'find . -name "*.log" -mtime +7 -delete'); time.sleep(1); print(f'RESULT {os.uname().release} {vers}: clean-up "find -mtime +7 -delete" run on B: logs in use that are gone: {sum(not os.path.exists(f"{S}/{k}.log") for k in range(rounds))} of {rounds}', flush=True)
open('/tmp/out/stop', 'w').close(); sys.exit()
