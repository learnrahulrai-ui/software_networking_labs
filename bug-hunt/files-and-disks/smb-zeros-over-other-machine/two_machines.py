# two_machines.py KERNEL NAME : Samba on this machine, two virtual machines with that kernel, the host tells them what to do and reads the files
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
cases = {}
for g in (0, .1, .5, 1.5): cases[f'A writes 5000, B adds 9000, {g} s, A changes 100'] = [(A, 'write', 0, 5000, 'a'), (B, 'write', 5000, 9000, 'b'), g, (A, 'write', 13500, 100, 'c')]
for op in ('end', 'lockend'):
    for g in (0, .1, .8): cases[f'{op}: 12 records of 900 bytes in turn, {g} s apart'] = [x for k in range(12) for x in (((A, B)[k % 2], op, 0, 900, chr(97 + k)), g)]
for num, (name, steps) in enumerate(cases.items()):
    res = {}; want = bytearray()
    for s in steps:
        if isinstance(s, tuple):
            o = s[2] if s[1] == 'write' else len(want); want.extend(bytes(max(0, o + s[3] - len(want)))); want[o:o + s[3]] = s[4].encode() * s[3]
    for r in range(5 if num < 4 else 3):
        for s in steps: ask(s[0], s[1], f'f{num}_{r}', *s[2:]) if isinstance(s, tuple) else time.sleep(s)
        d = open(f'{S}/f{num}_{r}', 'rb').read(); k = 'right' if d == want else f'WRONG, {d.count(0)} of {len(want)} bytes are zero' if d.count(0) else 'WRONG: ' + show(d); res[k] = res.get(k, 0) + 1
    print(f'RESULT {n} {name:52} {res}', flush=True)
[p.kill() for p in vm]; subprocess.run("pkill -F /tmp/samba/pid/smbd.pid; pkill -f 't=remote'", shell=True)
