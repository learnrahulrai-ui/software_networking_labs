#!/usr/bin/env python3
# usage: gcf.py <seed> [show]    random GnuCash book -> XML -> load -> XML -> SQLite -> load -> XML. The XML files must say the same.
import gzip, os, random, re, sys, difflib, datetime, warnings; warnings.filterwarnings("ignore")
import gnucash
from gnucash import Session, SessionOpenMode as M, Account, Transaction, Split, GncNumeric, GncCommodity, GncPrice, GncLot
from gnucash import gnucash_core_c as c
from gnucash.gnucash_business import Customer, Vendor, Employee, Job, Invoice, Entry, TaxTable, TaxTableEntry, Bill, Address, BillTerm
seed = int(sys.argv[1]); R = random.Random(seed); W = f"/t/gc{os.getpid()}"; os.makedirs(W, exist_ok=True); N = lambda a, b=100: GncNumeric(a, b)
S = lambda: R.choice(["", "x", "Müller & Söhne <a>", "line1\nline2", " lead", "tab\tx", "'q\"", "100%", "a" * 60, "😀", "%s"])
s = Session("xml://" + W + "/a.gnucash", M.SESSION_NEW_STORE); b = s.book; ct = b.get_table(); eur, usd, jpy = [ct.lookup("CURRENCY", x) for x in ("EUR", "USD", "JPY")]; root = b.get_root_account(); log = []
def T(f, *a):
    try: return f(*a)
    except Exception as e: log.append(f"{getattr(f, '__name__', f)}: {type(e).__name__} {str(e)[:60]}")
D = lambda: datetime.date(R.choice([1969, 1970, 1999, 2020, 2024, 2040]), R.choice([1, 3, 10, 12]), R.choice([1, 28, 31]))
st = [];
for i in range(R.choice([0, 1, 2])):
    k = GncCommodity(b, S() or "Stock", R.choice(["NYSE", "EUREX", "my ns"]), f"ST{i}", S(), R.choice([1, 100, 10000])); k = ct.insert(k); st.append(k)
    if R.random() < .5: c.gnc_commodity_user_set_quote_flag(k.instance, True); c.gnc_commodity_set_quote_tz(k.instance, "UTC"); c.gnc_commodity_set_user_symbol(k.instance, R.choice(["§", ""]))
A = []
TY = {"asset": c.ACCT_TYPE_ASSET, "bank": c.ACCT_TYPE_BANK, "cash": c.ACCT_TYPE_CASH, "inc": c.ACCT_TYPE_INCOME, "exp": c.ACCT_TYPE_EXPENSE, "eq": c.ACCT_TYPE_EQUITY, "cc": c.ACCT_TYPE_CREDIT, "liab": c.ACCT_TYPE_LIABILITY}
for i in range(R.choice([4, 8])):
    a = Account(b); a.BeginEdit(); a.SetName(f"acc{i}" + S().replace(":", "")); a.SetType(TY[R.choice(list(TY))]); a.SetCommodity(R.choice([eur, eur, usd, jpy])); (R.choice(A) if A and R.random() < .5 else root).append_child(a)
    for f, v in (("SetCode", S()), ("SetDescription", S()), ("SetNotes", S()), ("SetColor", "#aabbcc"), ("SetFilter", S()), ("SetSortOrder", S()), ("SetTaxRelated", True), ("SetPlaceholder", True), ("SetHidden", True), ("SetNonStdSCU", True), ("SetTaxUSCode", "N286"), ("SetTaxUSPayerNameSource", "current"), ("SetTaxUSCopyNumber", 3), ("SetReconcileLastDate", 1600000000), ("SetReconcileLastInterval", None), ("SetReconcilePostponeDate", 1600000000), ("SetReconcileChildrenStatus", True), ("SetAutoInterest", True), ("SetLastNum", "12"), ("SetIsOpeningBalance", True), ("SetHigherBalanceLimit", N(5000)), ("SetIncludeSubAccountBalances", True)):
        if R.random() < .2 and hasattr(a, f) and v is not None: T(getattr(a, f), v)
    if R.random() < .1: T(a.SetCommoditySCU, 1000)
    a.CommitEdit(); A.append(a)
for k in st:
    a = Account(b); a.BeginEdit(); a.SetName("stock " + k.get_mnemonic()); a.SetType(c.ACCT_TYPE_STOCK); a.SetCommodity(k); root.append_child(a); a.CommitEdit(); A.append(a)
ar = Account(b); ar.SetName("AR"); ar.SetType(c.ACCT_TYPE_RECEIVABLE); ar.SetCommodity(eur); root.append_child(ar); ap = Account(b); ap.SetName("AP"); ap.SetType(c.ACCT_TYPE_PAYABLE); ap.SetCommodity(eur); root.append_child(ap)
for i in range(R.choice([1, 5, 15])):
    t = Transaction(b); t.BeginEdit(); t.SetCurrency(R.choice([eur, usd, jpy])); d = D(); T(t.SetDate, d.day, d.month, d.year); t.SetDescription(S()); T(t.SetNum, S()); 
    if R.random() < .3: T(t.SetNotes, S())
    if R.random() < .2: T(t.SetDocLink, R.choice(["file:///a b", "https://x.example/?a=1&b=2"]))
    q = R.randrange(-10**9, 10**9)
    for sg in (1, -1):
        p = Split(b); p.SetParent(t); a = R.choice(A); p.SetAccount(a); v = N(sg * q, R.choice([100, 100, 1000]) if 0 else 100); p.SetValue(v); p.SetAmount(N(sg * R.randrange(1, 10**6), R.choice([1, 100, 10000])) if R.random() < .3 else v); p.SetMemo(S()); p.SetAction(S())
        if R.random() < .4: T(p.SetReconcile, R.choice(["c", "y", "f"])); T(p.SetDateReconciledSecs, R.choice([0, 1600000000, 86399]))
    if R.random() < .1: T(t.SetReadOnly, S() or "ro")
    if R.random() < .1: T(t.SetIsClosingTxn, True)
    if R.random() < .1: T(t.SetTxnType, "I")
    t.CommitEdit()
    if R.random() < .15: T(t.Void, "why " + S())
if R.random() < .4:
    for a in R.sample(A, 2):
        l = GncLot(b); T(a.InsertLot, l); T(l.set_title, S()) if hasattr(l, "set_title") else 0; T(l.set_notes, S()) if hasattr(l, "set_notes") else 0
        for p in a.GetSplitList()[:2]: T(l.add_split, p)
db = b.get_price_db()
for i in range(R.choice([0, 3, 9])):
    p = GncPrice(b); p.begin_edit(); p.set_commodity(R.choice(st + [usd, jpy])); p.set_currency(eur); d = D(); T(p.set_time64, datetime.datetime(d.year, d.month, d.day, R.choice([0, 10, 23]), 59)); p.set_value(N(R.randrange(1, 10**9), R.choice([1, 100, 10**6, 7]))); T(p.set_typestr, R.choice(["last", "unknown", "nav", "transaction"])); T(p.set_source_string, R.choice(["user:price-editor", "Finance::Quote", "user:xfer-dialog"])); p.commit_edit(); db.add_price(p)
tt = []
if R.random() < .5: x = T(TaxTable, b, "vat" + S(), TaxTableEntry(A[0], True, N(1900000, 100000))); x and tt.append(x)
P = []
for i in range(R.choice([0, 2, 4])):
    k = R.choice([Customer, Vendor, Employee]); p = k(b, f"{i:06}", eur, "n" + S()) if k is not Employee else k(b, f"{i:06}", eur, "n" + S()); p.BeginEdit() if hasattr(p, "BeginEdit") else 0
    if k is not Employee: ad = p.GetAddr(); [getattr(ad, "Set" + f)(S()) for f in ("Name", "Addr1", "Addr2", "Addr3", "Addr4", "Phone", "Fax", "Email") if R.random() < .5]
    for f, v in (("SetNotes", S()), ("SetActive", False), ("SetDiscount", N(5)), ("SetCredit", N(1000)), ("SetTaxTableOverride", True), ("SetTaxIncluded", R.choice([1, 2, 3])), ("SetLanguage", "de"), ("SetACL", "x"), ("SetWorkday", N(8)), ("SetRate", N(77))):
        if R.random() < .3 and hasattr(p, f): T(getattr(p, f), v)
    p.CommitEdit() if hasattr(p, "CommitEdit") else 0
    if k is not Employee: P.append(p)
for i, p in enumerate(P):
    o = p
    if R.random() < .4: o = Job(b, f"J{i}", p, "job" + S()); T(o.SetReference, S()); T(o.SetRate, N(55)); T(o.SetActive, R.random() < .5)
    inv = Invoice(b, f"I{i}", eur, o, datetime.datetime(2024, 1, 2)) if isinstance(p, Customer) else Bill(b, f"B{i}", eur, o, datetime.datetime(2024, 1, 2)); T(inv.SetNotes, S()); T(inv.SetBillingID, S()); T(inv.SetActive, R.random() < .8); T(inv.SetIsCreditNote, True) if R.random() < .2 else 0; T(inv.SetToChargeAmount, N(5)) if R.random() < .1 else 0
    for j in range(R.choice([1, 3])):
        e = Entry(b, inv, datetime.datetime(2024, 1, 3)); T(e.SetDescription, S()); T(e.SetAction, S()); T(e.SetNotes, S()); T(e.SetQuantity, N(R.choice([100, 150, -100])))
        z = "Inv" if isinstance(p, Customer) else "Bill"; [T(getattr(e, f"Set{z}{f}"), v) for f, v in (("Account", A[1]), ("Price", N(R.randrange(1, 9999))), ("Taxable", R.random() < .5), ("TaxIncluded", R.random() < .5)) if hasattr(e, f"Set{z}{f}")]
        if z == "Inv" and R.random() < .3: T(e.SetInvDiscount, N(10)); T(e.SetInvDiscountType, R.choice([1, 2])); T(e.SetInvDiscountHow, R.choice([1, 2, 3]))
        if z == "Bill" and R.random() < .3: T(e.SetBillable, True); T(e.SetBillPayment, R.choice([1, 2]))
        if tt and R.random() < .5: T(getattr(e, f"Set{z}TaxTable"), tt[0])
    if R.random() < .6: T(inv.PostToAccount, ar if isinstance(p, Customer) else ap, datetime.date(2024, 2, 1), datetime.date(2024, 3, 1), S(), R.random() < .5, False)
s.save(); s.end()
def rd(p): d = open(p, "rb").read(); return (gzip.decompress(d) if d[:2] == b"\x1f\x8b" else d).decode()
def conv(src, dst):
    a = Session(src, M.SESSION_NORMAL_OPEN); q = Session(dst, M.SESSION_NEW_STORE); q.swap_data(a); z = q.book.get_root_account().get_children()[0]; o = z.GetName(); z.SetName(o + "~"); z.SetName(o); q.save(); q.end(); a.end()
def items(t):  # one entry for each object, in any order
    t = re.sub(r"<gnc:count-data.*?\n", "", t); t = re.sub(r"\r", "", t); I = {}
    for m in re.finditer(r"<(gnc:(?:account|transaction|commodity|Gnc\w+|budget|schedxaction)|price|gnc:book) .*?</\1>|<price>.*?</price>", t, re.S):
        x = m[0]
        if x.startswith("<gnc:book"): continue
        g = re.search(r"guid\">([0-9a-f]{32})<", x) or re.search(r"<cmdty:id>(.*?)<", x); I[(re.match(r"<([\w:]+)", x)[1], g[1])] = x
    return I
def its(p):
    t = rd(p); b0 = t.index("<gnc:book"); body = t[b0 + 9:]; return items(body), re.search(r"<book:slots>.*?</book:slots>", t, re.S)
r = {}; prev = "xml://" + W + "/a.gnucash"
conv(prev, "xml://" + W + "/b.gnucash"); conv("xml://" + W + "/b.gnucash", "sqlite3://" + W + "/c.db"); conv("sqlite3://" + W + "/c.db", "xml://" + W + "/d.gnucash")
bad = []
for nm, x, y in (("XML", "a", "b"), ("SQLite", "b", "d")):
    (i, sa), (j, sb) = its(f"{W}/{x}.gnucash"), its(f"{W}/{y}.gnucash")
    for k in sorted(set(i) | set(j)):
        if k not in j: bad.append((f"{nm}: {k[0]} gone", i[k][:300]))
        elif k not in i: bad.append((f"{nm}: {k[0]} new", j[k][:300]))
        elif sorted(i[k].splitlines()) != sorted(j[k].splitlines()):
            df = [l for l in difflib.unified_diff(i[k].splitlines(), j[k].splitlines(), n=0, lineterm="") if l[:1] in "+-" and l[:3] not in ("+++", "---")]; bad.append((f"{nm}: {k[0]} " + re.sub(r">.*?<|\d+", ">.<", " ".join(z.strip() for z in df[:3]))[:140], "\n".join(df[:12])))
    if (sa and sa[0]) != (sb and sb[0]): bad.append((f"{nm}: book slots", str(sa and sa[0])[:200] + " -> " + str(sb and sb[0])[:200]))
print(f"objects {len(i)}")
if len(sys.argv) > 2: print("log", log[:12])
for k, d in bad: print("BAD", k); print("    " + d.replace("\n", "\n    ")) if len(sys.argv) > 2 else None
import shutil; shutil.rmtree(W)
