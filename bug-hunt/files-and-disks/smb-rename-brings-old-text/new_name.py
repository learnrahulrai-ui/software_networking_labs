# new_name.py samba|ksmbd|nfs ROUNDS [mount options or -] [seconds before A looks]
# B_IS_THE_SERVER=1 in the environment: B's steps are done on the server itself, so there is only one Linux client
# Two machines (network name spaces), one share. A has read a file. B edits it and gives it a new name. A opens the new name. What does A get?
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
    srv = open(d).read().replace('"127.0.0.1:$1"', '"10.9.0.0/16:$1"'); open('/tmp/server.sh', 'w').write(srv); sh(f'sh /tmp/server.sh {B} ext4'); mnt = 'mount -i -t nfs4 -o vers=4.2,addr=10.9.{i}.1,clientaddr=10.9.{i}.2 10.9.{i}.1:/share'; time.sleep(12)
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
C = [('cat, file renamed', '{r}.txt', '{r}-final.txt', 'cat {g} > /tmp/out/x', 0),
     ('cat, file moved to another folder', 'in/{r}.txt', 'done/{r}.txt', 'cat {g} > /tmp/out/x', 0),
     ('sed -i, file renamed', '{r}.txt', '{r}-final.txt', 'sed -i s/zzz/zzz/ {g}', 1),
     ('cat, log file gets 600 lines, rotated', '{r}.log', '{r}.log.1', 'cat {g} > /tmp/out/x', 0),
     ('control: cat, no rename', '{r}.txt', '{r}.txt', 'cat {g} > /tmp/out/x', 0),
     ('control: cat, renamed, not edited', '{r}.txt', '{r}-final.txt', 'cat {g} > /tmp/out/x', 0),
     ('control: ls -l first, then cat', '{r}.txt', '{r}-final.txt', 'ls -l > /dev/null; cat {g} > /tmp/out/x', 0),
     # last, because after it the client gives up the server's file numbers, and then the fault cannot happen until the next mount
     ('cat, the folder renamed', 'dir{r}/f', 'dir{r}-final/f', 'cat {g} > /tmp/out/x', 0),
     ('cat, file renamed, once more', '{r}.txt', '{r}-final.txt', 'cat {g} > /tmp/out/x', 0)]
for num, (name, f, g, c, server) in enumerate(C):
    if os.environ.get('ONLY') and os.environ['ONLY'] not in name: continue
    res = {}
    for r in range(rounds):
        r = f'{num}_{r}'; F, G = f.replace('{r}', r), g.replace('{r}', r); D = os.path.dirname(F)
        on(Bm, (f'mkdir -p {D}; ' if D else '') + f'cat /tmp/old > {F}'); on(A, f'cat {F} > /tmp/out/a'); assert open('/tmp/out/a', 'rb').read() == old; time.sleep(2)
        t = 'old' if 'not edited' in name else 'more' if 'log' in name else 'new'
        on(Bm, (f'tail -c +{len(old) + 1} /tmp/more >> {F}' if t == 'more' else f'cat /tmp/{t} > {F}') + ('' if F == G else f'; mv dir{r} dir{r}-final' if D.startswith('dir') else f'; mv {F} {G}')); time.sleep(gap)
        assert open(f'{S}/{G}', 'rb').read() == T[t], 'the server does not have it yet'
        on(A, c.replace('{g}', G)); d = open(f'{S}/{G}' if server else '/tmp/out/x', 'rb').read(); k = what(d, T[t]) if t != 'old' else 'right' if d == old else 'WRONG'; res[k] = res.get(k, 0) + 1
    print(f'RESULT {how} {name:36} {"then the server has" if server else "A reads"}: ' + ', '.join(f'{k} {v} of {rounds}' for k, v in res.items()), flush=True)
print('kernel log:', sh('dmesg | grep -i "server inode numbers" | head -2 | cut -c1-200')[1])
