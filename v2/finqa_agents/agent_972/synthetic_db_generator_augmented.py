import argparse
import random
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
--------------------------------------
This version builds a *richer* finance-style schema to make the reasoning
path longer and introduce potential distractions for an autonomous agent.
Only a subset of the stored data is actually required to answer the
question about the percentage change in rental expense between 2003 and
2004.

Schema (high-level)
===================
1. metrics
   - id          INTEGER primary key
   - metric      TEXT    (e.g., "gross_rental_expense", "sublease_income")
   - year        INTEGER (fiscal year)
   - amount      INTEGER (in thousands USD)
   - currency    TEXT    (all values are "USD", but other currencies are
                         inserted to create noise)

2. fiscal_calendar   -- irrelevant for the task but realistic noise
   - year        INTEGER primary key
   - start_date  TEXT (YYYY-MM-DD)
   - end_date    TEXT

3. locations         -- irrelevant distraction (lease locations)
   - location_id INTEGER primary key
   - name        TEXT

4. lease_mapping     -- irrelevant, maps expense metrics to locations
   - metric_id   INTEGER  (FK -> metrics.id)
   - location_id INTEGER  (FK -> locations.location_id)

Only table (1) is needed to compute the correct answer, but the other
three tables exist to enlarge the search space.
"""

###############################################################################
# Helper functions for synthetic data generation                              #
###############################################################################

def _insert_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Helper to execute executemany & keep code compact."""
    cur.executemany(sql, rows)


def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing objects so the script is idempotent
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS lease_mapping;
        DROP TABLE IF EXISTS locations;
        DROP TABLE IF EXISTS fiscal_calendar;
        DROP TABLE IF EXISTS metrics;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            metric  TEXT NOT NULL,
            year    INTEGER NOT NULL,
            amount  INTEGER NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD'
        );

        CREATE TABLE fiscal_calendar (
            year       INTEGER PRIMARY KEY,
            start_date TEXT,
            end_date   TEXT
        );

        CREATE TABLE locations (
            location_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );

        CREATE TABLE lease_mapping (
            metric_id   INTEGER,
            location_id INTEGER,
            FOREIGN KEY(metric_id)   REFERENCES metrics(id),
            FOREIGN KEY(location_id) REFERENCES locations(location_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate `metrics` table with relevant + noise data
    # ------------------------------------------------------------------
    # Relevant data (in thousands USD)
    relevant_rows = [
        ("gross_rental_expense", 2002, 3144, "USD"),  # net 2462 + sublease 682
        ("sublease_income",      2002,  682, "USD"),
        ("gross_rental_expense", 2003, 5373, "USD"),  # net 4963 + sublease 410
        ("sublease_income",      2003,  410, "USD"),
        ("gross_rental_expense", 2004, 4937, "USD"),  # net 4660 + sublease 277
        ("sublease_income",      2004,  277, "USD"),
    ]

    # Irrelevant metrics for extra confusion
    noise_metrics = [
        "maintenance_expense",
        "office_supplies",
        "travel_expense",
        "gross_rental_expense",  # duplicate years not required
        "sublease_income"
    ]
    noise_rows = []
    for yr in range(2000, 2006):
        for m in noise_metrics:
            # skip rows that would clash with already-inserted relevant ones
            if (m.startswith("gross_rental_expense") and yr in (2002, 2003, 2004)) or (
                m.startswith("sublease_income") and yr in (2002, 2003, 2004)
            ):
                continue
            amount = random.randint(100, 6000)
            currency = random.choice(["USD", "EUR", "JPY"])
            noise_rows.append((m, yr, amount, currency))

    # Bulk insert
    _insert_many(cur, "INSERT INTO metrics (metric, year, amount, currency) VALUES (?,?,?,?);", relevant_rows + noise_rows)

    # ------------------------------------------------------------------
    # Populate `fiscal_calendar` (noise)
    # ------------------------------------------------------------------
    cal_rows = []
    for yr in range(1998, 2010):
        cal_rows.append((yr, f"{yr-1}-10-01", f"{yr}-09-30"))
    _insert_many(cur, "INSERT INTO fiscal_calendar (year, start_date, end_date) VALUES (?,?,?);", cal_rows)

    # ------------------------------------------------------------------
    # Populate `locations` and `lease_mapping` (noise)
    # ------------------------------------------------------------------
    loc_names = ["Bedford Facility", "San Diego Office", "European HQ", "Asia-Pac Hub"]
    loc_rows = [(name,) for name in loc_names]
    _insert_many(cur, "INSERT INTO locations (name) VALUES (?);", loc_rows)

    # Map a subset of metric rows to random locations (pure noise)
    cur.execute("SELECT id FROM metrics WHERE metric LIKE '%rental_expense%';")
    metric_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT location_id FROM locations;")
    location_ids = [r[0] for r in cur.fetchall()]
    mapping_rows = []
    for mid in metric_ids:
        mapping_rows.append((mid, random.choice(location_ids)))
    _insert_many(cur, "INSERT INTO lease_mapping (metric_id, location_id) VALUES (?,?);", mapping_rows)

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite file to create / overwrite",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    build_db(conn)
    conn.close()


if __name__ == "__main__":
    main()
