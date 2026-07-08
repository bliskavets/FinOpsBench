import argparse
import sqlite3
import os
from typing import List, Dict

"""
Augmented synthetic database generator for the Welltower portfolio example.
--------------------------------------------------------------------------
Compared with the simple generator, the augmented version introduces a
slightly more realistic relational schema and additional historical years to
increase the search space.

Schema:
    property_type
        id   INTEGER PRIMARY KEY AUTOINCREMENT
        name TEXT UNIQUE NOT NULL        -- e.g. "triple-net"

    property_portfolio_stats
        id                  INTEGER PRIMARY KEY AUTOINCREMENT
        property_type_id    INTEGER NOT NULL
        fiscal_year         INTEGER NOT NULL              -- e.g. 2016
        num_properties      INTEGER NOT NULL             -- count
        net_operating_income REAL NOT NULL               -- dollars in thousands
        percentage_noi      REAL NOT NULL                -- share of NOI in % (within the year)
        FOREIGN KEY (property_type_id) REFERENCES property_type(id)

Key design choices to make the environment harder:
    1.  The aggregate totals **are not** stored explicitly.  Any agent that
        needs the overall portfolio size for a given year must SUM across all
        individual property-type rows.

    2.  Data for four different fiscal years (2014-2017) are stored.  Only the
        2016 figures are relevant to the question, so the agent must discover
        the correct year.

    3.  Additional distractor rows can easily be added later without breaking
        the canonical solution path.
"""

# ---------------------------------------------------------------------------
# Synthetic data definitions                                                  
# ---------------------------------------------------------------------------

PROPERTY_TYPES: List[str] = [
    "triple-net",
    "seniors housing operating",
    "outpatient medical",
]

# The numeric values are crafted so that 2016 reproduces the numbers that
# appear in the original 10-K excerpt (631 & 1 313) while the other fiscal
# years contain plausible but irrelevant figures.
PORTFOLIO_STATS: List[Dict] = [
    # fiscal_year, property_type, num_properties, net_op_income ($k), pct_noi
    # 2014 ------------------------------------------------------------------
    (2014, "triple-net",                 600, 1_150_000, 51.0),
    (2014, "seniors housing operating", 400,   750_000, 33.3),
    (2014, "outpatient medical",        250,   350_000, 15.7),
    # 2015 ------------------------------------------------------------------
    (2015, "triple-net",                 620, 1_180_000, 50.7),
    (2015, "seniors housing operating", 410,   780_000, 33.5),
    (2015, "outpatient medical",        255,   360_000, 15.8),
    # 2016 (THE TARGET YEAR) -----------------------------------------------
    (2016, "triple-net",                 631, 1_208_860, 50.3),
    (2016, "seniors housing operating", 420,   814_114, 33.9),
    (2016, "outpatient medical",        262,   380_264, 15.8),
    # 2017 ------------------------------------------------------------------
    (2017, "triple-net",                 640, 1_230_000, 50.1),
    (2017, "seniors housing operating", 430,   845_000, 34.4),
    (2017, "outpatient medical",        270,   380_500, 15.5),
]

# ---------------------------------------------------------------------------
# Helper functions                                                            
# ---------------------------------------------------------------------------

def _initialise_schema(cur: sqlite3.Cursor) -> None:
    """Create the database schema from scratch (idempotent)."""
    cur.execute("DROP TABLE IF EXISTS property_portfolio_stats")
    cur.execute("DROP TABLE IF EXISTS property_type")

    cur.execute(
        """
        CREATE TABLE property_type (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE property_portfolio_stats (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            property_type_id   INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            num_properties     INTEGER NOT NULL,
            net_operating_income REAL NOT NULL,
            percentage_noi     REAL NOT NULL,
            FOREIGN KEY (property_type_id) REFERENCES property_type(id)
        )
        """
    )


def _populate_data(cur: sqlite3.Cursor) -> None:
    """Insert synthetic rows into both tables."""
    # Insert property types first and remember the generated IDs.
    type_id_map: Dict[str, int] = {}
    for p_type in PROPERTY_TYPES:
        cur.execute("INSERT INTO property_type (name) VALUES (?)", (p_type,))
        type_id_map[p_type] = cur.lastrowid

    # Insert yearly statistics referencing the FK IDs.
    for (year, p_type, num_props, noi, pct_noi) in PORTFOLIO_STATS:
        cur.execute(
            """
            INSERT INTO property_portfolio_stats (
                property_type_id, fiscal_year, num_properties,
                net_operating_income, percentage_noi
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                type_id_map[p_type],
                year,
                num_props,
                noi,
                pct_noi,
            ),
        )


def create_database(db_path: str) -> None:
    """Create the augmented SQLite database at *db_path*."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _initialise_schema(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point                                                             
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – small helper for manual runs
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented database created at {args.output}")


if __name__ == "__main__":
    main()
