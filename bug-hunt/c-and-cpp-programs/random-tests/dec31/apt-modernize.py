import os, random, shutil, subprocess, sys, re, time
SECS = int(sys.argv[2]); S = int(sys.argv[1]); W = f"/t/mod{os.getpid()}"; C = {}; A = os.environ.get("APT", "apt"); 
def apt(*a, inp=""): return subprocess.run([A, "-o", f"Dir::Etc={W}/etc", "-o", f"Dir::State={W}/state", "-o", f"Dir::Cache={W}/cache", "-o", f"Dir::Etc::sourcelist={W}/etc/sources.list", "-o", f"Dir::Etc::sourceparts={W}/etc/sources.list.d", "-o", "Acquire::Languages=none", "-o", "Dir::Etc::parts=/none", *a], capture_output=True, text=True, input=inp, env=dict(os.environ, LC_ALL="C"))
F = "$(REPO_URI)|$(SITE)|$(RELEASE)|$(COMPONENT)|$(TARGET_OF)|$(ARCHITECTURE)|$(TRUSTED)|$(SIGNED_BY)|$(CREATED_BY)|$(URI)"
def tg(): r = subprocess.run(["apt-get", *[x for x in apt.__defaults__ or []], "-o", f"Dir::Etc={W}/etc", "-o", f"Dir::State={W}/state", "-o", f"Dir::Cache={W}/cache", "-o", f"Dir::Etc::sourcelist={W}/etc/sources.list", "-o", f"Dir::Etc::sourceparts={W}/etc/sources.list.d", "-o", "Acquire::Languages=none", "indextargets", "--format", F], capture_output=True, text=True, env=dict(os.environ, LC_ALL="C")); return sorted({l for l in r.stdout.splitlines() if "|Packages|" in l or "|Sources|" in l}), r.stderr
end = time.time() + SECS; n = 0
while time.time() < end:
    R = random.Random(S); S += 1; n += 1; shutil.rmtree(W, ignore_errors=True); [os.makedirs(W + x) for x in ("/etc/sources.list.d", "/state/lists/partial", "/cache/archives/partial")]; 
    U = ["http://a.example/ubuntu", "http://a.example/ubuntu/", "https://b.example/deb", "file:/srv/repo", "mirror+file:/etc/m.txt", "tor+http://c.example/d", "http://user:pw@a.example/q", "copy:/srv/r", "http://[::1]:80/z", "https://packages.microsoft.com/repos/code"]; D = ["stable", "resolute", "resolute-updates", "stable/updates", "./", "/", "sub/dir/", "$(ARCH)/"]; K = ["/usr/share/keyrings/k1.gpg", "/usr/share/keyrings/ubuntu-archive-keyring.gpg", "0123456789ABCDEF0123456789ABCDEF01234567", "/usr/share/keyrings/k1.gpg,/usr/share/keyrings/k2.gpg"]
    fs = {}
    for f in R.sample(["sources.list", "sources.list.d/a.list", "sources.list.d/b.list", "sources.list.d/my-repo.list"], R.choice([1, 2, 3])):
        L = []
        for _ in range(R.choice([1, 2, 4])):
            d = R.choice(D); o = []
            if R.random() < .3: o.append("signed-by=" + R.choice(K))
            if R.random() < .15: o.append(R.choice(["trusted=yes", "trusted=yes", "trusted=no"]))
            L.append(R.choice(["deb", "deb", "deb", "deb-src"]) + (" [" + " ".join(o) + "]" if o else "") + f" {R.choice(U)} {d}" + ("" if d.endswith("/") else " " + " ".join(R.sample(["main", "universe", "non-free", "contrib/x"], R.choice([1, 2])))) + R.choice(["", "", " # note"]))
        fs[f] = "\n".join(L) + "\n"; open(f"{W}/etc/{f}", "w").write(fs[f])
    a, e0 = tg()
    if "E:" in e0: continue
    r = apt("modernize-sources", "-y"); b, e1 = tg(); x, y = set(a), set(b)
    if x != y or "E:" in e1:
        gone, new = sorted(x - y), sorted(y - x); k = ("error after" if "E:" in e1 else "") + (" gone" if gone else "") + (" new" if new else ""); g = re.sub(r"\d+", "N", (gone or new or [""])[0]); C.setdefault(k, []).append((sum(map(len, fs.values())), S - 1, fs, gone[:2], new[:2], e1[:200], "".join(open(W + "/etc/sources.list.d/" + z).read() for z in os.listdir(W + "/etc/sources.list.d"))))
print("rounds", n)
for k, v in C.items():
    print(len(v), k)
    for q in sorted(v, key=lambda t: t[0])[:3]: print("  ", *q[1:6], "\n", q[6])
shutil.rmtree(W, ignore_errors=True)
