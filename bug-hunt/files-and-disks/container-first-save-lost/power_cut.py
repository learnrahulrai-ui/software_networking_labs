# s.py FS TRIES seq...     one short sequence on a container's file system (or the plain one), then a power cut
import os, sys, subprocess, time
fs, tries, seqs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; W = '/tmp/w'; B = W + '/b'; M = W + '/m'; B2 = W + '/b2'; M2 = W + '/m2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
SZ = {'ext4': 128, 'xfs': 320, 'btrfs': 256, 'f2fs': 200}[fs]; OLD = b'the old text ' * 2000; NEW = b'NEW TEXT, SAVED'
def up():
    global loop; loop = sh(f'losetup -f --show {W}/disk')[1]; sh(f'dmsetup create --noudevsync z --table "0 {SZ*2048} linear {loop} 0"; dmsetup mknodes z'); r = sh(f'mount -t {fs} /dev/mapper/z {B}'); assert r[0] == 0, r
sh(f'mkdir -p {B} {M} {B2} {M2}; truncate -s {SZ}M {W}/disk; ' + {'ext4': 'mkfs.ext4 -q -F', 'xfs': 'mkfs.xfs -q -f', 'btrfs': 'mkfs.btrfs -q -f', 'f2fs': 'mkfs.f2fs -q -f'}[fs] + f' {W}/disk'); up()
def dsync(d): f = os.open(d, os.O_RDONLY); os.fsync(f); os.close(f)
def change(T, how):
    f = os.open(T + '/a/conf', os.O_RDWR | (os.O_DSYNC if how == 'odsync' else 0)); os.pwrite(f, NEW, 0)
    if how == 'fdatasync': os.fdatasync(f)
    if how == 'fsync': os.fsync(f)
    if how == 'msync':
        import mmap; m = mmap.mmap(f, len(OLD)); m[:len(NEW)] = NEW; m.flush(); m.close()
    os.close(f); return 'a/conf', NEW + OLD[len(NEW):]
def ren(T, x): os.rename(T + '/a/conf', T + '/a/conf.bak'); dsync(T + '/a'); return 'a/conf.bak', OLD
def tmp(T, x):                                            # the copy that the container layer makes, done by hand on the plain file system
    f = os.open(T + '/a', os.O_TMPFILE | os.O_RDWR, 0o644); os.write(f, OLD); os.fsync(f); os.link(f'/proc/self/fd/{f}', T + '/a/t1'); os.close(f)
    if x == 'rename': os.rename(T + '/a/t1', T + '/a/t2')
    dsync(T + '/a'); return ('a/t2' if x == 'rename' else 'a/t1'), OLD
def new(T, x):
    f = os.open(T + '/a/t1', os.O_CREAT | os.O_RDWR, 0o644); os.write(f, OLD); os.fsync(f); os.close(f)
    if x == 'rename': os.rename(T + '/a/t1', T + '/a/t2')
    dsync(T + '/a'); return ('a/t2' if x == 'rename' else 'a/t1'), OLD
S = dict(fdatasync=change, odsync=change, fsync=change, msync=change, ren=ren, tmp_link=tmp, tmp_rename=tmp, new_link=new, new_rename=new)
for sq in seqs:
    kind, name = sq.split(':'); bad = 0; note = ''
    for t in range(tries):
        sh(f'rm -rf {B}/l {B}/u {B}/w; mkdir -p {B}/l/a {B}/u {B}/w'); open(B + '/l/a/conf', 'wb').write(OLD); sh(f'sync -f {B}')
        o = lambda b, m: sh(f'mount -t overlay ov -o lowerdir={b}/l,upperdir={b}/u,workdir={b}/w {m}')
        if kind == 'ovl': o(B, M)
        where, want = S[name](M if kind == 'ovl' else B + '/l', name.split('_')[-1])
        sh(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s; dmsetup resume --noudevsync z')
        if kind == 'ovl': sh(f'umount {M}')
        if fs == 'btrfs': sh(f'umount {B}; dmsetup remove --noudevsync --retry z; losetup -d {loop}')
        l = sh(f'losetup -f --show {W}/s')[1]; r = sh(f'mount -t {fs} {"-o nouuid" if fs == "xfs" else ""} {l} {B2}')
        if kind == 'ovl': o(B2, M2)
        try: g = open((M2 if kind == 'ovl' else B2 + '/l') + '/' + where, 'rb').read()
        except OSError as e: g = str(e).encode()
        if g != want: bad += 1; note = f'reads {g[:15]!r} length {len(g)}, want {want[:15]!r} length {len(want)}'
        sh(f'umount {M2}; umount {B2}; losetup -d {l}')
        if fs == 'btrfs': up()
    print(f'RESULT {fs:5} {kind:5} {name:10}: lost in {bad} of {tries} power cuts  {note}', flush=True)
