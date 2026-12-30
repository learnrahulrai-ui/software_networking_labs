#!/usr/bin/env python3
# power_cut.py FS TRIES STEP:SAVE ...
# FS: btrfs, xfs or ext4. A scratch disk in /tmp/cut, one container folder, one harmless step, one save by somebody else,
# then a copy of the disk as it is at that instant. That copy is what a power cut leaves. It is mounted and read.
# STEP: chmod chown touch rename link openrw nothing     SAVE: editor folder newfile nothing     needs root
import os, subprocess, sys
fs, tries = sys.argv[1], int(sys.argv[2])
W = '/tmp/cut'; B = W + '/b'; M = W + '/m'; B2 = W + '/b2'; M2 = W + '/m2'
OLD = b'settings that came with the image\n' * 60
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
MB = {'ext4': 128, 'xfs': 320, 'btrfs': 256}[fs]
DM = sh('dmsetup version')[0] == 0                         # with device mapper: writes are held while the disk is copied
def up():
    global loop; loop = dev = must(f'losetup -f --show {W}/disk')
    if DM: must(f'dmsetup create --noudevsync cut --table "0 {MB * 2048} linear {loop} 0"'); sh('dmsetup mknodes cut'); dev = '/dev/mapper/cut'
    must(f'mount -t {fs} {dev} {B}')
def down():
    sh(f'umount {M}'); must(f'umount {B}')
    if DM: must('dmsetup remove --noudevsync --retry cut')
    must(f'losetup -d {loop}')
def cut():                                               # the disk at this instant
    if DM: must('dmsetup suspend --noudevsync --noflush --nolockfs cut')
    must(f'cp --sparse=always {W}/disk {W}/after')
    if DM: must('dmsetup resume --noudevsync cut')
def overlay(b, m): must(f'mount -t overlay ov -o lowerdir={b}/image,upperdir={b}/diff,workdir={b}/work {m}')
def save(p): f = os.open(p, os.O_RDONLY); os.fsync(f); os.close(f)
E = M + '/etc'; A = E + '/app.conf'
def new(name, data): f = os.open(name, os.O_CREAT | os.O_RDWR, 0o644); os.write(f, data); os.fsync(f); os.close(f)
def editor(): new(E + '/hosts~', b'127.0.0.1 new\n'); os.rename(E + '/hosts~', E + '/hosts'); save(E)
STEP = dict(chmod=lambda: os.chmod(A, 0o600), chown=lambda: os.chown(A, 1, 1), touch=lambda: os.utime(A), rename=lambda: os.rename(A, A + '.bak'),
            link=lambda: os.link(A, E + '/app.link'), openrw=lambda: os.close(os.open(A, os.O_RDWR)), nothing=lambda: 0)
SAVE = dict(editor=editor, folder=lambda: save(E), newfile=lambda: new(E + '/new', b'n'), nothing=lambda: 0)
must(f'mkdir -p {B} {M} {B2} {M2}; truncate -s {MB}M {W}/disk; ' + {'ext4': 'mkfs.ext4 -q -F', 'xfs': 'mkfs.xfs -q -f', 'btrfs': 'mkfs.btrfs -q -f'}[fs] + f' {W}/disk')
up()
for sq in sys.argv[3:]:
    step, how = sq.split(':'); bad = 0; note = ''
    for t in range(tries):
        must(f'rm -rf {B}/image {B}/diff {B}/work; mkdir -p {B}/image/etc {B}/diff {B}/work')
        for n in ('app.conf', 'hosts'): open(f'{B}/image/etc/{n}', 'wb').write(OLD)
        overlay(B, M); open(E + '/earlier', 'w').write('x'); must(f'sync -f {B}')      # something in this folder changed before
        STEP[step](); SAVE[how](); cut(); down()
        l = must(f'losetup -f --show {W}/after'); must(f'mount -t {fs} {l} {B2}'); overlay(B2, M2)
        for n in ('app.conf', 'app.conf.bak'):
            try: got = open(f'{M2}/etc/{n}', 'rb').read()
            except FileNotFoundError: continue
            if got != OLD: bad += 1; note = f'({n}: {len(got)} bytes left of {len(OLD)})'
        must(f'umount {M2}; umount {B2}; losetup -d {l}'); up()
    print(f'{os.uname().release.split("-")[0]} {fs:5} {step:7} then {how:7}: file destroyed in {bad} of {tries} power cuts {note}', flush=True)
down()
