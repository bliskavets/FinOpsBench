import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a richer SQLite database that models a more
realistic finance-reporting domain.  The key information required to answer the
question (the expected stock-price volatility for fiscal-years 2007 and 2008)
remains present, but it is now buried inside a relational structure with
multiple reference tables and plenty of distracting facts.

Schema (augmented version)
==========================
1. fiscal_years
   year_id  INTEGER PRIMARY KEY  -- surrogate key
   year     INTEGER NOT NULL UNIQUE
   note     TEXT                 -- arbitrary textual note

2. assumption_metrics
   metric_id INTEGER PRIMARY KEY
   name      TEXT NOT NULL UNIQUE        -- e.g. "expected_volatility"
   units     TEXT                        -- e.g. "ratio", "percent", "years"

3. option_assumption_values
   year_id   INTEGER REFERENCES fiscal_years(year_id)
   metric_id INTEGER REFERENCES assumption_metrics(metric_id)
   value     REAL NOT NULL               -- stored in canonical units
   PRIMARY KEY (year_id, metric_id)

4. market_data (noise table – not required for the task)
   year_id INTEGER
   data_key TEXT   -- e.g. "closing_price"
   value    REAL
   PRIMARY KEY (year_id, data_key)

Additional years, metrics and market data are inserted so that agents must
learn to filter the correct join-path rather than relying on a single flat
row.
"""

EXPECTED_VOLATILITIES = {
    2006: 0.3534,
    2007: 0.3677,
    2008: 0.3845,
}

ALL_YEARS = list(range(2004, 2011))  # 2004 ‑ 2010 inclusive (adds noise years)

METRICS = [
    ("expected_volatility", "ratio"),
    ("weighted_average_fair_value", "usd"),
    ("dividend_yield", "percent"),
    ("expected_life", "years"),
    ("risk_free_rate", "percent"),
]

random.seed(42)  # deterministic noise


def build_db(db_path: Path):
    # Ensure directory exists & reset db if already present
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # --- create tables ------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE fiscal_years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL UNIQUE,
            note    TEXT
        );

        CREATE TABLE assumption_metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL UNIQUE,
            units     TEXT
        );

        CREATE TABLE option_assumption_values (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES fiscal_years(year_id),
            FOREIGN KEY (metric_id) REFERENCES assumption_metrics(metric_id)
        );

        CREATE TABLE market_data (
            year_id  INTEGER,
            data_key TEXT,
            value    REAL,
            PRIMARY KEY (year_id, data_key),
            FOREIGN KEY (year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    # --- populate fiscal_years ---------------------------------------------
    cur.executemany(
        "INSERT INTO fiscal_years (year, note) VALUES (?, ?)",
        [(y, f"auto-generated row for {y}") for y in ALL_YEARS],
    )

    # map: year -> surrogate key
    cur.execute("SELECT year_id, year FROM fiscal_years")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # --- populate assumption_metrics ----------------------------------------
    cur.executemany(
        "INSERT INTO assumption_metrics (name, units) VALUES (?, ?)", METRICS
    )
    cur.execute("SELECT metric_id, name FROM assumption_metrics")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # --- helper to generate pseudo-random but plausible finance numbers -----
    def rand_between(a: float, b: float):
        return round(random.uniform(a, b), 4)

    # --- insert option_assumption_values ------------------------------------
    rows = []
    for year in ALL_YEARS:
        yid = year_id_map[year]
        # expected_volatility – true values for 2006-2008, noise for others
        ev_value = EXPECTED_VOLATILITIES.get(year)
        if ev_value is None:
            ev_value = rand_between(0.25, 0.45)
        rows.append((yid, metric_id_map["expected_volatility"], ev_value))

        # other metrics – completely irrelevant for the target computation
        rows.append((yid, metric_id_map["weighted_average_fair_value"], rand_between(10, 40)))
        rows.append((yid, metric_id_map["dividend_yield"], rand_between(0.5, 5.0)))
        rows.append((yid, metric_id_map["expected_life"], rand_between(4.0, 7.0)))
        rows.append((yid, metric_id_map["risk_free_rate"], rand_between(1.0, 6.0)))

    cur.executemany(
        "INSERT INTO option_assumption_values (year_id, metric_id, value) VALUES (?, ?, ?)",
        rows,
    )

    # --- insert market_data noise ------------------------------------------
    market_keys = ["closing_price", "shares_outstanding", "intraday_high"]
    market_rows = []
    for year in ALL_YEARS:
        yid = year_id_map[year]
        market_rows.extend(
            [
                (yid, "closing_price", rand_between(10, 100)),
                (yid, "shares_outstanding", rand_between(50, 500)),
                (yid, "intraday_high", rand_between(10, 120)),
            ]
        )
    cur.executemany(
        "INSERT INTO market_data (year_id, data_key, value) VALUES (?, ?, ?)",
        market_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
