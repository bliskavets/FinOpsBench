import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Augmented version of the synthetic finance DB generator.  The first attempt
had a bug in the helper that creates / looks-up surrogate keys: the primary
key column for the *companies* table was inferred as `companie_id` (note the
missing "s").  This revision fixes the helper so that it always uses the
correct primary-key column names.

The remainder of the file is unchanged with respect to the previously posted
specification: we still create a richer schema than strictly required and
populate it with distractor data so that the agent has to reason across
multiple hops.
"""

###############################################################################
# Schema creation helpers                                                     #
###############################################################################

def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS regions (
            region_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reserve_types (
            reserve_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reserve_stats (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            region_id       INTEGER NOT NULL,
            reserve_type_id INTEGER NOT NULL,
            amount_mmboe    INTEGER NOT NULL,
            FOREIGN KEY (company_id)      REFERENCES companies(company_id),
            FOREIGN KEY (region_id)       REFERENCES regions(region_id),
            FOREIGN KEY (reserve_type_id) REFERENCES reserve_types(reserve_type_id)
        );
        """
    )
    conn.commit()


###############################################################################
# Convenience: look-up or insert (and then look-up) surrogate keys            #
###############################################################################

_PK_COLUMN = {
    "companies": "company_id",
    "regions": "region_id",
    "reserve_types": "reserve_type_id",
}

def _get_or_create(cur: sqlite3.Cursor, table: str, value: str) -> int:
    """Return the primary-key ID in *table* whose *name* equals *value*.
    If the row does not yet exist it is inserted first.
    """
    if table not in _PK_COLUMN:
        raise ValueError(f"Unsupported lookup table: {table!r}")

    pk_col = _PK_COLUMN[table]
    cur.execute(f"SELECT {pk_col} FROM {table} WHERE name = ?", (value,))
    row = cur.fetchone()
    if row:
        return int(row[0])

    # Insert and return lastrowid.
    cur.execute(f"INSERT INTO {table} (name) VALUES (?)", (value,))
    return int(cur.lastrowid)


###############################################################################
# Data population                                                             #
###############################################################################

def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # --- Core data that is required to answer the question -----------------
    devon_id   = _get_or_create(cur, "companies", "Devon Energy")
    us_id      = _get_or_create(cur, "regions", "US")
    canada_id  = _get_or_create(cur, "regions", "Canada")
    pud_id     = _get_or_create(cur, "reserve_types", "proved_undeveloped")
    pd_id      = _get_or_create(cur, "reserve_types", "proved_developed")

    core_rows = [
        # (company_id, year, region_id, reserve_type_id, amount_mmboe)
        (devon_id, 2013, us_id,     pud_id, 258),
        (devon_id, 2013, canada_id, pud_id, 443),
    ]
    cur.executemany(
        """
        INSERT INTO reserve_stats (company_id, year, region_id, reserve_type_id, amount_mmboe)
        VALUES (?, ?, ?, ?, ?)
        """,
        core_rows,
    )

    # --- Noise / distractor data ------------------------------------------
    random.seed(42)  # deterministic noise generation

    companies = ["Apache Corp", "BP", "ConocoPhillips", "Chevron"]
    regions_extra = ["Europe", "Middle East", "Asia", "Africa", "Latin America"]

    # Make sure the region surrogate keys exist and retrieve them
    region_ids = {name: _get_or_create(cur, "regions", name) for name in regions_extra}

    reserve_type_ids = [pd_id, pud_id]

    for comp in companies:
        comp_id = _get_or_create(cur, "companies", comp)
        for yr in (2012, 2013, 2014):
            for reg_name, reg_id in region_ids.items():
                for rt_id in reserve_type_ids:
                    amount = random.randint(50, 800)
                    cur.execute(
                        """
                        INSERT INTO reserve_stats (company_id, year, region_id, reserve_type_id, amount_mmboe)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (comp_id, yr, reg_id, rt_id, amount),
                    )

    # 2014 Devon data (distractor)
    extra_devon_rows = [
        (devon_id, 2014, us_id,     pud_id, 305),
        (devon_id, 2014, canada_id, pud_id, 384),
        (devon_id, 2014, us_id,     pd_id,  600),
        (devon_id, 2014, canada_id, pd_id,  700),
    ]
    cur.executemany(
        """
        INSERT INTO reserve_stats (company_id, year, region_id, reserve_type_id, amount_mmboe)
        VALUES (?, ?, ?, ?, ?)
        """,
        extra_devon_rows,
    )

    conn.commit()


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Re-create afresh for deterministic outputs
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
