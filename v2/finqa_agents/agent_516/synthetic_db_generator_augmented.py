import argparse
import sqlite3
from pathlib import Path
from datetime import date, timedelta
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds a notably richer SQLite schema than the
minimal one created in **synthetic_db_generator.py**.  The objective is to add
irrelevant-but-plausible financial data and split key pieces of information
across multiple tables so that obtaining the correct answer requires extra
logical hops.

Schema (overview)
=================
1. instrument_types
       id           INTEGER  PK
       type_name    TEXT     UNIQUE      -- e.g. "Letter of Credit", "Revolver"

2. facilities
       id           INTEGER  PK
       name         TEXT     UNIQUE      -- canonical facility name
       type_id      INTEGER  FK -> instrument_types(id)
       is_active    INTEGER  0/1 (for noise)

3. facility_limits
       id           INTEGER  PK
       facility_id  INTEGER  FK -> facilities(id)
       metric       TEXT                 -- "credit_limit" | "usage"
       amount       REAL                 -- in millions USD
       as_of_date   TEXT ISO date        -- allow multiple records per metric

4. facility_expiries
       facility_id  INTEGER  PK, FK -> facilities(id)
       expiry_date  TEXT                -- free-form as in the narrative

5. facility_aliases      (noise helper; not used by gold solution)
       id           INTEGER  PK
       facility_id  INTEGER  FK -> facilities(id)
       alias        TEXT UNIQUE

6. covenant_snapshots    (pure distraction)
       id           INTEGER  PK
       snapshot_date TEXT   ISO date
       net_worth     REAL   -- billions USD
       debt_to_cap   REAL   -- ratio

Only **facilities 1-4** below are relevant to the answer; two more facilities
and extra covenant rows are injected to mislead shallow agents.

Relevant Facilities (with credit limits in millions USD)
-------------------------------------------------------
1. Syndicated Letter of Credit Facility        → 1000  (usage 574)
2. Revolving Credit/LOC Facility              →  500  (usage 370)
3. Bilateral Letter of Credit Facility        →  500  (usage 500)
4. Funds at Lloyds Capital Facilities         →  400  (usage 340)

Noise Facilities (completely irrelevant)
---------------------------------------
5. Legacy Term Loan Facility                  →  750  (usage 750)
6. Bridge Financing Facility                  →  300  (usage 120)

Implementation details
======================
* All monetary amounts are stored in **facility_limits**; each facility therefore
  has **two rows** (credit_limit, usage), forcing an additional filtering step
  when agents extract the numbers.
* The grand total that matters (2400) is *not* materialised; it must be derived
  by summing the credit_limit metric across all active facilities that match
  the four canonical names.
* Noise rows for previous-year limits are inserted to tempt wrong aggregation.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        PRAGMA foreign_keys = ON;
        """
    )

    cur.execute(
        """
        CREATE TABLE instrument_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            type_id INTEGER NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(type_id) REFERENCES instrument_types(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facility_limits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            metric TEXT NOT NULL,          -- 'credit_limit' or 'usage'
            amount REAL NOT NULL,          -- in millions USD
            as_of_date TEXT NOT NULL,      -- ISO date
            FOREIGN KEY(facility_id) REFERENCES facilities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facility_expiries (
            facility_id INTEGER PRIMARY KEY,
            expiry_date TEXT NOT NULL,
            FOREIGN KEY(facility_id) REFERENCES facilities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facility_aliases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            alias TEXT NOT NULL UNIQUE,
            FOREIGN KEY(facility_id) REFERENCES facilities(id)
        );
        """
    )

    # Pure distraction – covenant snapshots
    cur.execute(
        """
        CREATE TABLE covenant_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_date TEXT NOT NULL,
            net_worth REAL NOT NULL,       -- billions USD
            debt_to_cap REAL NOT NULL      -- ratio
        );
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    instrument_types = [
        ("Letter of Credit",),
        ("Revolver",),
        ("Term Loan",),
        ("Bridge Financing",),
    ]
    cur.executemany("INSERT INTO instrument_types (type_name) VALUES (?);", instrument_types)

    conn.commit()


def _get_type_id(conn: sqlite3.Connection, type_name: str) -> int:
    cur = conn.execute("SELECT id FROM instrument_types WHERE type_name = ?;", (type_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown instrument type: {type_name}")
    return row[0]


def populate_core_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Insert facilities (canonical names)
    # ------------------------------------------------------------------
    facilities_info = [
        ("Syndicated Letter of Credit Facility", "Letter of Credit", 1),
        ("Revolving Credit/LOC Facility", "Revolver", 1),
        ("Bilateral Letter of Credit Facility", "Letter of Credit", 1),
        ("Funds at Lloyds Capital Facilities", "Letter of Credit", 1),
        # noise facilities
        ("Legacy Term Loan Facility", "Term Loan", 0),   # mark as inactive
        ("Bridge Financing Facility", "Bridge Financing", 0),
    ]

    records = []
    for name, type_name, is_active in facilities_info:
        type_id = _get_type_id(conn, type_name)
        records.append((name, type_id, is_active))

    cur.executemany(
        "INSERT INTO facilities (name, type_id, is_active) VALUES (?, ?, ?);",
        records,
    )

    # Fetch generated ids for later use
    cur.execute("SELECT id, name FROM facilities;")
    id_lookup = {name: fid for fid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2. facility_expiries
    # ------------------------------------------------------------------
    expiries = [
        ("Syndicated Letter of Credit Facility", "Nov. 2012"),
        ("Revolving Credit/LOC Facility", "Nov. 2012"),
        ("Bilateral Letter of Credit Facility", "Sept. 2014"),
        ("Funds at Lloyds Capital Facilities", "Dec. 2015"),
        ("Legacy Term Loan Facility", "Jan. 2013"),
        ("Bridge Financing Facility", "Mar. 2014"),
    ]
    cur.executemany(
        "INSERT INTO facility_expiries (facility_id, expiry_date) VALUES (?, ?);",
        [(id_lookup[name], exp) for name, exp in expiries],
    )

    # ------------------------------------------------------------------
    # 3. facility_limits (two metrics per facility)
    #     plus earlier-year rows for distraction
    # ------------------------------------------------------------------
    today = date(2011, 12, 31)

    limits_2011 = {
        "Syndicated Letter of Credit Facility": (1000, 574),
        "Revolving Credit/LOC Facility": (500, 370),
        "Bilateral Letter of Credit Facility": (500, 500),
        "Funds at Lloyds Capital Facilities": (400, 340),
        "Legacy Term Loan Facility": (750, 750),
        "Bridge Financing Facility": (300, 120),
    }

    rows_limits = []
    for fac_name, (limit_amt, usage_amt) in limits_2011.items():
        fid = id_lookup[fac_name]
        rows_limits.append((fid, "credit_limit", limit_amt, today.isoformat()))
        rows_limits.append((fid, "usage", usage_amt, today.isoformat()))

        # Add an older snapshot one year prior (noise) with slightly different amounts
        older_date = today - timedelta(days=365)
        drift = random.uniform(-50, 50)
        rows_limits.append((fid, "credit_limit", max(limit_amt + drift, 0.0), older_date.isoformat()))

    cur.executemany(
        """
        INSERT INTO facility_limits (facility_id, metric, amount, as_of_date)
        VALUES (?, ?, ?, ?);
        """,
        rows_limits,
    )

    # ------------------------------------------------------------------
    # 4. facility_aliases (helpful but mostly distraction)
    # ------------------------------------------------------------------
    alias_rows = [
        ("Syndicated Letter of Credit Facility", ["Syndicated LOC", "SLOC"]),
        ("Revolving Credit/LOC Facility", ["Revolver/LOC", "RLOC"]),
        ("Bilateral Letter of Credit Facility", ["Bilateral LOC"]),
        ("Funds at Lloyds Capital Facilities", ["FAL Facilities"]),
    ]
    flat_aliases = []
    for fac_name, aliases in alias_rows:
        for alias in aliases:
            flat_aliases.append((id_lookup[fac_name], alias))

    cur.executemany(
        "INSERT INTO facility_aliases (facility_id, alias) VALUES (?, ?);",
        flat_aliases,
    )

    # ------------------------------------------------------------------
    # 5. covenant_snapshots (noise only)
    # ------------------------------------------------------------------
    snapshots = []
    for i in range(4):  # quarterly snapshots
        snap_date = today - timedelta(days=90 * i)
        net_worth = 21.6 + random.uniform(-1.0, 1.0)  # billions USD
        debt_to_cap = 0.167 + random.uniform(-0.02, 0.02)
        snapshots.append((snap_date.isoformat(), round(net_worth, 2), round(debt_to_cap, 3)))

    cur.executemany(
        "INSERT INTO covenant_snapshots (snapshot_date, net_worth, debt_to_cap) VALUES (?, ?, ?);",
        snapshots,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # start from a clean slate
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_core_data(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with extra noise and richer schema."
    )
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path.")
    args = parser.parse_args()

    build_augmented_database(Path(args.output))


if __name__ == "__main__":
    main()
