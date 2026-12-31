import subprocess, os, shutil, sys, random
from netplan import Parser, State
UUID = "11111111-2222-3333-4444-555555555555"
def nm(args, inp=None):
    r = subprocess.run(["nmcli", "--offline", "connection"] + args, input=inp, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
def parse(t):
    d, s = {}, None
    for l in t.splitlines():
        if l.startswith("["): s = l[1:-1]
        elif "=" in l: k, v = l.split("=", 1); d[s, k] = v
        elif l.strip() == "": pass
    return d
def trip(key):
    W = f"/tmp/np{os.getpid()}"; shutil.rmtree(W, ignore_errors=True); os.makedirs(W + "/etc/netplan"); f = W + "/x.nmconnection"; open(f, "w").write(key); os.chmod(f, 0o600)
    p = Parser(); p.load_keyfile(f); s = State(); s.import_parser_results(p); s._write_yaml_file("90-NM.yaml", W); y = open(W + "/etc/netplan/90-NM.yaml").read()
    r = subprocess.run(["/usr/libexec/netplan/configure", "--root-dir", W], capture_output=True, text=True); d = W + "/run/NetworkManager/system-connections"
    fs = os.listdir(d) if os.path.isdir(d) else []
    return y, (open(f"{d}/{fs[0]}").read() if fs else ""), r.stderr
ETH, WIFI = ["type", "ethernet", "ifname", "eth0"], ["type", "wifi", "ifname", "wlan0", "ssid", "Home Net"]
def one(base, props):
    rc, k, e = nm(["add"] + base + ["con-name", "My net", "connection.uuid", UUID] + props)
    if rc: return "refused " + e.strip()[:120], None
    try: y, k2, e = trip(k)
    except Exception as x: return f"import error {x}", None
    a, b = parse(k), parse(k2)
    for z in (a, b):
        for q in [("connection", "id"), ("connection", "uuid")]: z.pop(q, None)
    n = lambda k3: parse(nm(["modify", "path" if 0 else "connection.id", "same"], k3)[1])
    na, nb = parse(nm(["modify", "connection.id", "same", "connection.uuid", UUID], k)[1]), parse(nm(["modify", "connection.id", "same", "connection.uuid", UUID], k2)[1])
    diff = {f"{s}.{q}": (na.get((s, q)), nb.get((s, q))) for s, q in set(na) | set(nb) if na.get((s, q)) != nb.get((s, q))}
    return diff, y
if __name__ == "__main__":
    P = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
    for l in P:
        b, *kv = l.split("|"); base = {"e": ETH, "w": WIFI}.get(b) or b.split(" ")
        d, y = one(base, kv)
        if isinstance(d, str): print("??", l, "->", d)
        elif {k: v for k, v in d.items() if k not in ("connection.timestamp",)}: print("DIFF", l, "->", d)
        else: print("ok", l) if len(sys.argv) > 2 else None
