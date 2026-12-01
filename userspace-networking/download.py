#!/usr/bin/env python3
"""Download publicly accessible exam documents for local study, not redistribution."""
import csv
import hashlib
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, urldefrag
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "downloads"
EXT = {".pdf", ".doc", ".docx"}
LIMIT = 75 * 1024 * 1024

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

def fetch(url):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Unsupported URL scheme")
    request = Request(url, headers={"User-Agent": "NetworkingStudyArchive/1.0 (personal educational use)"})
    with urlopen(request, timeout=30) as response:
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Response exceeds 75 MiB limit")
        return data, response.geturl()

def suffix(url):
    return Path(unquote(urlsplit(url).path)).suffix.lower()

def safe(name):
    return re.sub(r"[^a-zA-Z0-9._-]", "_", name)[:120]

def main():
    OUT.mkdir(exist_ok=True)
    seen = set()
    with (ROOT / "sources.tsv").open(encoding="utf-8") as source, (OUT / "inventory.tsv").open("w", encoding="utf-8", newline="") as log:
        rows = csv.DictReader(source, delimiter="\t")
        writer = csv.writer(log, delimiter="\t")
        writer.writerow(["status", "source_url", "local_path", "sha256_or_error"])
        def document(url, university):
            url = urldefrag(url)[0]
            if url in seen:
                return
            seen.add(url)
            try:
                time.sleep(0.35)
                data, final_url = fetch(url)
                ext = suffix(final_url) or suffix(url)
                if data.startswith(b"%PDF-"):
                    ext = ".pdf"
                elif ext == ".docx" and data.startswith(b"PK\x03\x04"):
                    pass
                elif ext == ".doc" and data.startswith(bytes.fromhex("d0cf11e0a1b11ae1")):
                    pass
                else:
                    raise ValueError("Not a recognized PDF/DOC/DOCX")
                name = safe(Path(unquote(urlsplit(final_url).path)).stem) or "document"
                folder = OUT / safe(university)
                folder.mkdir(exist_ok=True)
                path = folder / (name + "-" + hashlib.sha256(url.encode()).hexdigest()[:10] + ext)
                path.write_bytes(data)
                writer.writerow(["ok", url, str(path.relative_to(OUT)), hashlib.sha256(data).hexdigest()])
                print("OK", path)
            except Exception as error:
                writer.writerow(["failed", url, "", str(error)])
                print("FAILED", url, error)
            log.flush()
        for row in rows:
            if row["category"] == "solutions":
                continue
            url, kind, university = row["url"], row["kind"], row["university"]
            if kind == "document":
                document(url, university)
            elif kind == "archive":
                try:
                    time.sleep(0.35)
                    data, final_url = fetch(urldefrag(url)[0])
                    parser = Links()
                    parser.feed(data.decode("utf-8", errors="replace"))
                    links = sorted({urldefrag(urljoin(final_url, h))[0] for h in parser.links if suffix(urljoin(final_url, h)) in EXT})
                    writer.writerow(["archive", url, "", f"{len(links)} direct document links"])
                    print("ARCHIVE", url, len(links))
                    for link in links:
                        if not re.search(r"(?:sol(?:ution)?s?|soln|answers?|answer[-_]?key)(?:[._/-]|$)", urlsplit(link).path.lower()):
                            document(link, university)
                except Exception as error:
                    writer.writerow(["failed_archive", url, "", str(error)])
                    print("FAILED ARCHIVE", url, error)
                log.flush()
        print("Inventory:", OUT / "inventory.tsv")

if __name__ == "__main__":
    main()
