import argparse
import sqlite3
from typing import Dict, Tuple

# -----------------------------------------------------------------------------
# Synthetic Finance Database (AUGMENTED VERSION)
# -----------------------------------------------------------------------------
# This script builds a more sophisticated sqlite database than the one created
# in the basic environment.  The data are still wholly synthetic, but they are
# organised in multiple related tables and include additional – mostly
# distracting – information.  The essential facts required to answer the target
# question are preserved, yet they are now reachable only through a slightly
# longer reasoning chain.
# -----------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Data definition helpers
# -----------------------------------------------------------------------------

PARENT_SEGMENTS_2016: Dict[str, float] = {
    "north america": 408_424,
    "emea": 11_420,
    # The aggregate Asia-Pacific value is intentionally omitted.  It must be
    # reconstructed from its child business-unit rows below.
    "latin america": -33_891,
    "connected fitness": -36_820,
}

# Asia-Pacific is broken into three business units.  Their values sum to 68,338.
APAC_CHILD_SEGMENTS_2016: Dict[str, float] = {
    "asia-pacific apparel": 27_500,
    "asia-pacific footwear": 32_000,
    "asia-pacific equipment": 8_838,
}

# Decoy segments which do NOT participate in the official total (their net
# effect on the company result is zero and therefore harmless).
DECOY_SEGMENTS_2016: Dict[str, float] = {
    "corporate (hq)": -1_000,
    "innovation lab": 1_000,
}

TOTAL_COMPANY_2016 = 417_471  # Verified to equal the real total.

# Exchange-rate table content (for added complexity, but not required for the
# final answer because all operating-income rows are stored in USD).
EXCHANGE_RATES: Tuple[Tuple[int, str, float], ...] = (
    (2016, "USD", 1.0),
    (2016, "EUR", 1.11),
    (2016, "BRL", 0.31),
)

# -----------------------------------------------------------------------------
# Schema DDL
# -----------------------------------------------------------------------------
SCHEMA_DDL = {
    "segments": """
        CREATE TABLE segments (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    NOT NULL UNIQUE,
            parent_id    INTEGER REFERENCES segments(segment_id)
        )""",
    "operating_income": """
        CREATE TABLE operating_income (
            op_id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id                 INTEGER NOT NULL REFERENCES segments(segment_id),
            year                       INTEGER NOT NULL,
            currency                   TEXT    NOT NULL,
            operating_income_thousands REAL    NOT NULL
        )""",
    "exchange_rates": """
        CREATE TABLE exchange_rates (
            year      INTEGER NOT NULL,
            currency  TEXT    NOT NULL,
            usd_rate  REAL    NOT NULL,
            PRIMARY KEY (year, currency)
        )""",
}


# -----------------------------------------------------------------------------
# Build helpers
# -----------------------------------------------------------------------------

def insert_segment(cur: sqlite3.Cursor, name: str, parent_name: str = None) -> int:
    """Insert a segment and return its auto-generated ID.  Caches look-ups."""
    # Check cache first.
    cur.execute("SELECT segment_id FROM segments WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]

    parent_id = None
    if parent_name:
        parent_id = insert_segment(cur, parent_name)

    cur.execute(
        "INSERT INTO segments (name, parent_id) VALUES (?, ?)", (name, parent_id)
    )
    return cur.lastrowid


def populate_operating_income(cur: sqlite3.Cursor):
    """Populate 2016 operating-income rows for all parent/child/decoy segments."""

    # 1. Parent segments (except Asia-Pacific aggregate)
    for seg_name, val in PARENT_SEGMENTS_2016.items():
        seg_id = insert_segment(cur, seg_name)
        cur.execute(
            """
            INSERT INTO operating_income (segment_id, year, currency, operating_income_thousands)
            VALUES (?,?,?,?)
            """,
            (seg_id, 2016, "USD", val),
        )

    # 2. Asia-Pacific sub-segments
    parent_apac_id = insert_segment(cur, "asia-pacific")  # Ensure parent exists (no income row yet).
    for seg_name, val in APAC_CHILD_SEGMENTS_2016.items():
        seg_id = insert_segment(cur, seg_name, parent_name="asia-pacific")
        cur.execute(
            "INSERT INTO operating_income (segment_id, year, currency, operating_income_thousands) VALUES (?,?,?,?)",
            (seg_id, 2016, "USD", val),
        )

    # 3. Decoy segments (cancel each other out).
    for seg_name, val in DECOY_SEGMENTS_2016.items():
        seg_id = insert_segment(cur, seg_name)
        cur.execute(
            "INSERT INTO operating_income (segment_id, year, currency, operating_income_thousands) VALUES (?,?,?,?)",
            (seg_id, 2016, "USD", val),
        )

    # 4. Total company roll-up row (single segment named 'total company').
    total_id = insert_segment(cur, "total company")
    cur.execute(
        "INSERT INTO operating_income (segment_id, year, currency, operating_income_thousands) VALUES (?,?,?,?)",
        (total_id, 2016, "USD", TOTAL_COMPANY_2016),
    )


def populate_exchange_rates(cur: sqlite3.Cursor):
    cur.executemany(
        "INSERT INTO exchange_rates (year, currency, usd_rate) VALUES (?,?,?)",
        EXCHANGE_RATES,
    )


# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables – allows repeatable runs.
    for table in SCHEMA_DDL.keys():
        cur.execute(f"DROP TABLE IF EXISTS {table}")

    # Recreate schema.
    for ddl in SCHEMA_DDL.values():
        cur.execute(ddl)

    # Populate core data.
    populate_operating_income(cur)
    populate_exchange_rates(cur)

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI helper
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
