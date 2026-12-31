import os, sys, random, subprocess, time, shutil
SEED, SECS, B = int(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3]); W = f"/dev/shm/sq{os.getpid()}"; os.makedirs(W, exist_ok=True); C = {}
def sql(db, s, *o): return subprocess.run([B + "/sqlite3", *o, db], input=s, capture_output=True, text=True, errors="surrogateescape", timeout=30)
def content(db):
    t = sql(db, "select name from sqlite_schema where type='table' and name not like 'sqlite_%' and sql not like 'CREATE VIRTUAL%' and name not like 'ft\\_%' escape '\\' order by 1;").stdout.rstrip("\n").split("\n"); o = {}
    for x in t:
        cols = [l.split("|")[1] for l in sql(db, f"pragma table_xinfo('{x.replace(chr(39), chr(39)*2)}');").stdout.strip().split("\n")]; cols = [c.replace('"', '""') for c in cols]; e = "||','||".join(f"typeof(\"{c}\")||':'||hex(cast(\"{c}\" as blob))||iif(typeof(\"{c}\")='real',printf('%!.20g',\"{c}\"),'')" for c in cols)
        o[x] = sorted(sql(db, f"select {e} from \"{x}\";").stdout.split("\n"))
    o["#schema"] = sorted(sql(db, "select type||'|'||name||'|'||replace(coalesce(sql,''),'\n',' ') from sqlite_schema where name not like 'sqlite_%';").stdout.split("\n")); o["#ok"] = sql(db, "pragma integrity_check;").stdout.strip(); o["#pragma"] = sql(db, "pragma user_version; pragma application_id;").stdout; return o
def val(R):
    k = R.random()
    if k < .3: return str(R.choice([0, 1, -1, 2, 7, 42, 9007199254740993, -9223372036854775807, 9223372036854775807, R.randrange(-1000, 1000)]))
    if k < .45: return R.choice(["0.1", "1e300", "-2.5", "9e999", "-9e999", "3.0", "1e-310", "123456789.123456789", "-0.0", "0.30000000000000004", "1e15", "1e16"])
    if k < .5: return "NULL"
    if k < .6: return "x'" + R.randbytes(R.randrange(0, 6)).hex() + "'"
    s = "".join(R.choice(["a", "b", "'", '"', "\n", "\r", "\t", "é", "日", "\\", ",", "|", " ", "1", "0", ";", "--", "%", "\x01", "\x1b", "\\n", "\\u000a", "unistr("]) for _ in range(R.choice([0, 1, 2, 5, 9]))); return "'" + s.replace("'", "''") + "'"
def make(R, db):
    s = []; T = []
    for i in range(R.randrange(1, 4)):
        n = R.choice(["t", "Order", "a b", "x'y", "select", "é", "1st"]) + str(i); cs = []; q = lambda x: '"' + x.replace('"', '""') + '"'; strict = R.random() < .2
        for j in range(R.randrange(1, 6)): c = R.choice(["a", "b c", "group", "x\"y", "Id", "é"]) + str(j); ty = R.choice(["INT", "INTEGER", "TEXT", "REAL", "BLOB", "ANY"] if strict else ["", "INT", "TEXT", "REAL", "NUMERIC", "BLOB", "VARCHAR(10)", "DATETIME"]); cs.append((c, ty))
        k = R.random(); d = []; wr = ""
        for j, (c, ty) in enumerate(cs):
            x = q(c) + " " + ty
            if j == 0 and k < .4: x = q(c) + " INTEGER PRIMARY KEY" + R.choice(["", "", " AUTOINCREMENT"])
            elif j == 0 and k < .6: x += " PRIMARY KEY NOT NULL"; wr = R.choice([" WITHOUT ROWID", ""])
            elif R.random() < .15: x += " DEFAULT " + R.choice(["5", "'d'", "NULL", "(1+2)"])
            elif R.random() < .15 and j: x += f" COLLATE {R.choice(['NOCASE', 'RTRIM'])}"
            d.append(x)
        g = []
        if R.random() < .3 and len(cs) > 1: g.append("gen"); d.append(f"gen {R.choice(['ANY', 'BLOB', 'TEXT']) if strict else ''} AS ({q(cs[-1][0])}||'x') {R.choice(['STORED', 'VIRTUAL'])}")
        if k > .85 and len(cs) > 1: d.append(f"PRIMARY KEY({q(cs[1][0])},{q(cs[0][0])})"); wr = R.choice([" WITHOUT ROWID", ""]); 
        opts = [x for x in (wr.strip(), "STRICT" if strict else "") if x]; s.append(f"CREATE TABLE {q(n)}({', '.join(d)}) {', '.join(opts)};"); T.append((n, [c for c, _ in cs], q))
        for m in range(R.randrange(3)): c = R.choice(cs)[0]; s.append(f"CREATE {R.choice(['', '', 'UNIQUE '])}INDEX {q('ix%d%d' % (i, m))} ON {q(n)}({R.choice([q(c), q(c) + ' DESC', 'lower(' + q(c) + ')', q(c) + ' COLLATE NOCASE'])}) {R.choice(['', '', 'WHERE ' + q(c) + ' IS NOT NULL'])};")
    if R.random() < .2: s.append(f"CREATE VIEW vv AS SELECT * FROM {T[0][2](T[0][0])};")
    if R.random() < .15: s.append("CREATE VIRTUAL TABLE ft_ USING fts5(a, b); INSERT INTO ft_ VALUES('hello','wörld'),('x','y');")
    if R.random() < .2: s.append(f"PRAGMA user_version={R.randrange(99)}; PRAGMA application_id=77;")
    sql(db, "\n".join(s)); edit(R, db, T, R.randrange(3, 40)); return T
def edit(R, db, T, n):
    s = ["BEGIN;"]
    for _ in range(n):
        t, cs, q = R.choice(T); k = R.random(); w = f"{q(R.choice(cs))} {R.choice(['=', '<', '>', 'IS', 'IS NOT'])} {val(R)}"
        if k < .6: s.append(f"INSERT OR {R.choice(['IGNORE', 'REPLACE'])} INTO {q(t)}({','.join(map(q, cs))}) VALUES({','.join(val(R) for _ in cs)});")
        elif k < .85: u = R.sample(cs, R.randrange(1, len(cs) + 1)); s.append(f"UPDATE OR {R.choice(['IGNORE', 'REPLACE'])} {q(t)} SET {','.join(q(c) + '=' + R.choice([val(R), val(R), q(c), q(R.choice(cs)), q(c) + '+1']) for c in u)} WHERE {w};")
        else: s.append(f"DELETE FROM {q(t)} WHERE {w};")
    sql(db, "\n".join(s + ["COMMIT;"]))
def dif(a, b, skip=()): return [(k, [x for x in a.get(k, []) if x not in b.get(k, [])][:2], [x for x in b.get(k, []) if x not in a.get(k, [])][:2]) if isinstance(a.get(k), list) else (k, a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k) and k not in skip]
def one(seed):
    R = random.Random(seed)
    for f in os.listdir(W): os.unlink(W + "/" + f)
    a, b, c = W + "/a.db", W + "/b.db", W + "/c.db"; T = make(R, a); A = content(a)
    if A["#ok"] != "ok": return "BAD", "integrity", A["#ok"][:200]
    k = R.choice(["dump", "dump", "sqldiff", "sqldiff", "sqldiff", "rsync", "insert", "clone", "vacuum", "recover", "backup", "diffrsync"]); C[k] = C.get(k, 0) + 1
    if k == "dump": d = sql(a, ".dump").stdout; r = sql(b, d); x = dif(A, content(b), ("#pragma",)); return ("BAD", k, x, r.stderr[:200]) if x else ("ok",)
    if k == "sqldiff":
        shutil.copy(a, b); edit(R, b, T, R.randrange(1, 12)); Bc = content(b); o = subprocess.run([B + "/sqldiff", *R.choice([[], ["--primarykey"], ["--transaction"]]), a, b], capture_output=True, text=True, errors="surrogateescape"); r = sql(a, o.stdout); x = dif(Bc, content(a)); return ("BAD", k, x, r.stderr[:200], o.stderr[:100], o.stdout[:300]) if x else ("ok",)
    if k in ("rsync", "diffrsync"):
        if k == "diffrsync": shutil.copy(a, b); edit(R, a, T, 5); A = content(a)
        o = subprocess.run([B + "/sqlite3_rsync", a, b], capture_output=True, text=True); x = dif(A, content(b)); return ("BAD", k, x, o.stderr[:200]) if x else ("ok",)
    if k == "insert":
        sch = "\n".join(l for l in sql(a, ".schema --nosys").stdout.split("\n")); sql(b, sch)
        for t, cs, q in T: d = sql(a, f".mode insert {q(t)}\nselect {','.join(map(q, cs))} from {q(t)};\n").stdout; r = sql(b, d) if not any("gen" in x for x in A["#schema"]) else sql(b, d.replace(" VALUES(", "(" + ",".join(map(q, cs)) + ") VALUES(") if 0 else d)
        x = dif(A, content(b), ("#pragma",)); return ("BAD", k, x, r.stderr[:200]) if x and "gen " not in str(A["#schema"]) else ("ok",)
    if k == "clone": r = sql(a, f".clone {b}"); 
    if k == "vacuum": r = sql(a, f"VACUUM INTO '{b}';")
    if k == "backup": r = sql(a, f".backup {b}")
    if k == "recover": d = sql(a, ".recover").stdout; r = sql(b, d)
    x = dif(A, content(b), ("#pragma",) if k == "clone" else ()); return ("BAD", k, x, r.stderr[:200]) if x else ("ok",)
if len(sys.argv) > 4: print(one(int(sys.argv[4]))); sys.exit()
T0 = time.time(); n = 0; ex = {}
while time.time() - T0 < SECS:
    s = SEED + n; n += 1; r = one(s); C[r[0]] = C.get(r[0], 0) + 1
    if r[0] != "ok": ex.setdefault(r[1], []).append((s, str(r[2:])[:260]))
print("rounds", n, C)
for k, v in ex.items(): print(len(v), k, *v[:4], sep="\n   ")
shutil.rmtree(W)
