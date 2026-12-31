import random, sqlite3, subprocess, sys, time
seed=int(sys.argv[1]); T=float(sys.argv[2]); r=random.Random(seed)
COLS=['a','b','c','d col','e"q','Order','f']
def q(n):
    k=r.random()
    if n.isalpha() and n.lower()!='order' and k<.6: return n
    if '"' not in n and k<.7: return '['+n+']'
    if k<.8: return '`'+n.replace('`','``')+'`'
    return '"'+n.replace('"','""')+'"'
LIT=["0","1","-1","2.5","1e3",".5","'x'","'it''s'","NULL","x'41'","'5'","CURRENT_DATE","TRUE","0x10","+3","'%'"]
def ex(cols,d):
    k=r.random()
    if d<=0 or k<.25: return r.choice(LIT)
    if k<.45 and cols: return q(r.choice(cols))
    a=lambda: ex(cols,d-1)
    f=r.randrange(17)
    if f==0: return f"({a()})"
    if f<=4: return f"{a()} {r.choice(['+','-','*','/','%','||','=','==','<>','!=','<','<=','>','>=','AND','OR','IS','IS NOT','&','|','<<','>>','LIKE','GLOB','NOT LIKE'])} {a()}"
    if f==5: return f"NOT {a()}"
    if f==6: return f"- {a()}"
    if f==7: return f"{a()} {r.choice(['','NOT '])}BETWEEN {a()} AND {a()}"
    if f==8: return f"{a()} {r.choice(['','NOT '])}IN ({a()}, {a()})"
    if f==9: return f"CASE WHEN {a()} THEN {a()} ELSE {a()} END"
    if f==10: return f"CASE {a()} WHEN {a()} THEN {a()} END"
    if f==11: return f"CAST({a()} AS {r.choice(['TEXT','INTEGER','VARCHAR(5)'])})"
    if f==12: return f"{r.choice(['lower','abs','length','coalesce','ifnull'])}({a()}" + (f", {a()})" if r.random()<.0 else ")")
    if f==13: return f"{a()} {r.choice(['ISNULL','NOTNULL','NOT NULL'])}"
    if f==14: return f"{a()} COLLATE NOCASE"
    if f==15: return f"~ {a()}"
    return f"ifnull({a()}, {a()})"
TY=['INTEGER','TEXT','REAL','BLOB','VARCHAR(20)','DECIMAL(10, 2)','','INT','NUMERIC','DOUBLE PRECISION']
def oc(): return r.choice(['']*4+[' ON CONFLICT '+x for x in ('IGNORE','REPLACE','ABORT','FAIL','ROLLBACK')])
def table():
    n=r.randrange(2,6); cols=r.sample(COLS,n); defs=[]; strict=r.random()<.12; pk=False
    for i,c in enumerate(cols):
        t=r.choice(['INTEGER','TEXT','REAL','BLOB','ANY','INT']) if strict else r.choice(TY); s=q(c)+' '+t
        parts=[]
        if r.random()<.2: parts.append('NOT NULL'+oc())
        if r.random()<.15: parts.append('UNIQUE'+oc())
        if r.random()<.25: parts.append('DEFAULT '+(r.choice(["5","-5","'z'","NULL","CURRENT_TIMESTAMP","2.50","x'00'","true","'a''b'"]) if r.random()<.6 else '('+ex([],2)+')'))
        if r.random()<.2: parts.append('CHECK('+ex(cols[:i+1],3)+')')
        if r.random()<.12: parts.append('COLLATE '+r.choice(['NOCASE','RTRIM','BINARY']))
        if r.random()<.1: parts.append('REFERENCES p'+r.choice(['','(x)'])+r.choice(['',' ON DELETE CASCADE',' ON UPDATE SET NULL ON DELETE SET DEFAULT',' MATCH FULL'])+r.choice(['',' DEFERRABLE INITIALLY DEFERRED',' NOT DEFERRABLE']))
        if i>0 and r.random()<.12: parts=[r.choice(['GENERATED ALWAYS ',''])+'AS ('+ex(cols[:i],3)+')'+r.choice([' STORED',' VIRTUAL',''])]+[p for p in parts if not p.startswith('DEFAULT')]
        elif not pk and r.random()<.15: pk=True; parts.append('PRIMARY KEY'+r.choice(['','',' ASC'])+oc()+(' AUTOINCREMENT' if t=='INTEGER' and r.random()<.4 else ''))
        r.shuffle(parts)
        parts=[('CONSTRAINT k%d '%r.randrange(9) if r.random()<.1 else '')+p for p in parts]
        defs.append(s+' '+' '.join(parts))
    if not pk and r.random()<.3: pk=True; defs.append('PRIMARY KEY('+', '.join(q(c)+r.choice(['',' DESC',' COLLATE NOCASE']) for c in r.sample(cols,r.randrange(1,n)))+')'+oc())
    if r.random()<.2: defs.append(('CONSTRAINT u1 ' if r.random()<.4 else '')+'UNIQUE('+', '.join(q(c) for c in r.sample(cols,r.randrange(1,n)))+')'+oc())
    if r.random()<.25: defs.append('CHECK('+ex(cols,3)+')')
    if r.random()<.1: defs.append('FOREIGN KEY('+q(r.choice(cols))+') REFERENCES p(x) ON DELETE CASCADE')
    tail=[]; 
    if pk and r.random()<.2: tail.append('WITHOUT ROWID')
    if strict: tail.append('STRICT')
    return cols,'CREATE TABLE t('+', '.join(defs)+') '+', '.join(tail)
def index(cols):
    it=', '.join((q(r.choice(cols)) if r.random()<.7 else ex(cols,2))+r.choice(['','',' DESC',' COLLATE NOCASE',' COLLATE RTRIM DESC']) for _ in range(r.randrange(1,3)))
    return f"CREATE {r.choice(['','UNIQUE '])}INDEX i ON t({it})"+(' WHERE '+ex(cols,3) if r.random()<.4 else '')
def rows(cols):
    out=[]
    for _ in range(14):
        cs=[c for c in cols if r.random()<.8] or cols[:1]
        qq=lambda c:'"'+c.replace('"','""')+'"'
        v=lambda: r.choice(["1","2","0","-3","2.5","'a'","'A '","'a '","'it''s'","NULL","x'41'","'5'","10","''","1000"])
        k=r.random()
        if k<.75: out.append(f"INSERT INTO t({', '.join(map(qq,cs))}) VALUES({', '.join(v() for _ in cs)})")
        elif k<.9: out.append(f"UPDATE t SET {qq(r.choice(cols))}={v()} WHERE {qq(r.choice(cols))} IS {v()}")
        else: out.append(f"DELETE FROM t WHERE {qq(r.choice(cols))}={v()}")
    return out
def run(ddl,dml):
    db=sqlite3.connect(':memory:',isolation_level=None); db.execute('CREATE TABLE p(x INTEGER PRIMARY KEY)')
    for s in ddl: db.execute(s)
    res=[]
    for s in dml:
        try: db.execute(s); res.append('ok')
        except sqlite3.Error as e: res.append(type(e).__name__+str(e)[:25])
    res.append([tuple(map(repr,x)) for x in db.execute('SELECT * FROM t ORDER BY 1,2')] )
    res.append([x[1:6] for x in db.execute('PRAGMA table_xinfo(t)')] and [(x[1],x[2].upper().replace(' ',''),x[3],x[5],x[6]) for x in db.execute('PRAGMA table_xinfo(t)')])
    res.append(sorted([x[2:] for x in db.execute('PRAGMA foreign_key_list(t)')],key=str))
    res.append(sorted([(x[2],x[3],x[4],tuple(y[1:] for y in db.execute(f'PRAGMA index_xinfo("{x[1]}")'))) for x in db.execute('PRAGMA index_list(t)')],key=str))
    return res
p=subprocess.Popen(['./rt'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,bufsize=1)
def rt(sql):
    p.stdin.write(sql+'\n;;\n'); p.stdin.flush(); ok=p.stdout.readline().strip(); o=''
    while True:
        l=p.stdout.readline()
        if l=='' : return 'DEAD',''
        if l.strip()==';;': return ok,o.strip().rstrip(';')
        o+=l
n=bad=np=0; t0=time.time(); shown=0
while time.time()-t0<T:
    cols,t=table(); ddl=[t]
    if r.random()<.5: ddl.append(index(cols))
    dml=rows(cols)
    try: a=run(ddl,dml)
    except sqlite3.Error: continue
    except (sqlite3.Warning,OverflowError): continue
    n+=1; new=[]; full=True
    for s in ddl:
        ok,o=rt(s); 
        if ok!='OK': full=False
        new.append(o)
    if not full: np+=1; 
    if not full: 
        if np<=0: print('NOTPARSED',ddl)
        continue
    try: b=run(new,dml)
    except sqlite3.Error as e: b=str(e)
    if a!=b:
        bad+=1
        if shown<4: shown+=1; print('DIFF',ddl,'\n  ->',[x.replace('\n',' ').replace('\t',' ') for x in new],'\n   ',next(((x,y) for x,y in zip(a,b) if x!=y),b) if not isinstance(b,str) else b)
print(seed,'tables',n,'notparsed',np,'bad',bad)
