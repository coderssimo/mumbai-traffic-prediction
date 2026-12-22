"""Fetch current weather and a short forecast from Open-Meteo (no API key).

Run from the project root:  python -m src.collection.weather
"""
from datetime import datetime, timezone

import requests

from src import database
from src.config import load_roads

URL = "https://api.open-meteo.com/v1/forecast"


def utc(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds")


def fetch(road):
    params = {
        "latitude": road["lat"],
        "longitude": road["lon"],
        "current": "temperature_2m,relative_humidity_2m,precipitation",
        "hourly": "precipitation,precipitation_probability",
        "forecast_hours": 3,
        "timeformat": "unixtime",
    }
    response = requests.get(URL, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def parse(road_id, data, fetched_at):
    cur = data["current"]
    now = {
        "road_id": road_id,
        "observed_at": utc(cur["time"]),
        "temperature_c": cur["temperature_2m"],
        "humidity_pct": cur["relative_humidity_2m"],
        "rain_mm": cur["precipitation"],
        "interval_s": cur["interval"],
    }
    hourly = data["hourly"]
    forecast = [
        {
            "road_id": road_id,
            "fetched_at": fetched_at,
            "target_time": utc(t),
            "rain_mm": mm,
            "rain_prob_pct": prob,
        }
        for t, mm, prob in zip(
            hourly["time"],
            hourly["precipitation"],
            hourly["precipitation_probability"],
        )
    ]
    return now, forecast


def main():
    conn = database.connect()
    failed = 0
    for road in load_roads():
        fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            now, forecast = parse(road["id"], fetch(road), fetched_at)
        except (requests.RequestException, KeyError, ValueError) as e:
            print(f"{road['id']}: failed ({type(e).__name__})")
            failed += 1
            continue
        database.insert(conn, "weather", now)
        for row in forecast:
            database.insert(conn, "weather_forecast", row)
        print(f"{road['id']}: {now['temperature_c']} C, {now['rain_mm']} mm")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
