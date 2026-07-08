import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, choice, seed

"""
synthetic_db_generator_augmented.py
==================================
This *augmented* database generator purposefully expands the simple schema
created in `synthetic_db_generator.py` into a more relational – and noisy –
structure.  The goal is to make it harder for an autonomous agent to locate
and assemble the specific datapoints needed to answer the target question
(percentage change of the peer-group cumulative return from 2011 ➜ 2012).

Schema (v2 / augmented)
-----------------------
1.  entities
        id          INTEGER PRIMARY KEY
        name        TEXT UNIQUE                 -- e.g. "peer group"
        category    TEXT                        -- e.g. "index", "company"

2.  calendar_years
        id          INTEGER PRIMARY KEY
        year        INTEGER UNIQUE              -- e.g. 2011
        label       TEXT                        -- e.g. "FY2011"

3.  return_series
        id              INTEGER PRIMARY KEY
        entity_id       INTEGER REFERENCES entities(id)
        year_id         INTEGER REFERENCES calendar_years(id)
        series_type     TEXT                    -- "cumulative", "price", etc.
        value           REAL                    -- numeric value for series
        UNIQUE(entity_id, year_id, series_type)

4.  noise_metrics  (completely irrelevant but a red-herring for agents)
        id              INTEGER PRIMARY KEY
        entity_id       INTEGER REFERENCES entities(id)
        metric_name     TEXT
        metric_value    REAL

Design notes
------------
*   We keep the *truthful* cumulative-return values for the three original
    entities (jkhy, peer group, s&p 500) for years 2010-2015.
*   We add additional entities (dozens) and random data for distractions.
*   We store multiple series_type values; only `series_type == 'cumulative'`
    is relevant for the answer but the presence of others ("price",
    "dividend_yield") increases the search space.
*   `noise_metrics` is pure clutter.
"""

# ---------------------------------------------------------------------------
# Ground-truth values needed for the task (unchanged from the initial DB)
# ---------------------------------------------------------------------------
CUMULATIVE_RETURNS = {
    "jkhy": {
        2010: 100.00,
        2011: 127.44,
        2012: 148.62,
        2013: 205.60,
        2014: 263.21,
        2015: 290.88,
    },
    "peer group": {
        2010: 100.00,
        2011: 136.78,
        2012: 148.10,
        2013: 174.79,
        2014: 239.10,
        2015: 301.34,
    },
    "s&p 500": {
        2010: 100.00,
        2011: 130.69,
        2012: 137.81,
        2013: 166.20,
        2014: 207.10,
        2015: 222.47,
    },
}

# Additional distraction entities (random values will be generated)
DISTRACTION_ENTITIES = [
    "nasdaq composite",
    "dow jones industrial",
    "msci world",
] + [f"mock corp {i}" for i in range(1, 21)]  # 20 fake companies

SERIES_TYPES = ["cumulative", "price", "dividend_yield"]

# Deterministic randomness – makes the database generation reproducible
seed(42)


def create_schema(cur):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE entities (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE,
            category    TEXT
        );

        CREATE TABLE calendar_years (
            id      INTEGER PRIMARY KEY,
            year    INTEGER NOT NULL UNIQUE,
            label   TEXT
        );

        CREATE TABLE return_series (
            id          INTEGER PRIMARY KEY,
            entity_id   INTEGER NOT NULL,
            year_id     INTEGER NOT NULL,
            series_type TEXT    NOT NULL,
            value       REAL    NOT NULL,
            UNIQUE(entity_id, year_id, series_type),
            FOREIGN KEY(entity_id) REFERENCES entities(id),
            FOREIGN KEY(year_id)   REFERENCES calendar_years(id)
        );

        CREATE TABLE noise_metrics (
            id              INTEGER PRIMARY KEY,
            entity_id       INTEGER NOT NULL,
            metric_name     TEXT NOT NULL,
            metric_value    REAL NOT NULL,
            FOREIGN KEY(entity_id) REFERENCES entities(id)
        );
        """
    )


def populate_entities(cur):
    # Insert core + distraction entities
    all_entities = list(CUMULATIVE_RETURNS.keys()) + DISTRACTION_ENTITIES
    rows = [(name, ("index" if "index" in name or "&" in name or "nasdaq" in name else "company")) for name in all_entities]
    cur.executemany("INSERT INTO entities (name, category) VALUES (?, ?)", rows)


def populate_calendar_years(cur):
    # We cover a wider temporal range (2008-2020) to increase noise
    years = list(range(2008, 2021))
    cur.executemany(
        "INSERT INTO calendar_years (year, label) VALUES (?, ?)",
        [(y, f"FY{y}") for y in years],
    )


def _get_entity_id(cur, name):
    cur.execute("SELECT id FROM entities WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _get_year_id(cur, year):
    cur.execute("SELECT id FROM calendar_years WHERE year = ?", (year,))
    return cur.fetchone()[0]


def populate_return_series(cur):
    # 1) insert the TRUE cumulative series for ground-truth entities/years
    rows = []
    for entity, year_data in CUMULATIVE_RETURNS.items():
        entity_id = _get_entity_id(cur, entity)
        for year, value in year_data.items():
            year_id = _get_year_id(cur, year)
            rows.append((entity_id, year_id, "cumulative", value))
    cur.executemany(
        "INSERT INTO return_series (entity_id, year_id, series_type, value) VALUES (?, ?, ?, ?)",
        rows,
    )

    # 2) Generate random distraction data for all entities / years / series_types
    all_entity_ids = [row[0] for row in cur.execute("SELECT id FROM entities").fetchall()]
    all_year_ids = [row[0] for row in cur.execute("SELECT id FROM calendar_years").fetchall()]

    noise_rows = []
    for e_id in all_entity_ids:
        for y_id in all_year_ids:
            # Skip entries that already exist (ground-truth cumulative rows)
            for s_type in SERIES_TYPES:
                cur.execute(
                    "SELECT 1 FROM return_series WHERE entity_id=? AND year_id=? AND series_type=?",
                    (e_id, y_id, s_type),
                )
                if cur.fetchone():
                    continue  # already inserted

                # fabricate a plausible random number
                if s_type == "cumulative":
                    val = round(uniform(50.0, 350.0), 2)
                elif s_type == "price":
                    val = round(uniform(5.0, 500.0), 2)
                else:  # dividend_yield
                    val = round(uniform(0.0, 8.0), 2)
                noise_rows.append((e_id, y_id, s_type, val))

    # Bulk insert noise
    cur.executemany(
        "INSERT INTO return_series (entity_id, year_id, series_type, value) VALUES (?, ?, ?, ?)",
        noise_rows,
    )


def populate_noise_metrics(cur):
    metric_names = [
        "ebit_margin",
        "quick_ratio",
        "asset_turnover",
        "inventory_days",
    ]
    rows = []
    entity_ids = [row[0] for row in cur.execute("SELECT id FROM entities").fetchall()]
    for e_id in entity_ids:
        for m in metric_names:
            rows.append((e_id, m, round(uniform(0.1, 99.9), 2)))
    cur.executemany(
        "INSERT INTO noise_metrics (entity_id, metric_name, metric_value) VALUES (?, ?, ?)",
        rows,
    )


def build_database(path: Path):
    if path.exists():
        path.unlink()  # start fresh for idempotency

    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    create_schema(cur)
    populate_entities(cur)
    populate_calendar_years(cur)
    populate_return_series(cur)
    populate_noise_metrics(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database file to create / overwrite",
    )

    args = parser.parse_args()
    build_database(Path(args.output))
