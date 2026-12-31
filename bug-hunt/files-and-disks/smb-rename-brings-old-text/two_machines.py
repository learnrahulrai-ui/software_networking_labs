# two_machines.py KERNEL NAME : Samba on this machine, two virtual machines with that kernel, the host tells them what to do and compares
import os, socket, subprocess, sys, time
K, n = sys.argv[1], sys.argv[2]; D = f'/tmp/two/{n}'; S = D + '/share'; os.makedirs(S, exist_ok=True); os.chmod(S, 0o777); subprocess.run(f'rm -rf {S}/*', shell=True)
subprocess.run("[ -e /tmp/samba/pid/smbd.pid ] && pkill -F /tmp/samba/pid/smbd.pid; sleep 1; rm -rf /tmp/samba", shell=True); open(D + '/samba.sh', 'w').write(open('samba.sh').read().replace('smb ports = 445', 'smb ports = 10445')); subprocess.run(['sh', D + '/samba.sh', S], capture_output=True)
l = socket.create_server(('127.0.0.1', 10777)); l.settimeout(100); vm = []
for r in 'AB': vm.append(subprocess.Popen(f'APPEND="role={r}" KERNEL={K} CPUS=2 MEM=800M TMO=400 ./run_vm.sh remote -netdev user,id=n -device virtio-net-pci,netdev=n', shell=True, stdin=subprocess.DEVNULL, stdout=open(f'{D}/{r}.log', 'w'), stderr=subprocess.STDOUT))
P = {}
while len(P) < 2: s, _ = l.accept(); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); f = s.makefile('rw'); P[f.readline().strip()] = f
n_smbd = subprocess.run('pgrep -c -f "smbd -D"', shell=True, capture_output=True, text=True).stdout.strip(); print('both machines are there, smbd processes', n_smbd, flush=True); A, B = P['A'], P['B']
def ask(m, op, name, off, ln, ch): m.write(f'{op} {name} {off} {ln} {ch}\n'); m.flush(); r = m.readline().strip(); assert r == 'ok', (op, r)
def show(d):
    out, i = [], 0
    while i < len(d):
        j = i
        while j < len(d) and d[j] == d[i]: j += 1
        out.append(f'{j - i} x {chr(d[i]) if d[i] else "ZERO"}'); i = j
    return ', '.join(out)
ask(A, 'write', 'probe', 0, 5, 'p'); ask(B, 'write', 'probe', 5, 5, 'q'); time.sleep(3); assert open(S + '/probe').read() == 'pppppqqqqq', 'the machines do not share a folder'
def run(m, c): m.write('sh . 0 0 x\n' + c + '\n'); m.flush(); r = m.readline().strip(); assert r == 'ok', (c, r)
old = ''.join(f'line {k} old text\n' for k in range(300)).encode(); new = old.replace(b'line 100 old', b'line 100 NEW').replace(b'line 200 old', b'line 200 NEW') + b'one more line\n'
open(S + '/old', 'wb').write(old); open(S + '/new', 'wb').write(new)
for d in ('in', 'done'): os.mkdir(f'{S}/{d}'); os.chmod(f'{S}/{d}', 0o777)
more = old + b''.join(b'line %d added later\n' % k for k in range(300, 900)); open(S + '/more', 'wb').write(more[len(old):])
run(B, 'cat old > /tmp/old; cat new > /tmp/new; cat more > /tmp/more')
def what(d, new): return 'new' if d == new else 'OLD TEXT' if d == old else 'OLD TEXT and %d zero bytes' % d.count(0) if d[:len(old)] == old else 'nothing' if not d else f'other, {len(d)} bytes'
for num, (name, f, g, c, gap, server) in enumerate([
    ('cat, new name', '{r}.txt', '{r}-final.txt', 'cat {g} > /tmp/x; cat /tmp/x > out{r}', 2, 0),
    ('cat, new name, 30 s later', '{r}.txt', '{r}-final.txt', 'cat {g} > /tmp/x; cat /tmp/x > out{r}', 30, 0),
    ('cat, moved to another folder', 'in/{r}.txt', 'done/{r}.txt', 'cat {g} > /tmp/x; cat /tmp/x > out{r}', 2, 0),
    ('sed -i on the new name', '{r}.txt', '{r}-final.txt', 'gsed -i s/zzz/zzz/ {g}', 2, 1),
    ('cat, log gets 600 lines, rotated', '{r}.log', '{r}.log.1', 'cat {g} > /tmp/x; cat /tmp/x > out{r}', 2, 0),
    ('control: same name, no rename', '{r}.txt', '{r}.txt', 'cat {g} > /tmp/x; cat /tmp/x > out{r}', 2, 0)]):
    res = {}
    for r in range(3 if gap < 9 else 2):
        r = f'{num}_{r}'; F, G = f.replace('{r}', r), g.replace('{r}', r)
        run(B, f'cat /tmp/old > {F}'); run(A, f'cat {F} > /tmp/y'); time.sleep(2); log = 'log' in name; want = more if log else new; run(B, (f'cat /tmp/more >> {F}' if log else f'cat /tmp/new > {F}') + (f'; mv {F} {G}' if F != G else '')); time.sleep(gap)
        assert open(f'{S}/{G}', 'rb').read() == want, 'the server does not have the new text yet'
        run(A, c.replace('{g}', G).replace('{r}', r)); time.sleep(.5); k = what(open(f'{S}/{G}' if server else f'{S}/out{r}', 'rb').read(), want); res[k] = res.get(k, 0) + 1
    print(f'RESULT {n} {name:32} {"the server then has" if server else "machine A read"}: {res}', flush=True)
[p.kill() for p in vm]; subprocess.run("pkill -F /tmp/samba/pid/smbd.pid; pkill -f 't=remote'", shell=True)
