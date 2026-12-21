# predictdb-download-stats

Zenodo reports only cumulative download counts per record. A weekly GitHub Action
(`.github/workflows/snapshot.yml`) snapshots those counts into an append-only CSV, so downloads
can be reported per month and per year (for example "unique downloads" in grant progress reports).

Only Zenodo is tracked. Google Analytics (bot traffic cannot be separated) and Box (unreliable
counts) are intentionally not tracked.

## Files

- `records.csv`: records to track (`record_id, label, group, in_total, notes`). Groups: `models`, `datasets`, `other`. Only `in_total=yes` records enter group totals; models and datasets are never combined. **To add a record, add a row here.**
- `data/snapshots.csv`: append-only, one row per record per snapshot (never edited). Columns: `date` (UTC), `retrieved_at`, `record_id`, `downloads`, `unique_downloads`, `views`, `unique_views`, `version_*` (same four, this version only), `source`. The first rows (2026-12-20) are manual baseline values, with blank views and version fields.
- `data/monthly.csv`, `data/yearly.csv`: per record and period, the difference of cumulative counts (last snapshot on or before period end minus last snapshot on or before the day before period start).
- `data/monthly_totals.csv`, `data/yearly_totals.csv`: the same summed over `in_total=yes` records, by group.
- `src/snapshot.py`, `src/report.py`, `src/discover.py` (lists Zenodo records linked from predictdb.org but missing from `records.csv`; shown in the job summary, never auto-added).

Run locally with `uv run python src/snapshot.py` then `uv run python src/report.py`.

## Reading the period files

- `status=baseline`: no earlier snapshot exists, so no activity is reported (the values are blank). Do not read it as zero.
- `status=partial`: the period has not ended yet.
- Periods are only as fine as the snapshot cadence (weekly, so months are accurate to within a week).

## Which numbers

Zenodo's `stats.downloads`, `unique_downloads`, `views`, `unique_views` are totals across all versions of a record (checked on records 3518299 and 14346661: totals slightly exceed the `version_*` fields on a multi-version record). The headline numbers use the unversioned fields; `version_*` are stored for completeness.

## Caveats

- Unique downloads are per record, so summing across records double counts people who fetched several records.
- Period uniques are differences of cumulative uniques, so someone returning in a later period can count again. They are a conservative, comparable measure, not a count of people.
- `snapshot.py` fails (and appends nothing) if any record errors, returns 404, or a cumulative count decreases. Zenodo occasionally recomputes statistics; check before overriding.
- GitHub disables scheduled workflows in public repos after 60 days without repository activity. The workflow commits data weekly and also runs `gh workflow enable` as a keepalive; if the schedule ever stops, re-enable it in the Actions tab.
