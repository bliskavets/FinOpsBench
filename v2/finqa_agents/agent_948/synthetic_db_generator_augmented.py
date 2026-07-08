import argparse
import sqlite3
import re
from typing import List

"""
Corrected synthetic_db_generator_augmented.py
===========================================
The previous version crashed when it was executed **after** the *minimal* DB
had already been created.  The reason: the table `net_revenues` coming from the
minimal generator has a different schema (no `category_id` column).  When the
augmented generator attempted to `INSERT` rows that referenced `category_id`,
SQLite raised an `OperationalError`.

Fix implemented in this version
-------------------------------
1. **Idempotent schema reset** –‐ Before creating the augmented schema we DROP
   any pre-existing tables that may have been created by the minimal generator
   (or by an earlier run of the augmented one with an outdated schema).  This
   guarantees the schema is exactly what we expect.
2. The remainder of the logic (parsing the markdown table, splitting across
   regions, inserting distractor data, …) is unchanged.

With these changes the script can safely be executed regardless of whether a
file named ``synthetic_finance.db`` already exists.
"""

# ---------------------------------------------------------------------------
# CONSTANTS & INPUT DATA
# ---------------------------------------------------------------------------
TABLE_TEXT = """
|in millions|year ended december 2012|year ended december 2011|year ended december 2010|
|-|-|-|-|
|icbc|$ 408|$ -517 ( 517 )|$ 747|
|equity securities ( excluding icbc )|2392|1120|2692|
|debt securities and loans|1850|96|2597|
|other|1241|1443|1505|
|total net revenues|5891|2142|7541|
|operating expenses|2666|2673|3361|
|pre-tax earnings/ ( loss )|$ 3225|$ -531 ( 531 )|$ 4180|
"""

CATEGORY_CANONICAL = {
    "icbc": "icbc",
    "equity securities ( excluding icbc )": "equity_securities_excl_icbc",
    "debt securities and loans": "debt_securities_and_loans",
    "other": "other",
    "total net revenues": "total_net_revenues",
}

YEARS_BY_COL = {1: 2012, 2: 2011, 3: 2010}
REGIONS = ["Americas", "EMEA", "APAC"]
REGION_SPLIT = [0.4, 0.35, 0.25]  # must sum to 1.0

# --- Distractor categories --------------------------------------------------
DISTRACTOR_CATEGORIES = {
    "fx_trading": {2013: 1800, 2012: 1650, 2011: 1720},
    "commodities": {2013: 950, 2012: 890, 2011: 910},
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _clean_numeric(cell: str) -> float:
    """Convert a table cell (possibly containing $, commas, parentheses) to float."""
    cell = cell.strip()
    if cell == "":
        return 0.0

    negative = "(" in cell and ")" in cell
    cleaned = re.sub(r"[\$,]", "", cell).replace("(", "").replace(")", "").strip()
    if cleaned.startswith("-"):
        negative = True
        cleaned = cleaned.lstrip("-").strip()

    cleaned = cleaned.split()[0]  # discard comments like "517"
    try:
        val = float(cleaned)
    except ValueError:
        val = 0.0
    return -val if negative else val


def parse_markdown_table(table_text: str) -> List[List[str]]:
    """Return a list-of-rows representation of the markdown table."""
    lines = [l.strip() for l in table_text.strip().split("\n") if l.strip()]
    data_lines = lines[2:]  # skip header & separator
    rows = []
    for line in data_lines:
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        rows.append(cells)
    return rows


def split_into_regions(amount: float) -> List[float]:
    """Split *amount* deterministically into region buckets, rounding safely."""
    portions = [round(amount * p, 3) for p in REGION_SPLIT]
    drift = amount - sum(portions)
    portions[0] += drift  # fix rounding drift in first region
    return portions

# ---------------------------------------------------------------------------
# DB-construction routines
# ---------------------------------------------------------------------------

def reset_schema(conn: sqlite3.Connection):
    """DROP any existing tables that clash with the augmented schema."""
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS net_revenues;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS segments;
        PRAGMA foreign_keys = ON;
        """
    )
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE segments(
            segment      TEXT PRIMARY KEY,
            description  TEXT
        );

        CREATE TABLE categories(
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_name        TEXT NOT NULL,
            canonical_name  TEXT NOT NULL UNIQUE,
            segment         TEXT NOT NULL,
            FOREIGN KEY(segment) REFERENCES segments(segment)
        );

        CREATE TABLE net_revenues(
            category_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            region          TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY(category_id, year, region),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1️⃣  Insert segment
    cur.execute(
        "INSERT OR IGNORE INTO segments(segment, description) VALUES (?,?);",
        ("investing_lending", "Investing & Lending business segment – synthetic data set."),
    )

    # 2️⃣  Categories from markdown
    rows = parse_markdown_table(TABLE_TEXT)
    for r in rows:
        raw = r[0].lower()
        if raw not in CATEGORY_CANONICAL:
            continue
        canonical = CATEGORY_CANONICAL[raw]
        cur.execute(
            "INSERT OR IGNORE INTO categories(raw_name, canonical_name, segment) VALUES (?,?,?);",
            (raw, canonical, "investing_lending"),
        )

    # 3️⃣  Distractor categories
    for canonical in DISTRACTOR_CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO categories(raw_name, canonical_name, segment) VALUES (?,?,?);",
            (canonical, canonical, "investing_lending"),
        )

    # 4️⃣  Build mapping canonical -> id
    cur.execute("SELECT id, canonical_name FROM categories;")
    id_by_canonical = {name: cid for cid, name in cur.fetchall()}

    # 5️⃣  Net-revenue facts (real categories)
    for r in rows:
        raw = r[0].lower()
        if raw not in CATEGORY_CANONICAL:
            continue
        canonical = CATEGORY_CANONICAL[raw]
        cat_id = id_by_canonical[canonical]
        for col_idx, year in YEARS_BY_COL.items():
            global_amt = _clean_numeric(r[col_idx])
            for region, amt in zip(REGIONS, split_into_regions(global_amt)):
                cur.execute(
                    "INSERT INTO net_revenues(category_id, year, region, amount_millions) VALUES (?,?,?,?);",
                    (cat_id, year, region, amt),
                )

    # 6️⃣  Distractor facts
    for canonical, year_map in DISTRACTOR_CATEGORIES.items():
        cat_id = id_by_canonical[canonical]
        for year, global_amt in year_map.items():
            for region, amt in zip(REGIONS, split_into_regions(global_amt)):
                cur.execute(
                    "INSERT INTO net_revenues(category_id, year, region, amount_millions) VALUES (?,?,?,?);",
                    (cat_id, year, region, amt),
                )

    conn.commit()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        reset_schema(conn)
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
