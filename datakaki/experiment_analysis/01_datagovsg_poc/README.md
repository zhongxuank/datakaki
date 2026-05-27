# data.gov.sg PoC — Dataset Curation Notes

## Placeholder datasets

| Dataset ID | Title | Join keys | Viz |
|---|---|---|---|
| `d_9e7de44094f876f6804b8b5bcee45c81` | Daily Rainfall | date, station_id, year_month | time + geo |
| `d_6a384c5f4d719f33619563b27091b8fb` | Daily Temperature | date, station_id, year_month | time + geo |
| `d_b51323a474ba789fb4cc3db58a3116d4` | HDB Resale Prices | date, town_slug, year_month | geo |

## Curation decisions

- **Weather data:** Raw 5-minute readings aggregated to daily station totals (rainfall) or means (temperature), plus a national average series for charting.
- **Date window:** Two-week samples (Jan 1–14) to keep fetch time reasonable for PoC; expand `fetch.date_range` in YAML for production.
- **HDB resale:** Filtered to 3–5 room flats; latest quarter snapshot used for map view.
- **Join story:** Rainfall and temperature share `year_month` and schema but different years — visualiser overlays independent series. HDB joins on `year_month` conceptually for quarterly comparisons.

## Re-run pipeline

```bash
python scripts/run_pipeline.py
python scripts/build_catalog.py
```

Replace placeholder dataset IDs by adding new YAML files under `data/catalog/`.
