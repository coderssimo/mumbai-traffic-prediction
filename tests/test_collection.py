from src import database
from src.collection import traffic, weather


def test_weather_parse_and_insert(tmp_path):
    data = {
        "current": {"time": 0, "interval": 900, "temperature_2m": 28.0,
                    "relative_humidity_2m": 80, "precipitation": 1.2},
        "hourly": {"time": [3600], "precipitation": [2.0],
                   "precipitation_probability": [70]},
    }
    now, forecast = weather.parse("r1", data, "2026-01-01T00:00:00+00:00")
    conn = database.connect(tmp_path / "t.db")
    assert database.insert(conn, "weather", now) == 1
    assert database.insert(conn, "weather", now) == 0
    assert database.insert(conn, "weather_forecast", forecast[0]) == 1


def test_csv_skips_bad_rows(tmp_path):
    path = tmp_path / "s.csv"
    path.write_text(
        "road_id,observed_at,travel_time_s,free_flow_s,source\n"
        "weh_andheri,2026-12-23T09:15:00+05:30,420,180,manual\n"
        "weh_andheri,2026-12-23T09:30:00,420,180,manual\n"
        "weh_andheri,2026-12-23T09:45:00+05:30,-1,180,manual\n"
        "nowhere,2026-12-23T09:15:00+05:30,420,180,manual\n"
    )
    conn = database.connect(tmp_path / "t.db")
    assert traffic.load_csv(conn, path) == 1
    stored = conn.execute("SELECT observed_at FROM traffic").fetchone()[0]
    assert stored == "2026-12-23T03:45:00+00:00"


def test_tomtom_parse():
    data = {"flowSegmentData": {"currentTravelTime": 90, "freeFlowTravelTime": 60}}
    assert traffic.parse_tomtom("r1", data, "x")["travel_time_s"] == 90
