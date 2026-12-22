import csv
from datetime import date

from src import database

out = database.ROOT / "data_log"
out.mkdir(exist_ok=True)
conn = database.connect()

for table in ("weather", "weather_forecast"):
    rows = conn.execute(f"SELECT * FROM {table}")
    path = out / f"{table}_{date.today()}.csv"
    new = not path.exists()
    with path.open("a", newline="") as f:
        writer = csv.writer(f)
        if new:
            writer.writerow([c[0] for c in rows.description])
        writer.writerows(rows)