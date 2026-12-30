# japan-quake-monitor

A tiny, read-only earthquake monitor using the **USGS public GeoJSON
feeds**. No account, no API key, no wallet, no orders — it only reads a
public feed and shows recent earthquakes near Japan (or worldwide).

- Magnitude, time (JST), depth, place and USGS event link
- Filter by minimum magnitude and region (Japan bounding box / global)
- `--watch` mode prints only new events; `--log` appends them to a CSV
- `--json` for scripts, `--sample` for an offline demo
- Python standard library only, single file

## Usage

```bash
python3 japan_quake_monitor.py                     # M4.5+ near Japan, past week
python3 japan_quake_monitor.py --min-mag 5.0       # stronger only
python3 japan_quake_monitor.py --region global --feed significant_week
python3 japan_quake_monitor.py --json              # machine-readable output
python3 japan_quake_monitor.py --log quakes.csv    # keep a CSV log (deduped)
python3 japan_quake_monitor.py --watch 300         # poll every 5 min, new only
python3 japan_quake_monitor.py --sample            # offline demo, no network
```

Example (`--sample`):

```text
1 earthquake(s) (M>=4.5, japan, feed 4.5_week):
M5.6  2026-01-01 09:00 JST  depth 42 km
      45 km ESE of Sample City, Japan
      https://earthquake.usgs.gov/earthquakes/eventpage/sample001
```

Exit code is `0` on success and `1` if the feed could not be fetched,
so it drops cleanly into cron / Task Scheduler.

## Tests

```bash
python3 -m unittest -v
```

All tests run offline against sample data.

## Data source

[USGS Earthquake Hazards Program feeds](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php)
— free public endpoints, no key required. Please respect their terms
and don't poll faster than once a minute.

## Disclaimer

This tool is for information and education only. It is **not** an
early-warning system and must not be relied on for safety decisions.
For official earthquake and tsunami warnings in Japan, use the
[Japan Meteorological Agency (JMA)](https://www.jma.go.jp/jma/indexe.html).
Feed data may be delayed, revised, or incomplete. Use at your own risk.

## License

MIT — see [LICENSE](LICENSE).
