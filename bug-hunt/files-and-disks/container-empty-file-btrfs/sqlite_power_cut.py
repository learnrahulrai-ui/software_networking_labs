#!/usr/bin/env python3
# sqlite_power_cut.py MODE container|plain TRIES [,fsync=strict]
# An SQLite database that comes with the image, on btrfs. The program commits one row and SQLite says "done". Power cut.
import os, sqlite3, subprocess, sys
mode, kind, T = sys.argv[1], sys.argv[2], int(sys.argv[3]); extra = sys.argv[4] if len(sys.argv) > 4 else ''
W = '/tmp/cut'; B = W + '/b'; M = W + '/m'; B2 = W + '/b2'; M2 = W + '/m2'
def sh(c):
    p = subprocess.run(c, shell=True, capture_output=True, text=True); return p.returncode, (p.stdout + p.stderr).strip()
def must(c):
    r = sh(c); assert r[0] == 0, (c, r); return r[1]
DM = sh('dmsetup version')[0] == 0
def up():
    global loop; loop = dev = must(f'losetup -f --show {W}/disk')
    if DM: must(f'dmsetup create --noudevsync cut --table "0 {256 * 2048} linear {loop} 0"'); sh('dmsetup mknodes cut'); dev = '/dev/mapper/cut'
    must(f'mount -t btrfs {dev} {B}')
def down():
    sh(f'umount {M}'); must(f'umount {B}')
    if DM: must('dmsetup remove --noudevsync --retry cut')
    must(f'losetup -d {loop}')
def cut():
    if DM: must('dmsetup suspend --noudevsync --noflush --nolockfs cut')
    must(f'cp --sparse=always {W}/disk {W}/after')
    if DM: must('dmsetup resume --noudevsync cut')
def overlay(b, m): must(f'mount -t overlay ov -o lowerdir={b}/image,upperdir={b}/diff,workdir={b}/work{extra} {m}')
must(f'mkdir -p {B} {M} {B2} {M2}; truncate -s 256M {W}/disk; mkfs.btrfs -q -f {W}/disk'); up(); bad = 0
for t in range(T):
    must(f'rm -rf {B}/image {B}/diff {B}/work; mkdir -p {B}/image/data {B}/diff {B}/work')
    c = sqlite3.connect(f'{B}/image/data/app.db'); c.execute(f'pragma journal_mode={mode}'); c.execute('create table t(x)')
    c.executemany('insert into t values(?)', [('x' * 500,)] * 1000); c.commit(); c.close()
    D = (M if kind == 'container' else B + '/image') + '/data'
    if kind == 'container': overlay(B, M); open(D + '/earlier', 'w').write('x')
    must(f'sync -f {B}'); before = os.path.getsize(D + '/app.db')
    c = sqlite3.connect(D + '/app.db'); c.execute("insert into t values('order 1')"); c.commit(); cut(); c.close(); down()
    l = must(f'losetup -f --show {W}/after'); must(f'mount -t btrfs {l} {B2}')
    if kind == 'container': overlay(B2, M2)
    P = (M2 if kind == 'container' else B2 + '/image') + '/data/app.db'; left = os.path.getsize(P)
    try: r = f"{sqlite3.connect(P).execute('select count(*) from t').fetchone()[0]} rows"
    except Exception as e: r = str(e)
    bad += r != '1001 rows'; sh(f'umount {M2}'); must(f'umount {B2}; losetup -d {l}'); up()
down()
print(f'{os.uname().release.split("-")[0]} sqlite {mode} {kind}{extra}: wrong after {bad} of {T} power cuts. Last try: {before} bytes before, {left} after, wanted 1001 rows, SQLite says: {r}', flush=True)
