#!/usr/bin/env python3
# power_cut.py MOUNT_OPTIONS TRIES     e.g. power_cut.py rw 5     needs root, dmsetup, mkfs.vfat
# A FAT32 disk file. One careful step, a save of the folder, then a copy of the disk at that instant: this is what a power cut leaves.
import os, subprocess, sys
opt, tries = sys.argv[1], int(sys.argv[2]); W = '/tmp/cut'; B = W + '/b'; B2 = W + '/b2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
must(f'mkdir -p {B} {B2}; truncate -s 300M {W}/disk; mkfs.vfat -F 32 -s 8 {W}/disk'); loop = must(f'losetup -f --show {W}/disk'); must(f'dmsetup create --noudevsync z --table "0 {300*2048} linear {loop} 0"; dmsetup mknodes z')
mnt = lambda: must(f'mount -t vfat -o {opt} /dev/mapper/z {B}'); mnt()
def fd(p): f = os.open(p, os.O_RDONLY); os.fsync(f); os.close(f)
def w(p, d): f = os.open(p, os.O_CREAT | os.O_RDWR); os.write(f, d); os.fsync(f); os.close(f)
def rd(p):
    try: return open(p, 'rb').read()
    except FileNotFoundError: return None
    except OSError: return b''                                # the name is there, its blocks are not
BIG = b'my only copy\n' * 3000
def prep(where):                                           # a folder with files in it, everything saved, long ago
    os.makedirs(f'{B}/d/sub'); os.mkdir(f'{B}/d/other'); w(f'{B}/d/a', BIG); w(f'{B}/d/f', b'OLD')
    if where == 'before': must(f'umount {B}'); mnt()        # the stick was plugged in again
    else: must(f'sync -f {B}')
D = B + '/d'; D2 = B2 + '/d'
def replace(): w(D + '/f~', b'NEW'); os.rename(D + '/f~', D + '/f'); fd(D)
def mv(): os.rename(D + '/a', D + '/b'); fd(D)
def mvdir(): os.rename(D + '/a', D + '/other/a'); fd(D + '/other'); fd(D)
def rm(): os.unlink(D + '/a'); fd(D)
def mkd(): os.mkdir(D + '/n'); fd(D)
def chk_replace(): g = rd(D2 + '/f'); return g == b'NEW', f'f={g}, f~={rd(D2 + "/f~")}'
def size(p): g = rd(p); return 'gone' if g is None else f'{len(g)} bytes' + ('' if g == BIG else ' WRONG')
def chk_mv(): return rd(D2 + '/b') == BIG, f'a: {size(D2 + "/a")}, b: {size(D2 + "/b")} of {len(BIG)}'
def chk_mvdir(): return rd(D2 + '/other/a') == BIG, f'a: {size(D2 + "/a")}, other/a: {size(D2 + "/other/a")} of {len(BIG)}'
def chk_rm(): return rd(D2 + '/a') is None, size(D2 + '/a')
def chk_mkd(): return os.path.isdir(D2 + '/n'), ''
for where in ('before', 'new'):
    for name, do, chk in (('new file, fsync, rename over the old one, fsync folder', replace, chk_replace), ('rename a to b, fsync folder', mv, chk_mv), ('move a to another folder, fsync both folders', mvdir, chk_mvdir), ('delete a, fsync folder', rm, chk_rm), ('new folder, fsync folder', mkd, chk_mkd)):
        lost = 0; seen = ''
        for t in range(tries):
            prep(where); do()
            must(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s; dmsetup resume --noudevsync z'); l = must(f'losetup -f --show {W}/s'); must(f'mount -t vfat {l} {B2}')
            ok, seen = chk(); lost += not ok; must(f'umount {B2}; losetup -d {l}; rm -rf {B}/*')
        print(f'{os.uname().release.split("-")[0]} vfat [{opt}] folder from {where}: {name}: wrong {lost} of {tries}   {seen}', flush=True)
must(f'umount {B}; dmsetup remove --noudevsync --retry z; losetup -d {loop}')
