import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, choice

"""
Augmented synthetic-database generator (fixed).

Root-cause of the earlier crash:
    We created random *distractor* rows without checking that the
    (entity_id, year, metric_code) tuple was unique.  Because the schema
    enforces a UNIQUE constraint on that composite primary key, inserting a
    duplicate raised `sqlite3.IntegrityError`.

Solution implemented below:
    1. Keep a Python `set` of already-used primary-key tuples so duplicates
       are skipped.
    2. Use `INSERT OR IGNORE` for extra safety (shouldn’t trigger now, but
       gives idempotency if the generator is re-run without dropping the DB).

Everything else (schema, true values, distractor noise) remains unchanged.
"""

################################################################################
# Constants & helpers
################################################################################

CUM_RET_5Y = "CUM_RET_5Y"  # metric code that stores the *relevant* numbers


def _create_schema(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS peer_group_members;
        DROP TABLE IF EXISTS performance;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS entities;

        CREATE TABLE entities (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL UNIQUE,
            category  TEXT NOT NULL            -- e.g. company / index / etf
        );

        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE metrics (
            code        TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );

        CREATE TABLE performance (
            entity_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric_code TEXT    NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (entity_id, year, metric_code),
            FOREIGN KEY (entity_id)   REFERENCES entities(id),
            FOREIGN KEY (year)        REFERENCES years(year),
            FOREIGN KEY (metric_code) REFERENCES metrics(code)
        );

        CREATE TABLE peer_group_members (
            peer_group TEXT    NOT NULL,
            entity_id  INTEGER NOT NULL,
            PRIMARY KEY (peer_group, entity_id),
            FOREIGN KEY (entity_id) REFERENCES entities(id)
        );
        """
    )


def _populate_dimension_tables(cur):
    # years 2005-2020 inclusive
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in range(2005, 2021)])

    # metrics – add a few distractors
    metric_rows = [
        (CUM_RET_5Y, "Five-year cumulative total return (rebased to 100 at t0)"),
        ("DIV_YIELD", "Dividend yield %"),
        ("PE_RATIO", "Price-to-earnings ratio"),
        ("TRAIL_12M_RET", "Trailing 12-month total return"),
    ]
    cur.executemany("INSERT INTO metrics(code, description) VALUES (?, ?)", metric_rows)

    # entities – mix of companies / indices / ETFs
    entity_list = [
        ("CME Group Inc.", "company"),
        ("S&P 500", "index"),
        ("NASDAQ 100", "index"),
        ("Dow Jones Industrial Average", "index"),
        ("IntercontinentalExchange Inc.", "company"),
        ("CBOE Holdings Inc.", "company"),
        ("NYSE Euronext", "company"),
        ("Some Random Tech Co.", "company"),
        ("Global Commodities ETF", "etf"),
    ]
    cur.executemany("INSERT INTO entities(name, category) VALUES (?, ?)", entity_list)

    # Build name → id mapping
    cur.execute("SELECT id, name FROM entities")
    return {name: id_ for id_, name in cur.fetchall()}


def _insert_performance(cur, entity_ids):
    """Insert both *true* rows and loads of noisy distractors."""

    # --------------
    # True values
    # --------------
    true_performance = {
        2006: {"CME Group Inc.": 139.48, "S&P 500": 115.80},
        2007: {"CME Group Inc.": 188.81, "S&P 500": 122.16},
        2008: {"CME Group Inc.": 58.66, "S&P 500": 76.96},
        2009: {"CME Group Inc.": 96.37, "S&P 500": 97.33},
        2010: {"CME Group Inc.": 93.73, "S&P 500": 111.99},
    }

    used_keys = set()  # (entity_id, year, metric_code)
    perf_rows = []

    for year, mapping in true_performance.items():
        for name, value in mapping.items():
            key = (entity_ids[name], year, CUM_RET_5Y)
            used_keys.add(key)
            perf_rows.append((*key, value))

    # -----------------------------
    # Random distractor population
    # -----------------------------
    other_metric_codes = [
        row[0]
        for row in cur.execute("SELECT code FROM metrics WHERE code != ?", (CUM_RET_5Y,))
    ]

    other_entity_ids = [
        id_
        for name, id_ in entity_ids.items()
        if name not in ("CME Group Inc.", "S&P 500")
    ]

    for year in range(2006, 2020):  # 2006-2019 inclusive
        # ≈5 completely random rows (metric varies, entity varies)
        attempts = 0
        while attempts < 20 and len([k for k in used_keys if k[1] == year]) < 5:
            e_id = choice(other_entity_ids)
            metric = choice(other_metric_codes)
            key = (e_id, year, metric)
            if key in used_keys:
                attempts += 1
                continue
            used_keys.add(key)
            value = round(uniform(10, 500), 2)
            perf_rows.append((*key, value))

        # One CUM_RET_5Y row for EVERY other entity each year
        for e_id in other_entity_ids:
            key = (e_id, year, CUM_RET_5Y)
            if key in used_keys:
                continue
            used_keys.add(key)
            value = round(uniform(30, 300), 2)
            perf_rows.append((*key, value))

    # Bulk insert – INSERT OR IGNORE used for extra safety
    cur.executemany(
        "INSERT OR IGNORE INTO performance(entity_id, year, metric_code, value) VALUES (?, ?, ?, ?)",
        perf_rows,
    )


def _insert_peer_groups(cur, entity_ids):
    """Add irrelevant peer-group rows (pure noise)."""
    groups = {
        "old_peer_group": [
            "IntercontinentalExchange Inc.",
            "NYSE Euronext",
            "NASDAQ 100",  # intentionally wrong type
        ],
        "new_peer_group": [
            "IntercontinentalExchange Inc.",
            "NYSE Euronext",
            "CBOE Holdings Inc.",
        ],
    }

    rows = [
        (gname, entity_ids[member])
        for gname, members in groups.items()
        for member in members
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO peer_group_members(peer_group, entity_id) VALUES (?, ?)",
        rows,
    )


################################################################################
# Public entry-point
################################################################################

def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    entity_ids = _populate_dimension_tables(cur)
    _insert_performance(cur, entity_ids)
    _insert_peer_groups(cur, entity_ids)

    conn.commit()
    conn.close()


def main():  # pragma: no cover
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
