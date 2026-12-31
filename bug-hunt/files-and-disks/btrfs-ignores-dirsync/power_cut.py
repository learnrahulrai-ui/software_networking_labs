#!/usr/bin/env python3
# power_cut.py FS SETTING TRIES     FS: btrfs ext4 xfs f2fs     SETTING: dirsync, sync (mount options), +D, +S (chattr on the folder)
# One name change in the folder. Then a copy of the disk at that instant: this is what a power cut leaves. Needs root.
import os, subprocess, sys
fs, how, tries = sys.argv[1], sys.argv[2], int(sys.argv[3]); W = '/tmp/cut'; B = W + '/b'; B2 = W + '/b2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
MB = {'ext4': 128, 'xfs': 320, 'btrfs': 256, 'f2fs': 256}[fs]
must(f'mkdir -p {B} {B2}; truncate -s {MB}M {W}/disk; ' + {'ext4': 'mkfs.ext4 -q -F', 'xfs': 'mkfs.xfs -q -f', 'btrfs': 'mkfs.btrfs -q -f', 'f2fs': 'mkfs.f2fs -q -f'}[fs] + f' {W}/disk')
DM = sh('dmsetup version')[0] == 0                         # with device mapper: writes are held while the disk is copied
loop = dev = must(f'losetup -f --show {W}/disk'); o = '' if how.startswith('+') else '-o ' + how
if DM: must(f'dmsetup create --noudevsync cut --table "0 {MB*2048} linear {loop} 0"; dmsetup mknodes cut'); dev = '/dev/mapper/cut'
must(f'mount -t {fs} {o} {dev} {B}; mkdir {B}/s')
if how.startswith('+'): r = sh(f'chattr {how} {B}/s; lsattr -d {B}/s'); print(r)
else: print(must(f'grep " {B} " /proc/mounts'))
T = B + '/s'; steps = dict(rename=lambda: os.rename(T + '/f', T + '/g'), mkdir=lambda: os.mkdir(T + '/n'), delete=lambda: os.unlink(T + '/f'), create=lambda: os.close(os.open(T + '/c', os.O_CREAT | os.O_WRONLY)))
ok = dict(rename=lambda s: os.path.exists(s + '/g'), mkdir=lambda s: os.path.isdir(s + '/n'), delete=lambda s: not os.path.exists(s + '/f'), create=lambda s: os.path.exists(s + '/c'))
for op in steps:
    for t in range(tries):
        must(f'rm -rf {T}/*'); open(T + '/f', 'w').write('x'); must(f'sync -f {B}'); steps[op]()
        if DM: must('dmsetup suspend --noudevsync --noflush --nolockfs cut')
        must(f'cp --sparse=always {W}/disk {W}/a-{op}-{t}')
        if DM: must('dmsetup resume --noudevsync cut')
must(f'umount {B}')
if DM: must('dmsetup remove --noudevsync --retry cut')
must(f'losetup -d {loop}'); out = []
for op in steps:
    lost = 0
    for t in range(tries):
        l = must(f'losetup -f --show {W}/a-{op}-{t}'); must(f'mount -t {fs} {l} {B2}'); lost += not ok[op](B2 + '/s'); must(f'umount {B2}; losetup -d {l}; rm {W}/a-{op}-{t}')
    out.append(f'{op} {lost}/{tries}')
print(f'{os.uname().release.split("-")[0]} {fs:5} {how:8} lost: ' + ', '.join(out), flush=True)
