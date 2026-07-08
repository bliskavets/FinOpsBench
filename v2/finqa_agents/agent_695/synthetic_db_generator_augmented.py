import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

This *augmented* generator creates a significantly richer relational model than
`synthetic_db_generator.py`.  The data required to compute the utilisation of
System Energy’s Nuclear Fuel Company VIE credit facility (as of 31-Dec-2017)
are still present, but they are now spread across several tables and are mixed
with additional, potentially-distracting records.

Schema overview (only the columns necessary for the task are persisted; extra
columns are included purely for noise/realism):

1. entities                – legal entities (borrowers, guarantors, banks …)
2. credit_facilities       – core facility attributes (commitment, tenor …)
3. facility_aliases        – alternate textual aliases (for fuzzy matching)
4. letters_of_credit       – point-in-time L/C utilisation (split out)
5. loans                   – point-in-time loan utilisation (split out)
6. fx_rates                – irrelevant noise table (never used in solution)

The objective is to *lengthen* the reasoning path for an agent: instead of a
single `facility_utilisation` table, an agent now needs to pull the two
utilisation components from separate tables **after** first mapping narrative
text → entity → facility.
"""

# ---------------------------------------------------------------------------
# SQL DDL statements
# ---------------------------------------------------------------------------

DDL = {
    "entities": """
        CREATE TABLE IF NOT EXISTS entities (
            id           INTEGER PRIMARY KEY,
            entity_name  TEXT    NOT NULL,
            entity_type  TEXT    NOT NULL
        );""",

    "credit_facilities": """
        CREATE TABLE IF NOT EXISTS credit_facilities (
            id                INTEGER PRIMARY KEY,
            facility_name     TEXT    NOT NULL,
            borrower_id       INTEGER NOT NULL,
            commitment_musd   REAL    NOT NULL,
            start_date        TEXT    NOT NULL,
            maturity_date     TEXT    NOT NULL,
            FOREIGN KEY (borrower_id) REFERENCES entities(id)
        );""",

    "facility_aliases": """
        CREATE TABLE IF NOT EXISTS facility_aliases (
            facility_id   INTEGER NOT NULL,
            alias_text    TEXT    NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES credit_facilities(id)
        );""",

    "letters_of_credit": """
        CREATE TABLE IF NOT EXISTS letters_of_credit (
            id            INTEGER PRIMARY KEY,
            facility_id   INTEGER NOT NULL,
            as_of_date    TEXT    NOT NULL,
            amount_musd   REAL    NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES credit_facilities(id)
        );""",

    "loans": """
        CREATE TABLE IF NOT EXISTS loans (
            id            INTEGER PRIMARY KEY,
            facility_id   INTEGER NOT NULL,
            as_of_date    TEXT    NOT NULL,
            amount_musd   REAL    NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES credit_facilities(id)
        );""",

    # Purely decorative — no part of any correct plan references FX.
    "fx_rates": """
        CREATE TABLE IF NOT EXISTS fx_rates (
            ccy          TEXT NOT NULL,
            rate_usd     REAL NOT NULL,
            as_of_date   TEXT NOT NULL,
            PRIMARY KEY (ccy, as_of_date)
        );""",
}

# ---------------------------------------------------------------------------
# Synthetic data – crafted so that the correct answer remains 56.7 %
# ---------------------------------------------------------------------------

ENTITIES = [
    {
        "id": 10,
        "entity_name": "System Energy Nuclear Fuel Company VIE",
        "entity_type": "special purpose entity",
    },
    {
        "id": 20,
        "entity_name": "System Energy Resources, Inc.",
        "entity_type": "operating company",
    },
    # Noise: unrelated borrower whose name partially overlaps.
    {
        "id": 30,
        "entity_name": "Nuclear Fuel Company Holdings LLC",
        "entity_type": "holding company",
    },
]

CREDIT_FACILITIES = [
    # The TARGET facility (used to compute 56.7 % utilisation).
    {
        "id": 101,
        "facility_name": "Nuclear Fuel Company VIE Credit Facility",
        "borrower_id": 10,
        "commitment_musd": 120.0,
        "start_date": "2016-05-01",
        "maturity_date": "2019-05-31",
    },
    # A look-alike facility for the same borrower (starts later → 0 utilisation in 2017).
    {
        "id": 102,
        "facility_name": "Nuclear Fuel Company VIE Revolver (Noise)",
        "borrower_id": 10,
        "commitment_musd": 300.0,
        "start_date": "2020-01-01",
        "maturity_date": "2023-01-01",
    },
    # Corporate revolver (different borrower).
    {
        "id": 103,
        "facility_name": "Corporate Revolving Credit Facility",
        "borrower_id": 20,
        "commitment_musd": 500.0,
        "start_date": "2015-09-30",
        "maturity_date": "2022-09-30",
    },
]

FACILITY_ALIASES = [
    # Helpful / misleading aliases to lengthen reasoning chains.
    {"facility_id": 101, "alias_text": "nuclear fuel company vie"},
    {"facility_id": 101, "alias_text": "variable interest entity credit facility"},
    {"facility_id": 102, "alias_text": "nuclear fuel company vie revolver"},
    {"facility_id": 103, "alias_text": "system energy corp revolver"},
]

LETTERS_OF_CREDIT = [
    # Target snapshot (17.8 MUSD on 2017-12-31)
    {
        "id": 1,
        "facility_id": 101,
        "as_of_date": "2017-12-31",
        "amount_musd": 17.8,
    },
    # Historical noise & other facilities
    {"id": 2, "facility_id": 101, "as_of_date": "2016-12-31", "amount_musd": 12.0},
    {"id": 3, "facility_id": 101, "as_of_date": "2018-12-31", "amount_musd": 20.0},
    {"id": 4, "facility_id": 103, "as_of_date": "2017-12-31", "amount_musd": 0.0},
]

LOANS = [
    # Target snapshot (50.0 MUSD on 2017-12-31)
    {
        "id": 1,
        "facility_id": 101,
        "as_of_date": "2017-12-31",
        "amount_musd": 50.0,
    },
    # Historical noise & other facilities
    {"id": 2, "facility_id": 101, "as_of_date": "2016-12-31", "amount_musd": 40.0},
    {"id": 3, "facility_id": 102, "as_of_date": "2021-12-31", "amount_musd": 60.0},
    {"id": 4, "facility_id": 103, "as_of_date": "2017-12-31", "amount_musd": 100.0},
]

FX_RATES = [
    # Pure noise (never referenced by tools or solution)
    {"ccy": "EUR", "rate_usd": 1.18, "as_of_date": "2017-12-31"},
    {"ccy": "JPY", "rate_usd": 0.0089, "as_of_date": "2017-12-31"},
]

# ---------------------------------------------------------------------------
# Builder helpers
# ---------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    """Create the SQLite database and populate it with the augmented schema/data."""

    if db_path.exists():
        db_path.unlink()  # ensure a fresh rebuild each invocation

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Create schema
    for ddl_sql in DDL.values():
        cur.execute(ddl_sql)

    # Insert data -----------------------------------------------------------
    cur.executemany(
        "INSERT INTO entities (id, entity_name, entity_type) VALUES (:id, :entity_name, :entity_type)",
        ENTITIES,
    )

    cur.executemany(
        """
        INSERT INTO credit_facilities (
            id, facility_name, borrower_id, commitment_musd, start_date, maturity_date
        ) VALUES (
            :id, :facility_name, :borrower_id, :commitment_musd, :start_date, :maturity_date
        )""",
        CREDIT_FACILITIES,
    )

    cur.executemany(
        "INSERT INTO facility_aliases (facility_id, alias_text) VALUES (:facility_id, :alias_text)",
        FACILITY_ALIASES,
    )

    cur.executemany(
        """
        INSERT INTO letters_of_credit (id, facility_id, as_of_date, amount_musd)
        VALUES (:id, :facility_id, :as_of_date, :amount_musd)
        """,
        LETTERS_OF_CREDIT,
    )

    cur.executemany(
        """
        INSERT INTO loans (id, facility_id, as_of_date, amount_musd)
        VALUES (:id, :facility_id, :as_of_date, :amount_musd)
        """,
        LOANS,
    )

    cur.executemany(
        "INSERT INTO fx_rates (ccy, rate_usd, as_of_date) VALUES (:ccy, :rate_usd, :as_of_date)",
        FX_RATES,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
