"""Build monthly/yearly CSVs from cumulative snapshots."""
import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = ["downloads", "unique_downloads", "views", "unique_views"]


def num(x):
    return int(x) if x != "" else None


def load():
    recs = {r["record_id"]: r for r in csv.DictReader(open(ROOT / "records.csv"))}
    snaps = defaultdict(list)
    for r in csv.DictReader(open(ROOT / "data" / "snapshots.csv")):
        snaps[r["record_id"]].append(r)
    for v in snaps.values():
        v.sort(key=lambda r: r["date"])
    return recs, snaps


def at_or_before(rows, d):
    best = None
    for r in rows:
        if r["date"] <= d:
            best = r
    return best


def periods(first, last, kind):
    out = []
    y, m = first.year, first.month
    while date(y, m, 1) <= last:
        if kind == "month":
            s = date(y, m, 1)
            ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
            e = date(ny, nm, 1) - timedelta(days=1)
            out.append((f"{y}-{m:02d}", s, e))
            y, m = ny, nm
        else:
            out.append((str(y), date(y, 1, 1), date(y, 12, 31)))
            y, m = y + 1, 1
    return out


def build(kind, recs, snaps):
    alld = [r["date"] for v in snaps.values() for r in v]
    first, last = date.fromisoformat(min(alld)), date.fromisoformat(max(alld))
    rows = []
    for label, s, e in periods(first, last, kind):
        for rid, v in snaps.items():
            end = at_or_before(v, e.isoformat())
            if end is None:
                continue
            start = at_or_before(v, (s - timedelta(days=1)).isoformat())
            # status: baseline = no earlier snapshot; partial = period not yet over
            if start is None:
                status = "baseline"
                vals = {k: "" for k in M}
            else:
                vals = {}
                for k in M:
                    a, b = num(end[k]), num(start[k])
                    vals[k] = "" if a is None or b is None else a - b
                status = "partial" if last < e else "complete"
            rows.append({"period": label, "status": status, "record_id": rid,
                         "group": recs[rid]["group"], **vals})
    return rows


def write(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def totals(rows, recs):
    agg = {}
    for r in rows:
        if recs[r["record_id"]]["in_total"] != "yes" or r["group"] not in ("models", "datasets"):
            continue
        key = (r["period"], r["group"])
        a = agg.setdefault(key, {"period": r["period"], "status": r["status"], "group": r["group"],
                                 **{k: 0 for k in M}})
        for k in M:
            if r[k] == "" or a[k] == "":
                a[k] = ""
            else:
                a[k] += r[k]
    return list(agg.values())


def main():
    recs, snaps = load()
    for kind, name in (("month", "monthly"), ("year", "yearly")):
        rows = build(kind, recs, snaps)
        write(ROOT / "data" / f"{name}.csv", rows, ["period", "status", "record_id", "group"] + M)
        write(ROOT / "data" / f"{name}_totals.csv", totals(rows, recs), ["period", "status", "group"] + M)
    # cumulative group totals from latest snapshots, for the job summary
    cum = defaultdict(lambda: [0, 0])
    date_ = ""
    for rid, v in snaps.items():
        r = recs[rid]
        if r["in_total"] == "yes":
            cum[r["group"]][0] += num(v[-1]["downloads"]) or 0
            cum[r["group"]][1] += num(v[-1]["unique_downloads"]) or 0
            date_ = max(date_, v[-1]["date"])
    lines = [f"### Cumulative totals as of {date_}", "", "| group | downloads | unique downloads |", "|---|---|---|"]
    lines += [f"| {g} | {d:,} | {u:,} |" for g, (d, u) in sorted(cum.items())]
    print("\n".join(lines))


if __name__ == "__main__":
    main()
