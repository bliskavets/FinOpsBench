import argparse
import sqlite3
from random import randint, uniform

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer / harder SQLite database that still contains all
information required to answer:

    "What percentage of total long-term assets under supervision are
     comprised of fixed income in 2016?"

Design goals for the *augmented* DB:
1.  Split information across multiple related tables instead of the single
    flat table used in the minimal version.
2.  Remove any pre-computed "total long-term" value.  An agent must now
    compute that total by summing the individual long-term asset classes.
3.  Add additional years, asset classes and categories to introduce
    irrelevant / potentially distracting data.

Schema (ER-style quick reference)
---------------------------------
asset_class
    id              INTEGER  PK
    name            TEXT     e.g. "Fixed Income"
    category        TEXT     e.g. "long_term", "liquidity", "other"

assets_under_supervision (AUS amounts)
    id              INTEGER  PK
    asset_class_id  INTEGER  FK -> asset_class.id
    year            INTEGER
    amount_billion  REAL     numeric value in billions

All numeric values for the *relevant* rows exactly match the numbers that
appear in the original 10-K excerpt.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table holding canonical list of asset classes
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_class (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL CHECK (
                category IN ('long_term', 'liquidity', 'other')
            )
        );
        """
    )

    # Table holding AUS amounts (at year granularity)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aus_amount (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_class_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_billion REAL NOT NULL,
            FOREIGN KEY (asset_class_id) REFERENCES asset_class(id)
        );
        """
    )

    conn.commit()


def populate_lookup_table(conn: sqlite3.Connection):
    """Insert the canonical list of asset classes and their categories."""

    asset_classes = [
        ("Alternative Investments", "long_term"),
        ("Equity", "long_term"),
        ("Fixed Income", "long_term"),
        # Non-long-term (distractors)
        ("Liquidity Products", "liquidity"),
        ("Money Market Funds", "liquidity"),
        ("Commodities", "other"),
        ("Real Estate", "other"),
    ]

    conn.executemany(
        "INSERT OR IGNORE INTO asset_class (name, category) VALUES (?, ?);",
        asset_classes,
    )
    conn.commit()


def _get_asset_class_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute(
        "SELECT id FROM asset_class WHERE name = ?;",
        (name,),
    )
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Asset class '{name}' not found in lookup table")
    return row[0]


def populate_aus_amounts(conn: sqlite3.Connection):
    """
    Populate AUS data for multiple years.  The *critical* rows for the
    problem statement are:
        2016 | Fixed Income            | 578
        2016 | Equity                  | 256
        2016 | Alternative Investments | 149
    The sum 578+256+149 = 983 is the total long-term AUS needed to compute
    the desired percentage (≈ 59%).

    We also generate a lot of irrelevant rows (different years / categories)
    to increase the search space.
    """

    # Hard-coded correct rows for 2016 _________________________________
    key_data = [
        ("Fixed Income", 2016, 578.0),
        ("Equity", 2016, 256.0),
        ("Alternative Investments", 2016, 149.0),
    ]

    # Additional *plausible* 2016 rows (distractors)
    distractors_2016 = [
        ("Liquidity Products", 2016, 326.0),
        ("Money Market Funds", 2016, 180.0),
        ("Commodities", 2016, 40.0),
    ]

    # Generate synthetic rows for other years (2014-2020)  ____________
    other_year_rows = []
    for year in range(2014, 2021):
        for name in [
            "Fixed Income",
            "Equity",
            "Alternative Investments",
            "Liquidity Products",
            "Money Market Funds",
            "Commodities",
            "Real Estate",
        ]:
            # Skip the real 2016 rows – already entered in key_data / distractors.
            if year == 2016:
                continue
            # Produce some random(ish) yet reasonable figures to enlarge table
            base = {
                "Fixed Income": 450,
                "Equity": 200,
                "Alternative Investments": 120,
                "Liquidity Products": 250,
                "Money Market Funds": 150,
                "Commodities": 30,
                "Real Estate": 90,
            }[name]
            # Simple random variation
            amount = round(base * uniform(0.8, 1.3), 1)
            other_year_rows.append((name, year, amount))

    all_rows = key_data + distractors_2016 + other_year_rows

    # Transform into (asset_class_id, year, amount) tuples
    transformed_rows = []
    for name, year, amt in all_rows:
        ac_id = _get_asset_class_id(conn, name)
        transformed_rows.append((ac_id, year, amt))

    conn.executemany(
        "INSERT INTO aus_amount (asset_class_id, year, amount_billion) VALUES (?, ?, ?);",
        transformed_rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with richer schema.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite database file path.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_lookup_table(conn)
        populate_aus_amounts(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
