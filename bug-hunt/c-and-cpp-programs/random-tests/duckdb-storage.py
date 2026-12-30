# usage: st.py <seed> <file|mem> <opt|noopt> : same random commands, prints one hash per check
import duckdb, hashlib, os, random, sys
seed, mode, opt = int(sys.argv[1]), sys.argv[2], sys.argv[3]; R = random.Random(seed); K = random.Random(seed * 7 + 1)
F = f"/dev/shm/d{seed}_{os.getpid()}.db"
def con():
    c = duckdb.connect(F if mode == "file" else ":memory:"); c.execute(f"set threads={R0}"); c.execute("set preserve_insertion_order=true")
    if opt == "noopt": c.execute("pragma disable_optimizer")
    if mode == "file" and CT: c.execute(f"set checkpoint_threshold='{CT}'")
    return c
R0 = R.choice([1, 2, 4]); CT = R.choice(["", "10KB", "1GB"]); c = con(); show = len(sys.argv) > 4
TY = ["integer", "bigint", "varchar", "double", "boolean", "date", "integer[]", "struct(a integer, b varchar)", "decimal(9,2)", "tinyint", "hugeint", "map(varchar, integer)", "varchar[]", "timestamp", "utinyint", "variant" if 0 else "integer", "bit", "blob", "interval", "uuid" if 0 else "varchar", "struct(x struct(y integer[]), z double)", "integer[3]"]
def ex(R, t, i):
    k = R.choice([3, 7, 100, 5000]); n = R.choice([i, f"({i} % {k})", f"({i} // {k})", "7", f"(hash({i}) % {k * 10})::bigint", f"case when {i} % {k} = 0 then {i} else 5 end"])
    if t == "integer" : e = f"({n})::integer"
    elif t == "bigint": e = f"({n})::bigint * {R.choice([1, 1000000007, -3])}"
    elif t == "hugeint": e = f"({n})::hugeint * {R.choice([1, 10**25])}"
    elif t == "tinyint": e = f"(({n}) % 100)::tinyint"
    elif t == "utinyint": e = f"(({n}) % 200)::utinyint"
    elif t == "varchar": e = R.choice([f"'v' || ({n})", f"repeat('ab', (({n}) % 9)::int)", f"'long text number ' || ({n}) || ' and more of it'", "''", f"repeat('x', 5000) || ({n})" if R.random() < .3 else f"({n})::varchar"])
    elif t == "double": e = R.choice([f"({n}) / 8.0", f"({n}) * 0.1", f"case when {i} % 11 = 0 then 'nan'::double else ({n})::double end"])
    elif t == "boolean": e = f"({n}) % 2 = 0"
    elif t == "date": e = f"date '2020-01-01' + (({n}) % 9000)::int"
    elif t == "timestamp": e = f"timestamp '2020-01-01' + interval (({n}) % 9000) second"
    elif t == "interval": e = f"interval (({n}) % 90) day"
    elif t == "integer[]": e = f"case when {i} % 5 = 0 then [] when {i} % 7 = 0 then [null, 3] else [({n})::int, {i}::int] end"
    elif t == "integer[3]": e = f"[({n})::int, null, 4]::integer[3]"
    elif t == "varchar[]": e = f"['a', ({n})::varchar, null]"
    elif t.startswith("struct(a"): e = f"{{'a': ({n})::int, 'b': case when {i} % 4 = 0 then null else 's' || ({n}) end}}"
    elif t.startswith("struct(x"): e = f"{{'x': {{'y': [({n})::int]}}, 'z': ({n}) / 2.0}}"
    elif t.startswith("map"): e = f"map {{'k' || (({n}) % 3): ({n})::int}}"
    elif t.startswith("decimal"): e = f"((({n}) % 99999) / 4.0)::decimal(9,2)"
    elif t == "bit": e = f"(({n})::int)::bit"
    elif t == "blob": e = f"encode('b' || ({n}))"
    q = R.random()
    if q < .3: e = f"case when {i} % {R.choice([2, 3, 100, 2048])} = {R.choice([0, 1])} then null else {e} end"
    elif q < .34: e = "null"
    return f"({e})::{t}"
T = {}; PK = {}; nt = 0; log = []
def run(q):
    if show: print("  ", q[:600], ";")
    try: return c.execute(q).fetchall()
    except Exception as e:
        m = str(e).split("\n")[0]
        if show: print("   --", m[:200])
        return "ERR " + m.split(":")[0]
def check(tag):
    for t in T:
        r = run(f"select count(*), md5(string_agg(md5(x::varchar), '' order by x::varchar)) from {t} x"); print(tag, t, r if isinstance(r, str) else (r[0][0], r[0][1][:12] if r[0][1] else None))
def pred(R, t):
    c0 = R.choice(list(T[t])); k = R.choice([2, 3, 10, 1000]); return R.choice([f"id % {k} = {R.randrange(k)}", f"id between {R.randrange(9000)} and {R.randrange(9000, 200000)}", f"{c0} is null", f"id < {R.randrange(5000)}", f"id = {R.randrange(3000)}", f"hash(id) % {k} = 0"])
tx = False
for step in range(R.choice([6, 12, 25])):
    a = R.random()
    if not T or (a < .05 and len(T) < 3):
        nt += 1; t = f"t{nt}"; T[t] = {f"c{j}": R.choice(TY) for j in range(R.choice([1, 2, 4]))}
        pk = R.choice(["", "", " primary key", " not null"]); PK[t] = "primary" in pk
        run(f"create table {t} (id bigint{pk}, " + ", ".join(f"{k} {v}" for k, v in T[t].items()) + ")"); a = .1
    t = R.choice(list(T)); n = R.choice([1, 5, 100, 1000, 2048, 3000, 3000, 20000, 60000 if R.random() < .3 else 200]); b = R.choice([0, 0, 1000, 50000, R.randrange(300000)]); q = None
    if a < .3: q = f"insert into {t} select i, " + ", ".join(ex(R, y, "i") for y in T[t].values()) + f" from range({b}, {b + n}) r(i)" + (R.choice(["", " on conflict do nothing", " on conflict do nothing"]) if PK.get(t) else "")
    elif a < .45: k = R.choice(list(T[t])); q = f"update {t} set {k} = {ex(R, T[t][k], 'id')} where {pred(R, t)}"
    elif a < .55: q = f"delete from {t} where {pred(R, t)}"
    elif a < .6: k = f"n{step}"; y = R.choice(TY); q = f"alter table {t} add column {k} {y}" + R.choice(["", f" default {ex(R, y, '3')}"]); T[t][k] = y
    elif a < .63 and len(T[t]) > 1 and not tx: k = R.choice(list(T[t])); q = f"alter table {t} drop column {k}"; del T[t][k]
    elif a < .66: ks = [k for k, y in T[t].items() if y in ("integer", "tinyint", "boolean", "date")]; q = f"alter table {t} alter {ks[0]} type varchar" if ks and not tx else None; T[t].update({ks[0]: "varchar"} if q else {})
    elif a < .7: k = R.choice(["id"] + [k for k, y in T[t].items() if y in ("integer", "varchar", "date", "bigint")]); q = f"create index ix{step} on {t} ({k})"
    elif a < .78 and mode: q = "begin" if not tx else R.choice(["commit", "rollback"]); 
    elif a < .84: u = R.choice(list(T)); k = R.choice(list(T[t])); q = f"merge into {t} using (select * from range({b}, {b + min(n, 3000)}) s(i)) on (i = id) when matched and i % 3 = 0 then delete when matched then update set {k} = {ex(R, T[t][k], 'i')} when not matched then insert (id, {k}) values (i, {ex(R, T[t][k], 'i')})"
    elif a < .88: q = f"insert into {t} select id + 1000000, " + ", ".join(T[t]) + f" from {t} where {pred(R, t)}"
    elif a < .93: T_ = f"u{step}"; q = f"create table {T_} as select * from {t}" + R.choice(["", " order by id desc", f" where {pred(R, t)}"]); 
    if q == "begin": save = {k: dict(v) for k, v in T.items()}
    if q:
        r = run(q); print(step, q.split()[0], r if isinstance(r, str) or q.split()[0] in ("begin", "commit", "rollback") else r)
        if q == "begin": tx = True
        elif q in ("commit", "rollback"):
            tx = False
            if q == "rollback": T = save
        elif isinstance(r, str) and tx: run("rollback"); tx = False; T = save
        elif a >= .88 and a < .93 and not isinstance(r, str) : T[T_] = dict(T[t])
    z = K.random()
    if mode == "file" and not tx:
        if z < .3: run("checkpoint")
        if z < .15 or z > .85:
            if show: print("   -- reopen")
            c.close(); c = con()
    if R.random() < .4 or step > 20: check(step)
if tx: run("commit")
if mode == "file": c.close(); c = con()
check("end"); print("bug: internal" if any("INTERNAL" in str(x) for x in log) else ""); c.close()
if mode == "file": os.remove(F)
