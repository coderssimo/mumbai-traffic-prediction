-- All timestamps are UTC, ISO 8601.
CREATE TABLE IF NOT EXISTS traffic (
    road_id         TEXT NOT NULL,
    observed_at     TEXT NOT NULL,
    travel_time_s   REAL NOT NULL CHECK (travel_time_s > 0),
    free_flow_s     REAL NOT NULL CHECK (free_flow_s > 0),
    source          TEXT NOT NULL,          -- manual, gps, tomtom
    PRIMARY KEY (road_id, observed_at, source)
);

CREATE TABLE IF NOT EXISTS weather (
    road_id         TEXT NOT NULL,
    observed_at     TEXT NOT NULL,
    temperature_c   REAL,
    humidity_pct    REAL,
    rain_mm         REAL,                   -- total over interval_s
    interval_s      INTEGER,
    PRIMARY KEY (road_id, observed_at)
);

-- What was forecast, and when. Use this in training to avoid future leakage.
CREATE TABLE IF NOT EXISTS weather_forecast (
    road_id         TEXT NOT NULL,
    fetched_at      TEXT NOT NULL,
    target_time     TEXT NOT NULL,
    rain_mm         REAL,
    rain_prob_pct   REAL,
    PRIMARY KEY (road_id, fetched_at, target_time)
);
