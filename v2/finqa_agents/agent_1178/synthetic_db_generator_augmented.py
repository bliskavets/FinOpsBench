import argparse
import os
import sqlite3
from datetime import datetime

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This generator builds a richer SQLite schema than the minimal version used in the
initial steps.  The extra complexity is meant to make tool-based reasoning
harder for an automated agent without changing the ground-truth facts required
for the task.

Schema
======
1. companies
   * id   INTEGER  PK
   * name TEXT     UNIQUE

2. obligation_snapshots
   * id                 INTEGER  PK
   * company_id         INTEGER  FK → companies(id)
   * fiscal_year        INTEGER  -- convenience redundancy (derived from snapshot_date)
   * snapshot_date      TEXT     -- ISO date string, e.g. "2003-12-31"
   * obligation_millions INTEGER  -- total obligation as of the snapshot date

3. obligation_components  (added solely for realism / noise)
   * id               INTEGER PK
   * snapshot_id      INTEGER FK → obligation_snapshots(id)
   * component_type   TEXT        -- e.g. "base", "accretion", "revision"
   * amount_millions  INTEGER

Only a subset of these tables/columns will be used by the agent tools, but the
presence of extra entities, years and companies should lengthen the reasoning
path and increase the chance of distraction.
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _reset_db(path: str):
    """Delete a pre-existing DB so that reruns start from a clean slate."""
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        BEGIN;
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE obligation_snapshots (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id         INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            snapshot_date      TEXT    NOT NULL,
            obligation_millions INTEGER NOT NULL,
            FOREIGN KEY (company_id)  REFERENCES companies(id)
        );

        CREATE TABLE obligation_components (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id     INTEGER NOT NULL,
            component_type  TEXT    NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES obligation_snapshots(id)
        );
        COMMIT;
        """
    )


def _insert_companies(cur: sqlite3.Cursor):
    companies = [
        ("Marathon",),
        ("ExxonMobil",),
        ("Shell",),
    ]
    cur.executemany("INSERT INTO companies (name) VALUES (?);", companies)


def _get_company_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company {name} not found right after insertion – logic error.")
    return row[0]


def _insert_obligation_data(cur: sqlite3.Cursor):
    """Populate realistic but synthetic obligation data for three companies."""
    # ---- Marathon (task-relevant company) ----
    marathon_id = _get_company_id(cur, "Marathon")
    marathon_snapshots = [
        #  (date, total)
        ("2001-12-31", 310),
        ("2002-12-31", 339),  # target
        ("2003-12-31", 390),  # target
        ("2004-12-31", 405),
    ]
    _bulk_insert_snapshots_with_components(cur, marathon_id, marathon_snapshots)

    # ---- ExxonMobil (noise) ----
    exxon_id = _get_company_id(cur, "ExxonMobil")
    exxon_snapshots = [
        ("2002-12-31", 250),
        ("2003-12-31", 265),
        ("2004-12-31", 280),
    ]
    _bulk_insert_snapshots_with_components(cur, exxon_id, exxon_snapshots)

    # ---- Shell (noise) ----
    shell_id = _get_company_id(cur, "Shell")
    shell_snapshots = [
        ("2002-12-31", 400),
        ("2003-12-31", 395),
        ("2004-12-31", 410),
    ]
    _bulk_insert_snapshots_with_components(cur, shell_id, shell_snapshots)


def _bulk_insert_snapshots_with_components(cur: sqlite3.Cursor, company_id: int, snapshots: list):
    """Insert snapshots plus synthetic component breakdowns."""
    for iso_date, total in snapshots:
        fiscal_year = datetime.strptime(iso_date, "%Y-%m-%d").year
        cur.execute(
            """
            INSERT INTO obligation_snapshots (company_id, fiscal_year, snapshot_date, obligation_millions)
            VALUES (?, ?, ?, ?);
            """,
            (company_id, fiscal_year, iso_date, total),
        )
        snapshot_id = cur.lastrowid

        # Invent a component breakdown that sums to `total` to create additional noise.
        # Strategy: create 3 components with arbitrary proportions.
        base       = int(total * 0.75)
        accretion  = int(total * 0.05)
        revision   = total - base - accretion  # make sure they add up exactly
        components = [
            (snapshot_id, "base", base),
            (snapshot_id, "accretion", accretion),
            (snapshot_id, "revision", revision),
        ]
        cur.executemany(
            """
            INSERT INTO obligation_components (snapshot_id, component_type, amount_millions)
            VALUES (?, ?, ?);
            """,
            components,
        )


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    _reset_db(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_companies(cur)
    _insert_obligation_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()