#!/usr/bin/env python3
# power_cut.py FS TRIES nfs|local OP,OP...     FS: btrfs, f2fs, ext4 or xfs     needs root, dmsetup and nfs-kernel-server
# A client does one thing on a share and saves the folder. It is told "done". Then a copy of the server's disk at that instant is
# taken: this is what a power cut leaves. After the last try the server is stopped and every copy is mounted and read.
import os, subprocess, sys
fs, tries, how = sys.argv[1], int(sys.argv[2]), sys.argv[3]; HERE = os.path.dirname(os.path.abspath(__file__)); N = os.environ.get('NFS_SBIN', '/usr/sbin'); W = '/tmp/cut'; B = W + '/b'; M = W + '/m'; B2 = W + '/b2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
MB = {'ext4': 128, 'xfs': 320, 'btrfs': 256, 'f2fs': 256}[fs]
must(f'mkdir -p {B} {M} {B2}; truncate -s {MB}M {W}/disk; ' + {'ext4': 'mkfs.ext4 -q -F', 'xfs': 'mkfs.xfs -q -f', 'btrfs': 'mkfs.btrfs -q -f', 'f2fs': 'mkfs.f2fs -q -f'}[fs] + f' {W}/disk')
loop = must(f'losetup -f --show {W}/disk'); must(f'dmsetup create --noudevsync z --table "0 {MB*2048} linear {loop} 0"; dmsetup mknodes z; mount -t {fs} /dev/mapper/z {B}; mkdir {B}/share')
if how == 'nfs':
    print('server:', sh(f'sh {HERE}/server.sh {B}')); print('mount:', sh(f'mount -i -t nfs4 -o vers=4.2,hard,addr=127.0.0.1,clientaddr=127.0.0.1 127.0.0.1:/ {M}')); T = M + '/share'; assert os.path.isdir(T)
elif how in ("samba", "ksmbd"):
    print('server:', sh(f'sh {HERE}/{how}.sh {B}/share')); print('mount:', sh(f'mount -t cifs -o username=root,password=secret,vers=3.1.1,{os.environ.get("O", "rw")} //127.0.0.1/share {M}')); T = M; assert os.path.ismount(M), sh('dmesg | tail -5; tail -20 /tmp/samba/log/*')
else: T = B + '/share'
def w(p, d): f = os.open(p, os.O_CREAT | os.O_RDWR, 0o644); os.write(f, d); os.fsync(f); os.close(f)
def fd(p=None): f = os.open(p or T, os.O_RDONLY); os.fsync(f); os.close(f)
OLD, NEW = b'old text\n' * 9, b'NEW TEXT\n' * 9
rd = lambda n: open(f'{B2}/share/{n}', 'rb').read() if os.path.exists(f'{B2}/share/{n}') else None
import sqlite3
def bank(mode, new=False):
    c = sqlite3.connect(T + '/bank.db'); c.execute(f'pragma synchronous={mode}')
    if new: c.execute('create table orders(x)'); c.executemany('insert into orders values(?)', [('order',)] * 100)
    else: c.execute("insert into orders values('order 101')")
    c.commit(); c.close()
def rows():
    sh(f'rm -rf {W}/look; cp -r {B2}/share {W}/look'); c = sqlite3.connect(W + '/look/bank.db'); n = c.execute('select count(*) from orders').fetchone()[0]; c.close(); return n
OPS = dict(
  sqlite=(lambda: bank('EXTRA'), lambda: rows() == 101, 'SQLite commit, synchronous=EXTRA'),
  sqlitef=(lambda: bank('FULL'), lambda: rows() == 101, 'SQLite commit, default settings'),
  save=(lambda: (w(T + '/f~', NEW), os.rename(T + '/f~', T + '/f'), fd()), lambda: rd('f') == NEW, 'careful save: new file, fsync, rename, fsync folder'),
  deliver=(lambda: (w(T + '/tmp/mail1', NEW), os.rename(T + '/tmp/mail1', T + '/new/mail1'), fd(T + '/new'), fd(T + '/tmp')), lambda: rd('new/mail1') == NEW, 'mail delivery: tmp/ to new/, fsync both folders'),
  rename=(lambda: (os.rename(T + '/f', T + '/g'), fd()), lambda: rd('g') == OLD, 'rename'),
  mkdir=(lambda: (os.mkdir(T + '/newdir'), fd()), lambda: os.path.isdir(B2 + '/share/newdir'), 'new folder'),
  new=(lambda: (w(T + '/n', NEW), fd()), lambda: rd('n') == NEW, 'new file, fsync'),
  delete=(lambda: (os.unlink(T + '/f'), fd()), lambda: rd('f') is None, 'delete a file'),
  link=(lambda: (os.link(T + '/f', T + '/l'), fd()), lambda: rd('l') == OLD, 'second name'),
  chmod=(lambda: (os.chmod(T + '/f', 0o600), fd(T + '/f')), lambda: os.stat(B2 + '/share/f').st_mode & 0o777 == 0o600, 'chmod, fsync'))
ops = sys.argv[4].split(',')
for op in ops:
    for t in range(tries):
        must(f'rm -rf {T}/*; mkdir {T}/tmp {T}/new'); w(T + '/f', OLD); (bank('FULL', True) if 'sqlite' in op else 0); must(f'sync -f {B}'); OPS[op][0]()
        must(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/after-{op}-{t}; dmsetup resume --noudevsync z')
if how == 'ksmbd': must(f'umount {M}'); sh('echo hard > /sys/class/ksmbd-control/kill_server; pkill ksmbd.mountd; sleep 3')
if how == 'samba': must(f'umount {M}'); sh('killall smbd smbd-notifyd smbd-cleanupd; pkill smbd; sleep 2')
if how == 'nfs':
    must(f'umount {M}'); sh(f'{N}/rpc.nfsd 0; {N}/exportfs -ua; {N}/exportfs -f')
must(f'umount {B}; dmsetup remove --noudevsync --retry z; losetup -d {loop}')
for op in ops:                                          # each copy is what the server finds after the power is back
    lost = 0
    for t in range(tries):
        l = must(f'losetup -f --show {W}/after-{op}-{t}'); r = sh(f'mount -t {fs} {l} {B2}')
        if r[0]: print('mount', r, sh('dmesg | tail -3')); sys.exit()
        lost += not OPS[op][1](); must(f'umount {B2}; losetup -d {l}; rm {W}/after-{op}-{t}')
    print(f'{os.uname().release.split("-")[0]} {fs:5} {how:5} {OPS[op][2]}: lost {lost} of {tries}', flush=True)
