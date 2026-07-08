import argparse
import sqlite3
import os
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds an *augmented* SQLite database that represents contractual
obligations for International Paper.  Compared with the minimal version
(synthetic_db_generator.py) the schema is expanded and the data volume is
significantly larger so that the reasoning path for an agent becomes longer.

Schema (overview)
=================
1. obligation_categories
   id          INTEGER  PK
   code        TEXT     UNIQUE  (e.g. "PUR")
   description TEXT              human-readable name (e.g. "purchase_obligations")

2. obligation_schedules
   id              INTEGER PK
   category_id     INTEGER  FK -> obligation_categories(id)
   year            INTEGER
   amount_million  REAL     (amount is stored *in millions of USD*)
   currency        TEXT     (always "USD" for now)

3. regions  (UNRELATED TO THE ANSWER – adds noise)
   id          INTEGER PK
   name        TEXT UNIQUE   (e.g. "North America", "EMEA", ...)

4. obligation_region_map  (UNRELATED – just more noise)
   obligation_id  INTEGER FK -> obligation_schedules(id)
   region_id      INTEGER FK -> regions(id)

Only the first two tables are strictly needed for the computation.  The extra
"region" tables are here to enlarge the database and to serve as traps for an
LLM that naïvely explores the schema.

Deterministic synthetic data generation
=======================================
For every obligation *category* we generate rows for the fiscal years 2013 …
2020.  The amounts are produced using a simple deterministic formula so that
the DB is reproducible without relying on random seeds.

    amount(year) = base_amount * (1 + 0.05 * (year - 2015))

where `base_amount` is the *true* 2015 figure taken from the disclosure.  This
ensures that:
    • the 2015 data exactly match the original table (so the answer is intact)
    • numbers for other years look plausible but are irrelevant

Finally, the “TOT” (total) category is *computed* as the sum of the other
categories for each year – this introduces one more join-style hop that an
agent might need to discover.
"""

# ---------------------------------------------------------------------------
# Reference truth for 2015 (amounts in millions USD)
# ---------------------------------------------------------------------------
BASE_AMOUNTS_2015: Dict[str, float] = {
    "LTM": 742,   # maturities_of_long_term_debt
    "OFF": 2014,  # debt_obligations_with_right_of_offset
    "LEA": 142,   # lease_obligations
    "PUR": 3266,  # purchase_obligations   <-- the key figure of interest
}

CATEGORY_META: Dict[str, str] = {
    "LTM": "maturities_of_long_term_debt",
    "OFF": "debt_obligations_with_right_of_offset",
    "LEA": "lease_obligations",
    "PUR": "purchase_obligations",
    "TOT": "total",  # will be filled programmatically
}

YEARS: List[int] = list(range(2013, 2021))  # 2013 … 2020 inclusive

REGIONS: List[str] = [
    "North America",
    "Latin America",
    "EMEA",
    "APAC",
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def scaled_amount(base: float, year: int) -> float:
    """Deterministically scale `base` so that only the 2015 value stays intact."""
    return round(base * (1 + 0.05 * (year - 2015)), 2)  # two-digit precision


def build_database(db_path: str):
    # Delete the existing file for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE obligation_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE obligation_schedules (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_million  REAL NOT NULL,
            currency        TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (category_id) REFERENCES obligation_categories(id)
        );

        -- Extra noise tables -------------------------------------------------
        CREATE TABLE regions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE obligation_region_map (
            obligation_id INTEGER NOT NULL,
            region_id     INTEGER NOT NULL,
            PRIMARY KEY (obligation_id, region_id),
            FOREIGN KEY (obligation_id) REFERENCES obligation_schedules(id),
            FOREIGN KEY (region_id)     REFERENCES regions(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert categories (without TOT for now)
    # ---------------------------------------------------------------------
    for code, desc in CATEGORY_META.items():
        if code == "TOT":
            continue  # will insert later
        cur.execute(
            "INSERT INTO obligation_categories (code, description) VALUES (?, ?);",
            (code, desc),
        )

    # Helper map from code -> id after insertion ---------------------------
    cur.execute("SELECT code, id FROM obligation_categories;")
    code_to_id = {code: id_ for code, id_ in cur.fetchall()}

    # ---------------------------------------------------------------------
    # Insert obligation_schedules rows for each non-total category
    # ---------------------------------------------------------------------
    for year in YEARS:
        for code, base_amount in BASE_AMOUNTS_2015.items():
            amount = scaled_amount(base_amount, year)
            cur.execute(
                """
                INSERT INTO obligation_schedules
                    (category_id, year, amount_million)
                VALUES (?, ?, ?);
                """,
                (code_to_id[code], year, amount),
            )

    # ---------------------------------------------------------------------
    # Insert TOT category & amounts as computed sums
    # ---------------------------------------------------------------------
    # First create the category row
    cur.execute(
        "INSERT INTO obligation_categories (code, description) VALUES (?, ?);",
        ("TOT", CATEGORY_META["TOT"]),
    )
    tot_id = cur.lastrowid

    for year in YEARS:
        cur.execute(
            """
            SELECT SUM(amount_million)
            FROM obligation_schedules os
            WHERE os.year = ? AND os.category_id IN (
                SELECT id FROM obligation_categories WHERE code IN ('LTM','OFF','LEA','PUR')
            );
            """,
            (year,),
        )
        total_amount = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO obligation_schedules
                (category_id, year, amount_million)
            VALUES (?, ?, ?);
            """,
            (tot_id, year, total_amount),
        )

    # ---------------------------------------------------------------------
    # Populate *noise* tables with region mappings
    # ---------------------------------------------------------------------
    # Insert regions
    for region in REGIONS:
        cur.execute("INSERT INTO regions (name) VALUES (?);", (region,))

    # Map every obligation row randomly but deterministically (based on id)
    cur.execute("SELECT id FROM obligation_schedules;")
    obligation_ids = [row[0] for row in cur.fetchall()]
    cur.execute("SELECT id, name FROM regions;")
    region_rows = cur.fetchall()
    region_ids = [row[0] for row in region_rows]

    # Simple deterministic mapping: obligation_id % len(region_ids)
    for oid in obligation_ids:
        rid = region_ids[oid % len(region_ids)]
        cur.execute(
            "INSERT INTO obligation_region_map (obligation_id, region_id) VALUES (?, ?);",
            (oid, rid),
        )

    # ---------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance database with richer schema.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/replaced.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
