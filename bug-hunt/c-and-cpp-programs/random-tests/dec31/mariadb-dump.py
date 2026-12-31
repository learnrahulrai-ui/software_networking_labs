#!/usr/bin/env python3
# usage: myd.py <socket> <first seed> <seconds> [seeds to show]     random MariaDB tables, mariadb-dump, load, compare
import difflib, os, random, re, subprocess, sys, time
SO, SEED, SECS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); SHOW = list(map(int, sys.argv[4:])); PID = os.getpid()
def my(db, sql, *o): return subprocess.run(["mariadb", "-S", SO, "-uroot", "--default-character-set=utf8mb4", "-N", "--binary-as-hex", "--force", *o, *([db] if db else [])], input=sql, capture_output=True, text=True, errors="surrogateescape", timeout=60)
def dump(db): return subprocess.run(["mariadb-dump", "-S", SO, "-uroot", "--routines", "--events", "--skip-dump-date", *OPT, db], capture_output=True, timeout=60)
OPT = os.environ.get("OPT", "").split()
TY = {"int": ["0", "-5", "2147483647"], "bigint unsigned": ["0", "18446744073709551615"], "tinyint(1)": ["0", "1", "-128"], "decimal(20,5)": ["1.5", "-99999.12345"], "float": ["0.1", "0.5", "-2"], "double": ["0.1", "1/3", "1.7976931348623157e308", "2.2250738585072014e-308", "-0.0"], "bit(9)": ["b'101'", "511"], "varchar(30)": ["'x'", "''", "'a''b\\\\c\\n\\0\\Z'", "'é😀'", "' lead '", "'NULL'", "'\\\\N'"], "char(5) character set latin1": ["'é'", "'ab '"], "text": ["'x'", "repeat('q',5000)", "''"], "blob": ["x'00FF1A0A0D27'", "''"], "varbinary(9)": ["x'0001'", "'a  '"], "binary(4)": ["x'01'", "'ab'"], "date": ["'2020-02-29'", "'0000-00-00'", "'9999-12-31'"], "datetime(6)": ["'2020-01-01 10:00:00.123456'", "'0000-00-00 00:00:00'"], "timestamp(3) null": ["'2020-03-29 02:30:00.5'", "'1970-01-01 00:00:01'", "'2037-10-25 01:30:00'", "'2020-10-25 00:30:00'"], "time(2)": ["'-838:59:59'", "'12:00:00.25'"], "year": ["2020", "0"], "enum('a','b','','é')": ["'a'", "'é'", "''"], "set('x','y')": ["'x,y'", "''"], "json": ["'{\"a\": [1, null]}'"], "uuid": ["uuid()"], "inet6": ["'::1'", "'1.2.3.4'"], "inet4": ["'1.2.3.4'"], "point": ["point(1,2.5)", "point(1/3,1e-9)"], "geometry": ["st_geomfromtext('linestring(0 0,1 1)', 4326)"], "vector(2)": ["vec_fromtext('[0.1,3]')"], "mediumtext compressed": ["repeat('z',3000)", "'k'"], "varchar(9) collate utf8mb4_bin": ["'Aa'"], "int zerofill": ["7"], "longblob": ["repeat(x'00',3000)"]}
def gen(R):
    S = ["set sql_mode='NO_ENGINE_SUBSTITUTION'"]; T = {}; n = 0
    def cd(c, t):
        o = f"`{c}` {t}"; x = R.random(); v = R.choice(TY[t]); noexp = any(k in t for k in ("text", "blob", "json", "geom", "point", "vector"))
        if x < .15 and t != "uuid": o += f" default ({v})" if noexp or "(" in v or "/" in v or R.random() < .3 else f" default {v}"
        elif x < .25: o += " not null" if "null" not in t else ""
        if R.random() < .06: o += " invisible"
        if R.random() < .08: o += f" comment 'it''s \\\\ {R.choice(['é', ';', '--', '*/'])}'"
        return o
    for _ in range(R.choice([1, 2, 3])):
        n += 1; t = R.choice([f"t{n}", f"t{n}", f"we ird`{n}".replace("`", "``"), f"ta é{n}", f"select{n}"]); cs = {R.choice(["", "", "", "sp ace", "é", "order", "q\"", "b``t"]) + f"c{i}": R.choice(list(TY)) for i in range(R.choice([1, 3, 5]))}
        L = [cd(c, y) for c, y in cs.items()]; k = R.random()
        if k < .4: L.insert(0, "id int auto_increment primary key")
        elif k < 0: L.insert(0, "id bigint not null default (next value for sq) primary key"); S.append("create sequence if not exists sq start with 5 increment by 3 cache 7 cycle maxvalue 1000")
        elif k < .6: L.insert(0, "id int, s date default '2020-01-01', e date default '2021-01-01', period for p(s,e)")
        else: L.insert(0, "id int")
        c0 = R.choice(list(cs)); y0 = cs[c0]
        if R.random() < .3: L.append(R.choice([f"g1 int as (id * 2) {R.choice(['virtual', 'persistent', 'stored invisible'])}", f"g1 varchar(99) as (concat(`{c0}`,'\\'')) {R.choice(['virtual', 'persistent'])}", f"g1 double as (id/3) persistent"]))
        if R.random() < .25: L.append(R.choice([f"constraint `ck{n}` check (id > -1)", f"check (`{c0}` is not null or id is not null)"]))
        if R.random() < .4: L.append(R.choice(["key", "unique key", "key"]) + f" `k{n}` (`{c0}`" + ("(3)" if any(k in y0 for k in ("text", "blob", "json")) else "") + R.choice(["", " desc"]) + ")" + R.choice(["", " ignored", " comment 'k'"]))
        if R.random() < .1: L.append(f"key ki{n} (id) using btree")
        o = R.choice(["", "", " engine=innodb", " engine=aria", " engine=myisam", " row_format=compressed", " with system versioning", " engine=memory", " engine=csv" if 0 else ""]) + R.choice(["", "", " default charset=latin1", " collate=utf8mb4_unicode_520_ci", " auto_increment=77", " comment='x''y'", " page_compressed=1"])
        if R.random() < .15 and "primary" not in L[0]: o += R.choice([" partition by hash(id) partitions 3", " partition by range(id) (partition p0 values less than (10), partition p1 values less than maxvalue)", " partition by list(id) (partition a values in (1,2,null), partition b default)"])
        S.append(f"create table `{t}` ({', '.join(L)}){o}"); T[t] = cs
        for i in range(R.choice([0, 1, 5, 12])):
            ks = R.sample(list(cs), R.randrange(len(cs) + 1)); S.append(f"insert into `{t}` (" + ", ".join(["id"] * (R.random() < .7) + [f"`{k}`" for k in ks]) + ") values (" + ", ".join(([str(i + R.choice([0, 0, 40]))] if S[-1] and 0 else []) + []) + "@@)")
            q = S.pop(); hasid = q.split("(")[1].startswith("id"); S.append(q.replace("@@", ", ".join(([str(i)] if hasid else []) + [R.choice(TY[cs[k]] + (["null"] if R.random() < .3 else [])) for k in ks])))
    for _ in range(R.choice([2, 5, 9])):
        t = R.choice(list(T)); c = R.choice(list(T[t])); y = R.choice(list(TY)); u = R.choice(list(T)); m = R.randrange(99)
        S.append(R.choice([f"alter table `{t}` add column `n{m}` {y}" + R.choice(["", " first", f" after `{c}`"]), f"alter table `{t}` drop column `{c}`", f"alter table `{t}` modify `{c}` {y}", f"alter table `{t}` rename column `{c}` to `r{m}`", f"alter table `{t}` add foreign key (id) references `{u}`(id) on delete cascade", f"create view v{m} as select `{c}` as `x y`, id from `{t}` where id > 1", f"create view v{m} as select * from `{t}` a left join (select 1 as z) b on a.id = b.z order by 1", f"create trigger tr{m} before insert on `{t}` for each row set new.id = new.id + 0", f"create trigger tr{m} after update on `{t}` for each row begin declare a int; set a = 1; -- c\n end", f"delete from `{t}` limit 1", f"update `{t}` set `{c}` = {R.choice(TY[T[t][c]])} where id % 2 = 0", f"alter table `{t}` add system versioning", f"alter table `{t}` alter column `{c}` drop default", f"alter table `{t}` alter column `{c}` set default null", f"create function f{m}(a varchar(9) character set latin1) returns varchar(20) deterministic return concat(a,'\\'\\\\é')", f"create procedure pr{m}(in a int, out b datetime(3)) begin select ';;', a; end", f"create event ev{m} on schedule every 1 day starts '2030-01-01 02:30:00' do select 1", f"alter table `{t}` auto_increment = 500", f"insert into `{t}` (id) values (null)", f"insert into `{t}` () values ()", f"create or replace sequence s{m} start with {m} minvalue -5 increment -2", f"select next value for sq", f"select setval(sq, 50, 0)", f"alter table `{t}` add column if not exists w{m} int not null default 5 without system versioning", f"alter table `{t}` add index ix{m} (id, `{c}`)", f"create table l{m} like `{t}`", f"create table c{m} as select * from `{t}`", f"alter table `{t}` convert to character set latin1", f"alter table `{t}` add unique (id, p without overlaps)", f"create view v{m} as select f{m}('a') q"]))
    return S
def norm(b): return [l for l in b.split(b"\n") if l and not l.startswith(b"--")]
def content(db):
    o = {}
    for l in my("information_schema", f"select table_name from tables where table_schema='{db}' and table_type in ('BASE TABLE','SYSTEM VERSIONED') order by 1").stdout.splitlines():
        cs = my("information_schema", f"select column_name from columns where table_schema='{db}' and table_name={'0x' + l.encode().hex()} and column_name not like 'zz' order by ordinal_position").stdout.splitlines(); q = lambda s: "`" + s.replace("`", "``") + "`"
        o[l] = sorted(my(db, f"select {', '.join(f'hex({q(c)}), {q(c)}+0e0 is null' if 0 else f'hex(cast({q(c)} as binary)), {q(c)} is null' for c in cs)}, {', '.join(f'hex({q(c)})' for c in cs)} from {q(l)}").stdout.splitlines())
    return o
def round_(seed, show=False):
    R = random.Random(seed); a, b = f"a{PID}", f"b{PID}"
    my(None, "".join(f"drop database if exists {x}; create database {x} character set {R.choice(['utf8mb4', 'latin1', 'utf8mb4'])};" for x in (a, b))); my(None, f"alter database {b} character set utf8mb4")
    S = gen(R); r = my(a, "delimiter $$\n" + "\n$$\n".join(S) + "\n$$\n"); errs = r.stderr.count("ERROR"); tz = R.choice(["+00:00", "+00:00"])
    d1 = dump(a)
    if d1.returncode: return "dump failed: " + re.sub(r"\d+", "N", d1.stderr.decode(errors="replace"))[:120], S, [], errs
    r = subprocess.run(["mariadb", "-S", SO, "-uroot", b], input=d1.stdout, capture_output=True, timeout=60)
    if r.returncode or b"ERROR" in r.stderr: return "restore failed: " + re.sub(r"\d+", "N", " ".join(l for l in r.stderr.decode(errors="replace").splitlines() if l.startswith("ERROR"))[:130]), S, [r.stderr.decode(errors="replace")], errs
    c1, c2 = content(a), content(b)
    if c1 != c2:
        t = next(k for k in c1 if c1.get(k) != c2.get(k)); return "content differs", S, [t] + [f"{x[:300]}\n   {y[:300]}" for x, y in zip(c1[t], c2.get(t, [])) if x != y][:3] + [f"{len(c1[t])} rows, {len(c2.get(t, []))} rows"], errs
    d2 = dump(b); x, y = [l.replace(a.encode(), b"DB") for l in norm(d1.stdout)], [l.replace(b.encode(), b"DB") for l in norm(d2.stdout)]
    if x != y: df = [l.decode(errors="replace") for l in difflib.diff_bytes(difflib.unified_diff, x, y, n=0, lineterm=b"") if l[:1] in b"+-" and l[:3] not in (b"+++", b"---")]; return "dumps differ: " + re.sub(r"\w*\d+", "N", " ".join(df[:2]))[:160], S, df[:10], errs
    return None, S, [], errs
if SHOW:
    for s in SHOW: b, S, x, e = round_(s); print("=====", s, b); print(";\n".join(S)); print("\n".join(x))
    sys.exit()
end = time.time() + SECS; s = SEED; C = {}; er = tot = 0
while time.time() < end:
    b, S, x, e = round_(s); er += e; tot += len(S)
    if b: C.setdefault(b, []).append(s)
    s += 1
print(f"rounds {s-SEED}, commands {tot}, refused {er}, bad {sum(map(len, C.values()))}")
for k, v in sorted(C.items(), key=lambda a: -len(a[1]))[:40]: print(len(v), repr(k), v[:5])
