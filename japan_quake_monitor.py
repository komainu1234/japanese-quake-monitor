#!/usr/bin/env python3
"""Read-only earthquake monitor using the USGS public GeoJSON feeds.

No account, no API key, no wallet, no orders. It only reads a public
feed, filters it (Japan region by default), and prints / logs what it
finds. Python standard library only.

This is an information tool, not an early-warning system. For official
warnings in Japan, use the Japan Meteorological Agency (JMA).
"""

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

FEEDS = {
    "significant_week": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.geojson",
    "4.5_day": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson",
    "4.5_week": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson",
    "2.5_day": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson",
    "2.5_week": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson",
    "all_day": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
}

# Rough bounding box around Japan (lat_min, lat_max, lon_min, lon_max).
JAPAN_BBOX = (24.0, 46.0, 122.0, 146.0)

SAMPLE = {
    "features": [
        {
            "id": "sample001",
            "properties": {
                "mag": 5.6,
                "place": "45 km ESE of Sample City, Japan",
                "time": 1767225600000,
                "tsunami": 0,
                "url": "https://earthquake.usgs.gov/earthquakes/eventpage/sample001",
            },
            "geometry": {"coordinates": [140.9, 35.6, 42.0]},
        },
        {
            "id": "sample002",
            "properties": {
                "mag": 6.1,
                "place": "10 km S of Far Away Town",
                "time": 1767222000000,
                "tsunami": 1,
                "url": "https://earthquake.usgs.gov/earthquakes/eventpage/sample002",
            },
            "geometry": {"coordinates": [-70.0, -33.0, 10.0]},
        },
        {
            "id": "sample003",
            "properties": {
                "mag": 3.2,
                "place": "5 km N of Small Village, Japan",
                "time": 1767218400000,
                "tsunami": 0,
                "url": "https://earthquake.usgs.gov/earthquakes/eventpage/sample003",
            },
            "geometry": {"coordinates": [138.0, 36.0, 8.0]},
        },
    ]
}


@dataclass
class Quake:
    id: str
    mag: float
    place: str
    time_ms: int
    lat: float
    lon: float
    depth_km: float
    tsunami: bool
    url: str

    def time_jst(self) -> str:
        dt = datetime.fromtimestamp(self.time_ms / 1000, tz=timezone.utc)
        return dt.astimezone(ZoneInfo("Asia/Tokyo")).strftime("%Y-%m-%d %H:%M JST")


def parse_feed(data: dict) -> list:
    """Turn a USGS GeoJSON dict into Quake objects, newest first."""
    quakes = []
    for feature in data.get("features", []):
        props = feature.get("properties") or {}
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        if props.get("mag") is None or len(coords) < 3 or props.get("time") is None:
            continue
        quakes.append(
            Quake(
                id=str(feature.get("id", "")),
                mag=float(props["mag"]),
                place=str(props.get("place") or "unknown"),
                time_ms=int(props["time"]),
                lon=float(coords[0]),
                lat=float(coords[1]),
                depth_km=float(coords[2]),
                tsunami=bool(props.get("tsunami")),
                url=str(props.get("url") or ""),
            )
        )
    quakes.sort(key=lambda q: q.time_ms, reverse=True)
    return quakes


def in_bbox(quake: Quake, bbox) -> bool:
    lat_min, lat_max, lon_min, lon_max = bbox
    return lat_min <= quake.lat <= lat_max and lon_min <= quake.lon <= lon_max


def filter_quakes(quakes, min_mag: float, bbox=None) -> list:
    return [
        q for q in quakes if q.mag >= min_mag and (bbox is None or in_bbox(q, bbox))
    ]


def format_quake(quake: Quake) -> str:
    flag = "  [tsunami flag]" if quake.tsunami else ""
    return (
        f"M{quake.mag:.1f}  {quake.time_jst()}  depth {quake.depth_km:.0f} km{flag}\n"
        f"      {quake.place}\n"
        f"      {quake.url}"
    )


def fetch_feed(url: str, timeout: int = 20) -> dict:
    request = urllib.request.Request(
        url, headers={"User-Agent": "japan-quake-monitor/1.0 (read-only)"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def append_csv(path: str, quakes) -> None:
    fields = ["id", "time_jst", "mag", "place", "lat", "lon", "depth_km", "tsunami", "url"]
    try:
        with open(path, newline="", encoding="utf-8") as f:
            existing = {row["id"] for row in csv.DictReader(f)}
    except FileNotFoundError:
        existing = set()
    new = [q for q in quakes if q.id not in existing]
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if not existing:
            writer.writeheader()
        for q in new:
            row = asdict(q)
            row["time_jst"] = q.time_jst()
            writer.writerow({k: row[k] for k in fields})


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--feed", choices=sorted(FEEDS), default="4.5_week")
    parser.add_argument("--min-mag", type=float, default=4.5)
    parser.add_argument(
        "--region",
        choices=["japan", "global"],
        default="japan",
        help="japan = bounding box around Japan (default)",
    )
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--sample", action="store_true", help="offline demo, no network")
    parser.add_argument("--log", metavar="CSV", help="append new events to this CSV file")
    parser.add_argument(
        "--watch",
        type=int,
        metavar="SECONDS",
        help="keep polling every SECONDS (min 60) and print only new events",
    )
    args = parser.parse_args(argv)

    bbox = JAPAN_BBOX if args.region == "japan" else None
    seen = set()

    while True:
        try:
            data = SAMPLE if args.sample else fetch_feed(FEEDS[args.feed])
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"Could not fetch feed: {exc}", file=sys.stderr)
            return 1

        quakes = filter_quakes(parse_feed(data), args.min_mag, bbox)[: args.limit]
        fresh = [q for q in quakes if q.id not in seen]
        seen.update(q.id for q in quakes)

        if args.log:
            append_csv(args.log, quakes)

        if args.json:
            print(json.dumps([asdict(q) | {"time_jst": q.time_jst()} for q in fresh],
                             ensure_ascii=False, indent=2))
        elif fresh:
            print(f"{len(fresh)} earthquake(s) "
                  f"(M>={args.min_mag}, {args.region}, feed {args.feed}):")
            for q in fresh:
                print(format_quake(q))
        elif not args.watch:
            print(f"No earthquakes M>={args.min_mag} in {args.region} "
                  f"in feed {args.feed} right now.")

        if not args.watch or args.sample:
            return 0
        time.sleep(max(60, args.watch))


if __name__ == "__main__":
    raise SystemExit(main())
