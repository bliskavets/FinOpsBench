import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py

This **augmented** database generator builds on the very small schema used in
`synthetic_db_generator.py` and explodes it into a mini-data-warehouse-like
layout.  The goal is to make the retrieval path longer (via joins) and to add a
lot of distracting data that is *not* needed for the final answer.

Schema overview (star-schema-ish):
---------------------------------------------------------------------
companies              (company_id INTEGER PK,  name TEXT UNIQUE)
metrics                (metric_id  INTEGER PK,  name TEXT UNIQUE, unit TEXT)
financial_facts        (company_id, year, metric_id, value,      PRIMARY KEY(company_id, year, metric_id))

---  purely distractor / noise tables  ---
weather                (station_id INTEGER PK,  station_name TEXT,  latitude REAL, longitude REAL)
weather_observations   (station_id, date TEXT, temp_c REAL, rain_mm REAL)
fuel_prices            (fuel_id INTEGER PK, fuel_name TEXT, unit TEXT)
fuel_price_history     (fuel_id, date TEXT, price_per_unit REAL)

Only the first three tables are *required* by the tools that ultimately answer
our target question.  Everything else is filler to confuse a naïve agent that
blindly enumerates tables.

Rows inserted:
1.   Two target rows in financial_facts with metric "net_revenue" for years
     2015 and 2016 for company "Entergy New Orleans, Inc.".
2.   Roughly ~50 useless rows across many other companies & metrics so that the
     correct information is buried.
3.   Hundreds of records in the noise tables.
"""

TARGET_COMPANY = "Entergy New Orleans, Inc."
TARGET_METRIC = "net_revenue"
TARGET_VALUES = {
    2015: 293.9,
    2016: 317.2,
}

OTHER_COMPANIES = [
    "Some Other Utility Co.",
    "Northwind Power LLC",
    "Acme Energy Holdings",
    "Global Hydro Corp.",
    "Pelican State Electric",
]

OTHER_METRICS = [
    ("operating_income", "million_usd"),
    ("ebitda", "million_usd"),
    ("customer_count", "thousand"),
    ("fuel_expense", "million_usd"),
    ("power_sold", "gwh"),
]

NOISE_YEARS = list(range(2010, 2021))


def random_val(metric_name: str):
    """Generate a pseudo-random but reasonable value for a given metric."""
    if metric_name == "customer_count":
        return round(random.uniform(200, 800), 1)
    elif metric_name == "power_sold":
        return round(random.uniform(1000, 5000), 0)
    else:  # money-like metrics
        return round(random.uniform(50, 800), 1)


def build_database(path: str):
    # Ensure folder exists & delete any old DB
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign keys for integrity
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            unit         TEXT NOT NULL
        );

        CREATE TABLE financial_facts (
            company_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            value        REAL    NOT NULL,
            PRIMARY KEY (company_id, year, metric_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );

        --  noise tables below  --
        CREATE TABLE weather (
            station_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            station_name   TEXT,
            latitude       REAL,
            longitude      REAL
        );

        CREATE TABLE weather_observations (
            station_id   INTEGER,
            date         TEXT,
            temp_c       REAL,
            rain_mm      REAL,
            FOREIGN KEY (station_id) REFERENCES weather(station_id)
        );

        CREATE TABLE fuel_prices (
            fuel_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            fuel_name TEXT,
            unit      TEXT
        );

        CREATE TABLE fuel_price_history (
            fuel_id INTEGER,
            date    TEXT,
            price_per_unit REAL,
            FOREIGN KEY (fuel_id) REFERENCES fuel_prices(fuel_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference (dimension) tables
    # ------------------------------------------------------------------
    # companies
    all_companies = [TARGET_COMPANY] + OTHER_COMPANIES
    cur.executemany("INSERT INTO companies (name) VALUES (?);", [(c,) for c in all_companies])

    # metrics (ensure target metric is first so it gets metric_id=1; not required but handy)
    metric_rows = [(TARGET_METRIC, "million_usd")] + OTHER_METRICS
    cur.executemany("INSERT INTO metrics (name, unit) VALUES (?, ?);", metric_rows)

    # Look-up helpers
    cur.execute("SELECT company_id, name FROM companies;")
    company_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT metric_id, name FROM metrics;")
    metric_map = {name: mid for mid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the *critical* rows for the correct answer
    # ------------------------------------------------------------------
    for yr, val in TARGET_VALUES.items():
        cur.execute(
            "INSERT INTO financial_facts (company_id, year, metric_id, value) VALUES (?, ?, ?, ?);",
            (company_map[TARGET_COMPANY], yr, metric_map[TARGET_METRIC], val),
        )

    # ------------------------------------------------------------------
    # Insert a bunch of decoy / irrelevant financial facts
    # ------------------------------------------------------------------
    for comp in OTHER_COMPANIES:
        for yr in NOISE_YEARS:
            for metric_name, _unit in OTHER_METRICS + [(TARGET_METRIC, "million_usd")]:
                # Generate values, but keep "net_revenue" somewhat realistic / increasing
                if metric_name == TARGET_METRIC:
                    base = random.uniform(250, 600)
                    val = round(base + (yr - 2010) * random.uniform(0.5, 3.0), 1)
                else:
                    val = random_val(metric_name)
                cur.execute(
                    "INSERT INTO financial_facts (company_id, year, metric_id, value) VALUES (?, ?, ?, ?);",
                    (company_map[comp], yr, metric_map[metric_name], val),
                )

    # Add *even more* irrelevant rows for the target company but different metrics
    for yr in NOISE_YEARS:
        if yr in TARGET_VALUES:  # skip years we already inserted for net_revenue
            continue
        for metric_name, _unit in OTHER_METRICS:
            cur.execute(
                "INSERT INTO financial_facts (company_id, year, metric_id, value) VALUES (?, ?, ?, ?);",
                (company_map[TARGET_COMPANY], yr, metric_map[metric_name], random_val(metric_name)),
            )

    # ------------------------------------------------------------------
    # Populate noise tables (weather & fuel prices)
    # ------------------------------------------------------------------
    # Few fake weather stations
    stations = [
        ("New Orleans Downtown", 29.9511, -90.0715),
        ("Baton Rouge Airport", 30.5329, -91.1496),
        ("Jackson Station", 32.3012, -90.1870),
    ]
    cur.executemany("INSERT INTO weather (station_name, latitude, longitude) VALUES (?, ?, ?);", stations)

    cur.execute("SELECT station_id FROM weather;")
    station_ids = [row[0] for row in cur.fetchall()]

    start_date = datetime(2014, 1, 1)
    for day_offset in range(0, 365 * 3, 3):  # every 3rd day for 3 years
        date_str = (start_date + timedelta(days=day_offset)).strftime("%Y-%m-%d")
        for sid in station_ids:
            cur.execute(
                "INSERT INTO weather_observations (station_id, date, temp_c, rain_mm) VALUES (?, ?, ?, ?);",
                (
                    sid,
                    date_str,
                    round(random.uniform(5, 35), 1),
                    round(random.uniform(0, 20), 1),
                ),
            )

    # Fuel price table
    fuels = [
        ("Natural Gas", "usd_mmbtu"),
        ("Coal", "usd_ton"),
        ("Uranium", "usd_lb"),
    ]
    cur.executemany("INSERT INTO fuel_prices (fuel_name, unit) VALUES (?, ?);", fuels)

    cur.execute("SELECT fuel_id FROM fuel_prices;")
    fuel_ids = [row[0] for row in cur.fetchall()]
    today = datetime.today()
    for fid in fuel_ids:
        for month_back in range(0, 60):
            date = (today.replace(day=1) - timedelta(days=month_back * 30)).strftime("%Y-%m-%d")
            price = round(random.uniform(1, 10) * (1 + month_back * 0.01), 2)
            cur.execute(
                "INSERT INTO fuel_price_history (fuel_id, date, price_per_unit) VALUES (?, ?, ?);",
                (fid, date, price),
            )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    from datetime import timedelta  # needed inside build_database
    main()
