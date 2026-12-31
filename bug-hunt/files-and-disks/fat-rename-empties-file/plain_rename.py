#!/usr/bin/env python3
# plain_rename.py OPTS SECONDS_BETWEEN : just "mv a b" on a FAT stick, no save asked for; the stick is pulled out after N seconds
import os, subprocess, sys, time
opt = sys.argv[1]; W = "/tmp/cut"; B = W + '/b'; B2 = W + '/b2'; N = 6
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {B2}; truncate -s 300M {W}/disk; mkfs.vfat -F 32 -s 8 {W}/disk'); loop = must(f'losetup -f --show {W}/disk'); must(f'dmsetup create --noudevsync z --table "0 {300*2048} linear {loop} 0"; dmsetup mknodes z'); must(f'mount -t vfat -o {opt} /dev/mapper/z {B}')
BIG = b'my only copy\n' * 3000
for i in range(N): os.mkdir(f'{B}/d{i}'); open(f'{B}/d{i}/a', 'wb').write(BIG)
must(f'umount {B}; mount -t vfat -o {opt} /dev/mapper/z {B}; ls -R {B} > /dev/null')
t0 = time.time()
for i in range(N): os.rename(f'{B}/d{i}/a', f'{B}/d{i}/b'); time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 0)
snaps = []; last = None
while time.time() - t0 < 44:
    s = must(f'md5sum {W}/disk')
    if s != last: k = len(snaps); must(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s{k}; dmsetup resume --noudevsync z'); snaps.append(time.time() - t0); last = must(f'md5sum {W}/disk')
    time.sleep(.05)
for k, t in enumerate(snaps):
    l = must(f'losetup -f --show {W}/s{k}'); must(f'mount -t vfat {l} {B2}'); r = []
    for i in range(N):
        x = {n: os.path.getsize(f'{B2}/d{i}/{n}') for n in os.listdir(f'{B2}/d{i}')}; good = any(open(f'{B2}/d{i}/{n}', 'rb').read() == BIG for n in x); r.append(('ok ' if good else 'LOST ') + str(x))
    print(f'[{opt}] stick pulled {t:5.1f} s after the first mv: {sum(x.startswith("LOST") for x in r)} of {N} files lost   e.g. {r[0]}', flush=True); must(f'umount {B2}; losetup -d {l}')
