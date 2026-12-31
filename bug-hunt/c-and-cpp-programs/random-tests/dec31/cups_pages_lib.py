import os, sys, subprocess, re
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
W = "/tmp/pr"; os.makedirs(W, exist_ok=True)
def make(n, land=()):
    p = f"{W}/in{n}{'L' if land else ''}.pdf"; c = canvas.Canvas(p)
    for i in range(1, n + 1): c.setPageSize(landscape(A4) if i in land else A4); c.setFont("Helvetica", 60); c.drawString(200, 300, f"P{i}"); c.showPage()
    c.save(); return p
def pages(pdf):
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")[:-1]
    return [re.findall(r"P\d+", x) for x in t]
def run(n, copies, opts, land=(), env={}):
    p = make(n, land); r = subprocess.run(["/usr/lib/cups/filter/pdftopdf", "1", "u", "t", str(copies), opts, p], capture_output=True, env={**os.environ, **env}); open(W + "/o.pdf", "wb").write(r.stdout)
    return pages(W + "/o.pdf"), r.returncode, r.stderr.decode()[-300:]
if __name__ == "__main__":
    for n, k, o in [(5, 1, ""), (5, 2, ""), (5, 2, "Collate=True"), (5, 2, "collate=true"), (5, 2, "multiple-document-handling=separate-documents-collated-copies"), (5, 1, "sides=two-sided-long-edge"), (5, 2, "sides=two-sided-long-edge"), (5, 2, "sides=two-sided-long-edge collate=true"), (5, 1, "number-up=2"), (5, 2, "number-up=2 collate=true sides=two-sided-long-edge"), (5, 1, "page-ranges=2-3"), (5, 1, "page-ranges=2-3 number-up=2"), (5, 1, "page-ranges=1,3-4"), (5, 1, "page-set=even"), (5, 1, "page-set=odd"), (5, 1, "outputorder=reverse"), (5, 1, "OutputOrder=Reverse"), (5, 1, "outputorder=reverse sides=two-sided-long-edge"), (5, 1, "outputorder=reverse page-set=even"), (5, 1, "outputorder=reverse number-up=2"), (5, 2, "outputorder=reverse collate=true"), (5, 1, "booklet=true sides=two-sided-short-edge"), (7, 1, "number-up=4 number-up-layout=btrl"), (5, 1, "input-page-ranges=2-4 number-up=2"), (5, 1, "page-ranges=4-9"), (5, 1, "page-ranges=2")]:
        x = run(n, k, o); print(n, k, repr(o), " ".join("+".join(q) or "-" for q in x[0]), "" if x[1] == 0 else x[1:])
