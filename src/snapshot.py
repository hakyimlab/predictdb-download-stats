"""Append one Zenodo stats snapshot per record to data/snapshots.csv (all-or-nothing)."""
import csv, json, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "data" / "snapshots.csv"
FIELDS = ["date", "retrieved_at", "record_id", "downloads", "unique_downloads", "views",
          "unique_views", "version_downloads", "version_unique_downloads", "version_views",
          "version_unique_views", "source"]
STATS = FIELDS[3:-1]
CUM = ["downloads", "unique_downloads", "views", "unique_views"]


def fetch(rid):
    url = f"https://zenodo.org/api/records/{rid}"
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "predictdb-download-stats/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise SystemExit(f"ERROR: record {rid} returned 404 (removed or moved)")
            if e.code != 429 and e.code < 500:
                raise SystemExit(f"ERROR: record {rid} HTTP {e.code}")
        except urllib.error.URLError:
            pass
        time.sleep(2 ** attempt * 2)
    raise SystemExit(f"ERROR: record {rid} failed after retries")


def main():
    records = list(csv.DictReader(open(ROOT / "records.csv")))
    existing = list(csv.DictReader(open(SNAP)))
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    done = {r["record_id"] for r in existing if r["date"] == today}
    last = {}
    for r in sorted(existing, key=lambda r: r["date"]):
        last[r["record_id"]] = r
    new, problems = [], []
    for rec in records:
        rid = rec["record_id"]
        if rid in done:
            continue
        d = fetch(rid)
        st = d.get("stats", {})
        row = {"date": today, "retrieved_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "record_id": rid, "source": "zenodo-api"}
        for k in STATS:
            row[k] = st.get(k, "")
        prev = last.get(rid)
        if prev:
            for k in CUM:
                if prev[k] != "" and row[k] != "" and int(row[k]) < int(prev[k]):
                    problems.append(f"{rid} {k}: {row[k]} < previous {prev[k]} ({prev['date']})")
        new.append(row)
        time.sleep(1)
    if problems:
        print("ERROR: cumulative counts decreased; nothing appended:\n  " + "\n  ".join(problems))
        sys.exit(1)
    if new:
        with open(SNAP, "a", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writerows(new)
    print(f"appended {len(new)} rows for {today} ({len(done)} already present)")


if __name__ == "__main__":
    main()
