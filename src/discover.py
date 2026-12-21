"""List Zenodo record ids linked from predictdb.org that are missing from records.csv (non-fatal)."""
import csv, re, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
PAT = re.compile(r"zenodo\.org/records?/(\d+)|10\.5281/zenodo\.(\d+)", re.I)


def get(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                t = r.read().decode("utf-8", "replace")
            if len(t) > 2000:
                return t
        except Exception:
            pass
        time.sleep(3)
    return ""


def main():
    known = {r["record_id"] for r in csv.DictReader(open(ROOT / "records.csv"))}
    home = get("https://predictdb.org/")
    pages = {"https://predictdb.org/"}
    for p in set(re.findall(r'href="(/post/[^"#?]*)"', home)):
        pages.add("https://predictdb.org" + p)
    found = {}
    for url in sorted(pages):
        for m in PAT.finditer(get(url) if url != "https://predictdb.org/" else home):
            found.setdefault(m.group(1) or m.group(2), url)
    unknown = {k: v for k, v in found.items() if k not in known}
    if unknown:
        print("### WARNING: Zenodo records on predictdb.org not in records.csv\n")
        for k, v in sorted(unknown.items()):
            print(f"- {k} (seen at {v})")
    else:
        print(f"discover: no unknown records ({len(pages)} pages scanned)")


if __name__ == "__main__":
    main()
