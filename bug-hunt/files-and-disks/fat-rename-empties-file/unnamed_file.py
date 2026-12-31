# unnamed_file.py TIMES tmp|name : a finished save on FAT32, then a power cut. tmp: O_TMPFILE + fsync + linkat + fsync(folder), as systemd's link_tmpfile. name: open, write, fsync, close, fsync(folder)
import ctypes, os, subprocess, sys
libc = ctypes.CDLL(None, use_errno=True); W = '/tmp/cut'; B = W + '/b'; B2 = W + '/b2'; N = int(sys.argv[1]); how = sys.argv[2]
def must(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); assert p.returncode == 0, (c, p.stdout + p.stderr); return p.stdout.strip()
must(f'mkdir -p {B} {B2}; truncate -s 64M {W}/disk; mkfs.vfat -F 32 -s 1 {W}/disk'); loop = must(f'losetup -f --show {W}/disk')
must(f'dmsetup create --noudevsync z --table "0 131072 linear {loop} 0"; dmsetup mknodes z; mount -t vfat /dev/mapper/z {B}; mkdir -p {B}/EFI/BOOT; sync -f {B}')
sizes = {}; data = b'MZ boot loader ' * 7000
for i in range(N):
    d = f'{B}/EFI/BOOT'; p = f'{d}/BOOT{i}.EFI'
    if how == 'tmp':
        f = os.open(d, os.O_TMPFILE | os.O_RDWR, 0o644); os.write(f, data); os.fsync(f); r = libc.linkat(-100, f'/proc/self/fd/{f}'.encode(), -100, p.encode(), 0x400); assert r == 0, os.strerror(ctypes.get_errno()); os.close(f)
    else: f = os.open(p, os.O_CREAT | os.O_RDWR, 0o644); os.write(f, data); os.fsync(f); os.close(f)
    f = os.open(d, os.O_RDONLY); os.fsync(f); os.close(f)
    must(f'dmsetup suspend --noudevsync --noflush --nolockfs z; cp --sparse=always {W}/disk {W}/s; dmsetup resume --noudevsync z'); l = must(f'losetup -f --show {W}/s'); must(f'mount -t vfat -o ro {l} {B2}')
    try: g = open(f'{B2}/EFI/BOOT/BOOT{i}.EFI', 'rb').read(); s = 'whole' if g == data else f'{len(g)} bytes'
    except FileNotFoundError: s = 'missing'
    sizes[s] = sizes.get(s, 0) + 1; must(f'umount {B2}; losetup -d {l}'); must(f'sync -f {B}')
print(f'RESULT {how}: after the power cut {sizes}', flush=True)
