# w.py HOW DEFRAG [mount options]    HOW: fdatasync | odsync | direct | fsync      DEFRAG: defrag | none
# a file, a defragmenter, one saved write that returned success, the disk as it is at that instant
import os, sys, subprocess, time, mmap
how, mode = sys.argv[1], sys.argv[2]; opts = sys.argv[3] if len(sys.argv) > 3 else '-'; wait = float(sys.argv[4]) if len(sys.argv) > 4 else 0
W = '/tmp/w'; M = W + '/m'; M2 = W + '/m2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
sh(f'mkdir -p {M} {M2}; truncate -s 64M {W}/disk; mkfs.ext4 -q -F {W}/disk'); loop = sh(f'losetup -f --show {W}/disk')[1]
sh(f'dmsetup create --noudevsync z --table "0 {64*2048} linear {loop} 0"; dmsetup mknodes z')
sh(f'mount -t ext4 {"-o " + opts if opts != "-" else ""} /dev/mapper/z {M}')
lost = 0; T = 10
for r in range(T):
    p = f'{M}/db{r}'; q = f'{M}/gap{r}'                       # two files written in turns, so db is in pieces
    a, b = os.open(p, os.O_CREAT | os.O_RDWR), os.open(q, os.O_CREAT | os.O_RDWR)
    for k in range(20):
        os.pwrite(a, b'o' * 16384, k * 16384); os.fsync(a); os.pwrite(b, b'x' * 16384, k * 16384); os.fsync(b)
    sh(f'sync -f {M}'); time.sleep(.1)
    if mode == 'defrag': d = sh(f'e4defrag {p}')
    if wait: time.sleep(wait)
    page = mmap.mmap(-1, 4096); page.write(b'NEW!' * 1024)
    if how in ('fdatasync', 'fsync'): os.pwrite(a, page, 40960); getattr(os, how)(a)
    else:
        f = os.open(p, os.O_RDWR | os.O_DSYNC | (os.O_DIRECT if how == 'direct' else 0)); os.pwrite(f, page, 40960); os.close(f)
    sh(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s; dmsetup resume --noudevsync z')
    l = sh(f'losetup -f --show {W}/s')[1]; sh(f'mount -t ext4 {l} {M2}'); g = open(f'{M2}/db{r}', 'rb').read()
    lost += g[40960:45056] != b'NEW!' * 1024
    if lost == 1 and g[40960:45056] != b'NEW!' * 1024: print(f'the saved block now reads {g[40960:40968]!r}, size {len(g)}')
    sh(f'umount {M2}; losetup -d {l}'); os.close(a); os.close(b); os.unlink(p); os.unlink(q)
print(f'RESULT {how:9} {mode:6} [{opts}] wait {wait}: saved write lost in {lost} of {T} power cuts')
