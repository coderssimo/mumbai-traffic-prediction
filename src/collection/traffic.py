"""Load traffic readings into the database.

Your own surveys or GPS trips (CSV):
    python -m src.collection.traffic data/manual_surveys/survey.csv

CSV columns: road_id, observed_at, travel_time_s, free_flow_s, source
observed_at needs an offset, e.g. 2026-12-23T09:15:00+05:30

TomTom (python -m src.collection.traffic --tomtom) is off by default.
TomTom's terms restrict storing results. Turn it on only with written
permission, by setting TRAFFIC_STORAGE_PERMITTED=yes and TOMTOM_API_KEY.
"""
import csv
import os
import sys
from datetime import datetime, timezone

import requests

from src import database
from src.config import load_roads

TOMTOM_URL = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"


def to_utc(text):
    dt = datetime.fromisoformat(text.strip())
    if dt.tzinfo is None:
        raise ValueError(f"timestamp has no offset: {text}")
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def load_csv(conn, path):
    known = {r["id"] for r in load_roads()}
    added = 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            try:
                if row["road_id"] not in known:
                    raise ValueError(f"unknown road_id {row['road_id']}")
                added += database.insert(conn, "traffic", {
                    "road_id": row["road_id"],
                    "observed_at": to_utc(row["observed_at"]),
                    "travel_time_s": float(row["travel_time_s"]),
                    "free_flow_s": float(row["free_flow_s"]),
                    "source": row["source"],
                })
            except (KeyError, ValueError, TypeError, database.sqlite3.IntegrityError) as e:
                print(f"line {line} skipped: {e}")
    return added


def parse_tomtom(road_id, data, observed_at):
    seg = data["flowSegmentData"]
    if seg.get("roadClosure"):
        return None
    return {
        "road_id": road_id,
        "observed_at": observed_at,
        "travel_time_s": seg["currentTravelTime"],
        "free_flow_s": seg["freeFlowTravelTime"],
        "source": "tomtom",
    }


def collect_tomtom(conn):
    if os.environ.get("TRAFFIC_STORAGE_PERMITTED") != "yes":
        raise SystemExit("TomTom collection is off. See the notes at the top of traffic.py.")
    key = os.environ["TOMTOM_API_KEY"]
    for road in load_roads():
        try:
            response = requests.get(
                TOMTOM_URL,
                params={"key": key, "point": f"{road['lat']},{road['lon']}"},
                timeout=20,
            )
            response.raise_for_status()
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            row = parse_tomtom(road["id"], response.json(), now)
        except (requests.RequestException, KeyError, ValueError) as e:
            # never print the exception text: the URL contains the key
            print(f"{road['id']}: failed ({type(e).__name__})")
            continue
        if row:
            database.insert(conn, "traffic", row)
        print(f"{road['id']}: {'saved' if row else 'road closed'}")


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    conn = database.connect()
    if sys.argv[1] == "--tomtom":
        collect_tomtom(conn)
    else:
        print(f"added {load_csv(conn, sys.argv[1])} rows")


if __name__ == "__main__":
    main()
