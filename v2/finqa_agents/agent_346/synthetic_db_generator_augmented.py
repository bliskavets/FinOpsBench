import argparse
import os
import sqlite3
from pathlib import Path

"""
This augmented generator introduces a more granular schema:

1. reserve_component – splits reserves by component (core, asbestos & environmental, run-off, other)
   and by type (gross / net).  Amounts are stored in *billions* of USD.

2. quarterly_net_losses – stores net losses & loss expenses incurred **per quarter**
   (amounts in *millions* of USD).

Extra, irrelevant data for other years/components are inserted to increase the search space
while keeping the answer for 2009 intact.
"""


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop tables if they already exist (idempotency)
    cur.execute("DROP TABLE IF EXISTS reserve_component")
    cur.execute("DROP TABLE IF EXISTS quarterly_net_losses")

    # Reserve components
    cur.execute(
        """
        CREATE TABLE reserve_component (
            year          INTEGER NOT NULL,
            reserve_type  TEXT    NOT NULL CHECK (reserve_type IN ('gross', 'net')),
            component     TEXT    NOT NULL, -- e.g. core, A&E, run-off, other
            amount_billion REAL   NOT NULL,
            PRIMARY KEY(year, reserve_type, component)
        )
        """
    )

    # Quarterly net losses
    cur.execute(
        """
        CREATE TABLE quarterly_net_losses (
            year            INTEGER NOT NULL,
            quarter         INTEGER NOT NULL CHECK (quarter >= 1 AND quarter <= 4),
            amount_million  REAL    NOT NULL,
            PRIMARY KEY(year, quarter)
        )
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def populate_reserve_components(cur: sqlite3.Cursor):
    """Insert reserve data broken into components for several years."""
    # year, reserve_type, component, amount_billion
    rows = [
        # ---- 2009 (figures that matter for the answer) ----
        (2009, 'gross', 'core',    30.0),
        (2009, 'gross', 'A&E',      3.0),
        (2009, 'gross', 'run-off',  4.0),
        (2009, 'gross', 'other',    0.8),  # total 37.8

        (2009, 'net',   'core',    20.0),
        (2009, 'net',   'A&E',      2.0),
        (2009, 'net',   'run-off',  2.5),
        (2009, 'net',   'other',    0.5),  # total 25.0

        # ---- 2008 (distractor data) ----
        (2008, 'gross', 'core',    28.0),
        (2008, 'gross', 'A&E',      6.0),
        (2008, 'gross', 'run-off',  2.5),
        (2008, 'gross', 'other',    0.676),

        (2008, 'net',   'core',    18.0),
        (2008, 'net',   'A&E',      3.5),
        (2008, 'net',   'run-off',  1.5),
        (2008, 'net',   'other',    0.592),

        # ---- 2010 (irrelevant future year) ----
        (2010, 'gross', 'core',    32.0),
        (2010, 'gross', 'A&E',      3.2),
        (2010, 'gross', 'run-off',  3.6),
        (2010, 'gross', 'other',    1.0),

        (2010, 'net',   'core',    21.5),
        (2010, 'net',   'A&E',      2.4),
        (2010, 'net',   'run-off',  2.6),
        (2010, 'net',   'other',    0.7),
    ]
    cur.executemany(
        "INSERT INTO reserve_component (year, reserve_type, component, amount_billion) VALUES (?,?,?,?)",
        rows,
    )


def populate_quarterly_losses(cur: sqlite3.Cursor):
    """Insert quarterly net losses for multiple years."""
    rows = []
    # 2009 – figures that matter (sum must be 7,422)
    losses_2009 = [1800, 1900, 1850, 1872]  # Q1-Q4
    rows.extend([(2009, q, amt) for q, amt in enumerate(losses_2009, start=1)])

    # 2008 – distractor
    losses_2008 = [1900, 1800, 2000, 1903]
    rows.extend([(2008, q, amt) for q, amt in enumerate(losses_2008, start=1)])

    # 2010 – distractor
    losses_2010 = [2100, 2200, 2050, 2150]
    rows.extend([(2010, q, amt) for q, amt in enumerate(losses_2010, start=1)])

    cur.executemany(
        "INSERT INTO quarterly_net_losses (year, quarter, amount_million) VALUES (?,?,?)",
        rows,
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    populate_reserve_components(cur)
    populate_quarterly_losses(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created/overwritten",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(os.path.dirname(args.output) or ".").mkdir(parents=True, exist_ok=True)

    # Remove old db if present
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
