# older.py ROUNDS [seconds before the guest looks] : the guest has read a file of a VirtualBox shared folder. The host puts an older version back. What does the guest read?
import os, subprocess, sys, time
rounds = int(sys.argv[1]); wait = float(sys.argv[2]) if len(sys.argv) > 2 else 2
def sh(c): p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c): r = sh(c); assert r[0] == 0, (c, r); return r[1]
H = '/tmp/host'; G = '/tmp/guest'; os.makedirs(H, exist_ok=True); os.makedirs(G, exist_ok=True)
must(f'truncate -s 200M /tmp/i; mkfs.ext4 -q -F /tmp/i; mount -o loop /tmp/i {H}; chmod 777 {H}; mount -t vboxsf share {G}')
def conf(word, n): return ''.join(f'setting{k:02d} = {word}\n' for k in range(n)).encode()
def rd(p): return open(p, 'rb').read()
new = conf('new', 50)
W = [('host edits the file (date: now)', lambda f, o: open(f'{H}/{f}', 'r+b').write(o), 50, 0),
     ('cp backup file', lambda f, o: must(f'cp {H}/{f}.bak {H}/{f}'), 50, 1),
     ('cp -p backup file (keeps the date), same length', lambda f, o: must(f'cp -p {H}/{f}.bak {H}/{f}'), 50, 1),
     ('cp -p backup file, the old version is longer', lambda f, o: must(f'cp -p {H}/{f}.bak {H}/{f}'), 60, 1),
     ('cp -p backup file, the old version is shorter', lambda f, o: must(f'cp -p {H}/{f}.bak {H}/{f}'), 40, 1),
     ('mv backup file', lambda f, o: must(f'mv {H}/{f}.bak {H}/{f}'), 50, 1),
     ('rsync -a backup/ folder/', lambda f, o: must(f'mkdir -p {H}/b; cp -p {H}/{f}.bak {H}/b/{f}; rsync -a {H}/b/{f} {H}/{f}'), 50, 1),
     ('tar x', lambda f, o: must(f'mkdir -p {H}/t; cp -p {H}/{f}.bak {H}/t/{f}; tar -C {H}/t -cf /tmp/x.tar {f}; tar -C {H} -xf /tmp/x.tar'), 50, 1)]
def say(g, o): return 'right' if g == o else 'THE NEWER TEXT, not the restored one' if g == new else f'a mix: {g.count(b"new")} lines of the newer text, {g.count(b"old")} of the restored one, {g.count(0)} zero bytes'
for name, act, n, bak in W:
    res = {}; later = {}; back = {}
    for r in range(rounds):
        f = f'app{W.index((name, act, n, bak))}_{r}.conf'; o = conf('old', n); open(f'{H}/{f}', 'wb').write(new)
        if bak: open(f'{H}/{f}.bak', 'wb').write(o); os.utime(f'{H}/{f}.bak', (time.time() - 86400,) * 2)
        assert rd(f'{G}/{f}') == new; time.sleep(1.1); act(f, o); assert rd(f'{H}/{f}') == o; time.sleep(wait)
        x = say(rd(f'{G}/{f}'), o); res[x] = res.get(x, 0) + 1
        if r == 0 and bak:   # a guest program changes one setting and saves the file
            t = rd(f'{G}/{f}').replace(b'setting30 = ', b'setting30 = GUEST-'); open(f'{G}/{f}', 'wb').write(t); time.sleep(.3); g = rd(f'{H}/{f}'); back = f'{g.count(b"= old")} of {n - (n > 30)} restored lines left'
    sh('echo 3 > /proc/sys/vm/drop_caches'); print(f'RESULT {os.uname().release} {name:50} {res}' + (f'. Then the guest changes one setting and saves: on the host {back}' if back else ''), flush=True)
