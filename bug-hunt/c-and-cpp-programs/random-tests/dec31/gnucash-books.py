import os, sys, random, time, datetime, shutil, gnucash
from gnucash import Session, Account, Transaction, Split, GncNumeric, GncCommodity, SessionOpenMode, Book
import gnucash.gnucash_core_c as C
SEED, SECS = int(sys.argv[1]), int(sys.argv[2]); W = f"/dev/shm/gnc{os.getpid()}"; os.makedirs(W, exist_ok=True); CNT = {}
def num(x): return f"{x.num()}/{x.denom()}"
def dump(book):
    o = {}; root = book.get_root_account()
    def acc(a, path):
        for ch in sorted(a.get_children(), key=lambda c: c.GetName() + c.GetGUID().to_string()):
            p = path + ":" + ch.GetName(); cm = ch.GetCommodity()
            o["A " + ch.GetGUID().to_string()] = dict(path=p, code=ch.GetCode() or "", desc=ch.GetDescription() or "", notes=ch.GetNotes() or "", color=ch.GetColor() or "", ph=ch.GetPlaceholder(), hid=ch.GetHidden(), tax=ch.GetTaxRelated(), typ=ch.GetType(), cm=cm.get_unique_name() if cm else None, scu=ch.GetCommoditySCU(), nonstd=ch.GetNonStdSCU(), last=ch.GetLastNum() or "", filt=ch.GetFilter() or "", so=ch.GetSortOrder() or "", bal=num(ch.GetBalance()), rec=num(ch.GetReconciledBalance()), clr=num(ch.GetClearedBalance()), lots=len(ch.GetLotList() or []))
            for s in ch.GetSplitList():
                t = s.GetParent(); lot = s.GetLot()
                o["S " + s.GetGUID().to_string()] = dict(tx=t.GetGUID().to_string(), acc=p, memo=s.GetMemo() or "", act=s.GetAction() or "", val=num(s.GetValue()), amt=num(s.GetAmount()), rec=s.GetReconcile(), lot=lot.get_title() if lot else None, rd=str(s.GetDateReconciled())[:10] if s.GetReconcile() == "y" else "")
                o["T " + t.GetGUID().to_string()] = dict(d=str(t.GetDate())[:10], num=t.GetNum() or "", desc=t.GetDescription() or "", notes=t.GetNotes() or "", doc=t.GetDocLink() or "", cur=t.GetCurrency().get_mnemonic(), n=t.CountSplits(), typ=t.GetTxnType(), void=t.GetVoidStatus(), vr=t.GetVoidReason() or "", closing=t.GetIsClosingTxn(), ro=t.GetReadOnly() or "", rev=t.GetReversedBy().GetGUID().to_string() if t.GetReversedBy() else "")
            acc(ch, p)
    acc(root, ""); return o
TXT = ["", "Rent", "a & b <c>", "é日本", "it's \"x\"", "line1\nline2", " lead", "trail ", "50%", "a\\b", "x" * 300, "€ 5"]
def step(R, book, st):
    tab = book.get_table(); cur = [tab.lookup("CURRENCY", c) for c in ("USD", "EUR", "JPY")]; root = book.get_root_account(); accs = [a for a in root.get_descendants_sorted()] if hasattr(root, "get_descendants_sorted") else root.get_descendants(); accs = [a if isinstance(a, Account) else Account(instance=a) for a in accs]; k = R.random(); op = None
    if k < .12 or len(accs) < 3:
        a = Account(book); a.BeginEdit(); a.SetName(R.choice(["Cash", "Bank", "Food", "é", "A:B", "x y"]) + str(R.randrange(1000))); a.SetType(R.choice([C.ACCT_TYPE_BANK, C.ACCT_TYPE_EXPENSE, C.ACCT_TYPE_INCOME, C.ACCT_TYPE_ASSET, C.ACCT_TYPE_CREDIT])); a.SetCommodity(R.choice(cur)); (R.choice(accs) if accs and R.random() < .6 else root).append_child(a); a.CommitEdit(); op = "new account"
    elif k < .32:
        a = R.choice(accs); a.BeginEdit(); f = R.choice(["SetName", "SetCode", "SetDescription", "SetNotes", "SetColor", "SetPlaceholder", "SetHidden", "SetTaxRelated", "SetLastNum", "SetFilter", "SetSortOrder", "SetNonStdSCU"]); v = R.choice(TXT)
        if f in ("SetPlaceholder", "SetHidden", "SetTaxRelated", "SetNonStdSCU"): v = R.random() < .5
        if f == "SetName": v = "N" + str(R.randrange(1000)) + v
        getattr(a, f)(v); a.CommitEdit(); op = f
    elif k < .37:
        a, p = R.sample(accs, 2); q = p; bad = False
        while q is not None and not q.is_root():
            if q.GetGUID().to_string() == a.GetGUID().to_string(): bad = True
            q = q.get_parent()
        if not bad: p.append_child(a); op = "move account"
    elif k < .62:
        t = Transaction(book); t.BeginEdit(); c = R.choice(cur[:2]); t.SetCurrency(c); t.SetDate(R.randrange(1, 29), R.randrange(1, 13), R.randrange(2020, 2028)); t.SetDescription(R.choice(TXT)); t.SetNum(R.choice(["", "12", "a"])); t.SetNotes(R.choice(TXT)); tot = 0; n = R.randrange(2, 5)
        for i in range(n):
            v = R.randrange(-99999, 99999) if i < n - 1 else -tot; tot += v; s = Split(book); s.SetParent(t); s.SetAccount(R.choice(accs)); s.SetMemo(R.choice(TXT)); s.SetAction(R.choice(["", "Buy"])); s.SetValue(GncNumeric(v, 100)); s.SetAmount(GncNumeric(v, 100))
        t.CommitEdit(); op = "new transaction"
    else:
        sp = [s for a in accs for s in a.GetSplitList()]
        if not sp: return "none"
        s = R.choice(sp); t = s.GetParent(); j = R.randrange(13)
        if t.GetReadOnly() and j != 9: return "none"
        if j == 0: t.BeginEdit(); t.SetDescription(R.choice(TXT)); t.CommitEdit(); op = "tx desc"
        if j == 1: t.BeginEdit(); t.SetNotes(R.choice(TXT)); t.CommitEdit(); op = "tx notes"
        if j == 2: t.BeginEdit(); t.SetDate(R.randrange(1, 29), R.randrange(1, 13), 2026); t.CommitEdit(); op = "tx date"
        if j == 3: t.BeginEdit(); s.SetMemo(R.choice(TXT)); t.CommitEdit(); op = "memo"
        if j == 4: t.BeginEdit(); s.SetReconcile(R.choice("nyc")); s.SetDateReconciledSecs(datetime.datetime(2026, 5, 5)); t.CommitEdit(); op = "reconcile"
        if j == 5: t.BeginEdit(); s.SetAccount(R.choice(accs)); t.CommitEdit(); op = "split account"
        if j == 6: t.BeginEdit(); t.Destroy(); t.CommitEdit(); op = "tx delete"
        if j == 7 and t.CountSplits() > 2: t.BeginEdit(); v = s.GetValue(); o = [x for x in t.GetSplitList() if x.GetGUID().to_string() != s.GetGUID().to_string()][0]; nv = o.GetValue().add(v, 100, C.GNC_HOW_RND_ROUND_HALF_UP); o.SetValue(nv); o.SetAmount(nv); s.Destroy(); t.CommitEdit(); op = "split delete"
        if j == 8: t.Void(R.choice(["mistake", "é"])); op = "void"
        if j == 9 and t.GetVoidStatus(): t.Unvoid(); op = "unvoid"
        if j == 10: t.BeginEdit(); t.SetDocLink(R.choice(["", "file:///a b", "http://x"])); t.CommitEdit(); op = "doclink"
        if j == 11: t.BeginEdit(); t.SetIsClosingTxn(R.random() < .5); t.CommitEdit(); op = "closing"
        if j == 12: r = t.Reverse(); op = "reverse"; r = r if isinstance(r, Transaction) else Transaction(instance=r); 
    return op or "none"
def diff(a, b): return [(k, a.get(k) and {f: a[k][f] for f in a[k] if not b.get(k) or a[k][f] != b[k].get(f)}, b.get(k) and {f: b[k][f] for f in b[k] if not a.get(k) or b[k][f] != a[k].get(f)}) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
def one(seed):
    R = random.Random(seed); 
    for f in os.listdir(W): os.unlink(W + "/" + f)
    kind = R.choice(["xml", "sqlite3"]); u = f"{kind}://{W}/a.{kind}"; s = Session(u, SessionOpenMode.SESSION_NEW_STORE); s.save(); log = []
    for i in range(R.randrange(5, 40)): log.append(step(R, s.book, None))
    live = dump(s.book); s.save(); other = None
    if R.random() < .3: k2 = "sqlite3" if kind == "xml" else "xml"; u2 = f"{k2}://{W}/b.{k2}"; n = Session(u2, SessionOpenMode.SESSION_NEW_STORE); n.swap_data(s); z = Account(n.book); z.BeginEdit(); z.SetName("zz"); z.SetType(C.ACCT_TYPE_BANK); n.book.get_root_account().append_child(z); z.CommitEdit(); z.BeginEdit(); z.Destroy(); n.save(); n.end(); n.destroy(); other = u2
    s.end(); s.destroy(); res = []
    for w in ([other] if other else [u]):
        s = Session(w, SessionOpenMode.SESSION_NORMAL_OPEN); d = diff(live, dump(s.book)); s.end(); s.destroy(); kk = kind + (">" + w.split(":")[0] if other else ""); CNT[kk] = CNT.get(kk, 0) + 1
        if d: res.append((kk, d[:3], log if len(log) < 14 else log[-6:]))
    return res
if len(sys.argv) > 3: print(one(int(sys.argv[3]))); sys.exit()
T0 = time.time(); n = 0; ex = {}
while time.time() - T0 < SECS:
    sd = SEED + n; n += 1
    for r in one(sd): key = r[0] + " " + ",".join(sorted({k[0][0] + "." + f for k in r[1] for f in (k[1] or k[2])}))[:80]; ex.setdefault(key, []).append((sd, str(r[1:])[:300]))
print("ROUNDS", n, CNT)
for k, v in sorted(ex.items(), key=lambda x: -len(x[1])): print("BAD", len(v), k, v[0], sep="  ")
shutil.rmtree(W)
