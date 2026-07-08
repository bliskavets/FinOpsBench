import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Synthetic DB *augmented* generator for the "factory stores" scenario.
--------------------------------------------------------------------
Compared with the minimal database, this augmented version introduces a
richer schema and plenty of data that is irrelevant to the question –
with the express goal of tripping-up naïve agents that try to brute-force
scan everything.

Schema overview (PKs omitted for brevity):

    • region                – catalogue of geographic regions
    • store_count           – # of stores per region / store_type / date
    • exchange_rates        – COMPLETELY IRRELEVANT decoy table
    • holiday_calendar      – more noise, unrelated to the task

Only one particular slice of the *store_count* table is required to
answer the question (store_type = "factory", snapshot_date = "2014-03-29").
Everything else is there to increase search-space cardinality.
"""

# ---------------------------------------------------------------------------
# CONSTANTS – the authoritative numbers hidden inside the augmented noise
# ---------------------------------------------------------------------------
FACTORY_COUNTS_2014: List[Tuple[str, int]] = [
    ("the americas", 150),
    ("europe", 50),
    ("asia (a)", 35),
    ("total", 235),
]

# Some decoy regions / counts that *look* plausible but are useless.
DECOY_FACTORY_COUNTS_2014: List[Tuple[str, int]] = [
    ("africa", 27),
    ("middle east", 19),
    ("antarctica research bases", 3),
]

# For older snapshots (noise) -------------------------------------------------
FACTORY_COUNTS_2013: List[Tuple[str, int]] = [
    ("the americas", 142),
    ("europe", 47),
    ("asia (a)", 31),
    ("total", 220),
]

# Non-factory store types – more noise ---------------------------------------
OUTLET_COUNTS_2014: List[Tuple[str, int]] = [
    ("the americas", 64),
    ("europe", 18),
    ("asia (a)", 23),
    ("africa", 0),
]

CONCESSION_COUNTS_2014: List[Tuple[str, int]] = [
    ("europe", 90),
    ("asia (a)", 140),
]

# Exchange-rate dummy data (completely unrelated) -----------------------------
EXCHANGE_RATES: List[Tuple[str, str, float]] = [
    ("2014-03-29", "USD/JPY", 102.91),
    ("2014-03-29", "USD/EUR", 0.73),
    ("2014-03-29", "USD/GBP", 0.60),
]

# Public interface ------------------------------------------------------------

def build_database(db_path: Path) -> None:
    """Create the SQLite database (augmented version) and fill it with both
    the *useful* and the *distracting* data.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as con:
        cur = con.cursor()

        # -------------------------------------------------------------------
        # 1. Core tables
        # -------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS region (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT UNIQUE NOT NULL,
                continent   TEXT
            );

            CREATE TABLE IF NOT EXISTS store_count (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                region_id      INTEGER NOT NULL,
                store_type     TEXT NOT NULL,         -- e.g. "factory", "outlet"
                store_count    INTEGER NOT NULL,
                snapshot_date  TEXT NOT NULL,
                FOREIGN KEY(region_id) REFERENCES region(id)
            );

            -- Two decoy tables to bloat the schema
            CREATE TABLE IF NOT EXISTS exchange_rates (
                snapshot_date TEXT,
                pair          TEXT,
                rate          REAL
            );

            CREATE TABLE IF NOT EXISTS holiday_calendar (
                country_code TEXT,
                holiday_date TEXT,
                name         TEXT
            );
            """
        )

        # -------------------------------------------------------------------
        # 2. Populate REGION table (unique names only)
        # -------------------------------------------------------------------
        region_names = {
            *(r for r, _ in FACTORY_COUNTS_2014),
            *(r for r, _ in DECOY_FACTORY_COUNTS_2014),
            *(r for r, _ in DECOY_FACTORY_COUNTS_2014),
        }
        for name in sorted(region_names):
            cur.execute(
                "INSERT OR IGNORE INTO region (name, continent) VALUES (?, ?);",
                (name, _infer_continent(name)),
            )

        # Helper to resolve FK quickly
        def region_id(region_name: str) -> int:
            (rid,) = cur.execute(
                "SELECT id FROM region WHERE name = ?;", (region_name,)
            ).fetchone()
            return rid

        # -------------------------------------------------------------------
        # 3. Insert STORE_COUNT data (useful + noisy)
        # -------------------------------------------------------------------
        def insert_counts(rows: List[Tuple[str, int]], store_type: str, date: str):
            cur.executemany(
                """
                INSERT INTO store_count (region_id, store_type, store_count, snapshot_date)
                VALUES (?,?,?,?);
                """,
                [
                    (region_id(region), store_type, cnt, date)
                    for region, cnt in rows
                ],
            )

        # Useful rows
        insert_counts(FACTORY_COUNTS_2014, "factory", "2014-03-29")
        insert_counts(FACTORY_COUNTS_2013, "factory", "2013-03-30")

        # Noise rows
        insert_counts(DECOY_FACTORY_COUNTS_2014, "factory", "2014-03-29")
        insert_counts(OUTLET_COUNTS_2014, "outlet", "2014-03-29")
        insert_counts(CONCESSION_COUNTS_2014, "concession", "2014-03-29")

        # Exchange-rate decoys ------------------------------------------------
        cur.executemany(
            "INSERT INTO exchange_rates (snapshot_date, pair, rate) VALUES (?,?,?);",
            EXCHANGE_RATES,
        )

        # Holiday calendar decoy (very minimal)
        cur.execute(
            "INSERT INTO holiday_calendar (country_code, holiday_date, name) VALUES ('US', '2014-03-29', 'National Vietnam War Veterans Day');"
        )

        con.commit()


def _infer_continent(region_name: str) -> str:
    """A *very* rough heuristic to assign a continent label – only for flavour."""
    n = region_name.lower()
    if "america" in n:
        return "americas"
    if "europe" in n:
        return "europe"
    if "asia" in n:
        return "asia"
    if "africa" in n:
        return "africa"
    if "middle east" in n:
        return "asia"  # geopolitical simplification
    return "other"


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB for the factory-stores scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the output SQLite DB file.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
