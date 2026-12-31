#!/usr/bin/env python3
# download.py OPTS SECS_WRITING : like a browser: write x.part for some seconds, close it, rename it to x. When may the stick be pulled out?
import os, subprocess, sys, time
opt, dur = sys.argv[1], float(sys.argv[2]); W = "/tmp/cut"; B = W + '/b'; B2 = W + '/b2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {B2}; truncate -s 300M {W}/disk; mkfs.vfat -F 32 -s 8 {W}/disk'); loop = must(f'losetup -f --show {W}/disk'); must(f'dmsetup create --noudevsync z --table "0 {300*2048} linear {loop} 0"; dmsetup mknodes z'); must(f'mount -t vfat -o {opt} /dev/mapper/z {B}')
data = os.urandom(1 << 20); f = open(f'{B}/x.part', 'wb'); t0 = time.time(); whole = b''
while time.time() - t0 < dur: f.write(data[:200000]); whole += data[:200000]; time.sleep(.25)
f.flush(); (os.fsync(f.fileno()) if 'sync' in sys.argv[3:] else 0); f.close(); os.rename(f'{B}/x.part', f'{B}/x'); t1 = time.time(); out = []; last = None; prev = None
while time.time() - t1 < 80:
    s = must(f'md5sum {W}/disk')
    if s != last:
        must(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s; dmsetup resume --noudevsync z'); last = must(f'md5sum {W}/disk'); t = time.time() - t1
        l = must(f'losetup -f --show {W}/s'); must(f'mount -t vfat {l} {B2}'); r = {n: ('whole' if open(f'{B2}/{n}', 'rb').read() == whole else f'{os.path.getsize(f"{B2}/{n}")} bytes') for n in os.listdir(B2)}; must(f'umount {B2}; losetup -d {l}')
        if r != prev: out.append(f'{t:.0f} s: {r}'); prev = r
    time.sleep(.3)
print(f'[{opt}] {len(whole)} bytes written in {dur} s{" and fsync" if "sync" in sys.argv[3:] else ""}, then renamed. On the stick, seconds after the rename: ' + ' | '.join(out), flush=True)
