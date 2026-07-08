import argparse
import random
import sqlite3
from pathlib import Path
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py (FIXED)
-----------------------------------------
Creates an *augmented* SQLite database with a more elaborate schema than the
minimal one.  The previous version occasionally generated a KeyError because
random sampling of daily VaR dates could spill over into the year **2018**
which is not present in the reference dictionary `TRUE_VAR_VALUES`.

Changes vs. previous buggy version
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
1. `total_days` calculation corrected.  We now compute the *exclusive* number
   of days between `start_date` and `end_date` and use `random.randint(0, total_days - 1)`.
   This guarantees that the maximum generated date is **2017-12-31**.
2. Minor type-hint / doc-string clean-up (not functionally relevant).
"""

###############################################################################
#                                DATA VALUES                                  #
###############################################################################
TRUE_VAR_VALUES = {
    # category -> {year -> avg_daily_var}
    "interest rates": {2015: 47, 2016: 45, 2017: 40},
    "equity prices":  {2015: 26, 2016: 25, 2017: 24},
    "currency rates": {2015: 30, 2016: 21, 2017: 12},
    "commodity prices": {2015: 20, 2016: 17, 2017: 13},
    # Extra categories (decoys)
    "credit spreads":  {2015: 33, 2016: 29, 2017: 27},
    "mortgage rates":  {2015: 18, 2016: 19, 2017: 16},
}

REGIONS = [
    "AMER",
    "EMEA",
    "APAC",
]

DESKS = [
    "Macro-IR-NYC",
    "Macro-IR-LDN",
    "Equities-Delta-LDN",
    "FX-Spot-SGP",
    "Commod-Oil-NYC",
]

###############################################################################
#                               DB FUNCTIONS                                  #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS risk_category (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS var_observation (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            avg_daily_var REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES risk_category(id)
        );

        CREATE TABLE IF NOT EXISTS market_region (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS var_by_region (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            region_id     INTEGER NOT NULL,
            avg_daily_var REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES risk_category(id),
            FOREIGN KEY (region_id)   REFERENCES market_region(id)
        );

        CREATE TABLE IF NOT EXISTS daily_var (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            obs_date    TEXT    NOT NULL,
            category_id INTEGER NOT NULL,
            desk        TEXT    NOT NULL,
            var_amount  REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES risk_category(id)
        );
        """
    )
    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection) -> dict:
    """Insert `risk_category` and `market_region` records.

    Returns
    -------
    dict
        Mapping from **category name** -> **category id**.
    """
    cur = conn.cursor()

    # risk_category
    for cat in TRUE_VAR_VALUES.keys():
        cur.execute("INSERT OR IGNORE INTO risk_category(name) VALUES (?);", (cat,))
    conn.commit()

    cat_name_to_id = {name: cid for name, cid in cur.execute("SELECT name, id FROM risk_category;").fetchall()}

    # market_region
    for region in REGIONS:
        cur.execute("INSERT OR IGNORE INTO market_region(region) VALUES (?);", (region,))
    conn.commit()

    return cat_name_to_id


def populate_var_observation(conn: sqlite3.Connection, cat_name_to_id: dict) -> None:
    cur = conn.cursor()
    rows = [
        (year, cat_name_to_id[cat], value)
        for cat, yearly in TRUE_VAR_VALUES.items()
        for year, value in yearly.items()
    ]
    cur.executemany(
        "INSERT INTO var_observation(year, category_id, avg_daily_var) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def populate_var_by_region(conn: sqlite3.Connection, cat_name_to_id: dict) -> None:
    cur = conn.cursor()
    region_rows = cur.execute("SELECT id, region FROM market_region;").fetchall()
    region_id_lookup = {region: rid for rid, region in region_rows}

    rows = []
    for cat, yearly in TRUE_VAR_VALUES.items():
        cat_id = cat_name_to_id[cat]
        for year, global_avg in yearly.items():
            for region in REGIONS:
                perturb_pct = random.uniform(-0.2, 0.2)
                regional_avg = round(global_avg * (1 + perturb_pct), 2)
                rows.append((year, cat_id, region_id_lookup[region], regional_avg))

    cur.executemany(
        "INSERT INTO var_by_region(year, category_id, region_id, avg_daily_var) VALUES (?, ?, ?, ?);",
        rows,
    )
    conn.commit()


def populate_daily_var(conn: sqlite3.Connection, cat_name_to_id: dict) -> None:
    """Populate *daily_var* with random samples for noise / decoy purposes."""
    cur = conn.cursor()

    start_date = date(2015, 1, 1)
    end_date = date(2017, 12, 31)

    # Difference in days **exclusive** of the end date, so that added `delta` in
    # [0, total_days - 1] always produces a date ≤ end_date.
    total_days = (end_date - start_date).days  # 1095 days for 3 years

    sample_size = 20_000  # keep DB manageable
    rows = []
    for _ in range(sample_size):
        delta_days = random.randint(0, total_days - 1)
        obs_date = start_date + timedelta(days=delta_days)

        cat = random.choice(list(TRUE_VAR_VALUES.keys()))
        cat_id = cat_name_to_id[cat]
        desk = random.choice(DESKS)

        year_avg = TRUE_VAR_VALUES[cat][obs_date.year]
        var_amount = round(year_avg * (1 + random.uniform(-0.5, 0.5)), 2)

        rows.append((obs_date.isoformat(), cat_id, desk, var_amount))

    cur.executemany(
        "INSERT INTO daily_var(obs_date, category_id, desk, var_amount) VALUES (?,?,?,?);",
        rows,
    )
    conn.commit()

###############################################################################
#                                  DRIVER                                     #
###############################################################################

def main(output_path: str) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    if Path(output_path).exists():
        Path(output_path).unlink()

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        cat_name_to_id = populate_reference_tables(conn)
        populate_var_observation(conn, cat_name_to_id)
        populate_var_by_region(conn, cat_name_to_id)
        populate_daily_var(conn, cat_name_to_id)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database for VaR analysis (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)