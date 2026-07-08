import argparse
import os
import sqlite3
from datetime import datetime


"""
This *augmented* database is intentionally richer than the minimal one.
Several distracting tables / rows are introduced so that an agent must pick
only the information that really matters to the question.

Schema overview (only the tables relevant for the current task are described):

1. tax_benefit_balances
   ------------------------------------------------------------
   id INTEGER      primary-key
   as_of TEXT      ISO date (YYYY-MM-DD)
   gross_balance   INTEGER   -- unrecognised tax benefits, whole USD
   affect_rate     INTEGER   -- portion that would affect eff. tax rate

2. change_sources
   ------------------------------------------------------------
   id INTEGER      primary-key
   event_type      TEXT      -- e.g. "IRS", "Audit", "AccountingPolicy"
   description     TEXT

3. projected_impacts
   ------------------------------------------------------------
   id INTEGER      primary-key
   source_id       INTEGER   FK → change_sources.id
   as_of_date      TEXT      when the projection was made
   currency        TEXT      e.g. "USD"
   low_reduction   INTEGER   -- positive numbers (decrease expected)
   high_reduction  INTEGER

+ several decoy tables not used for the answer (created to increase DB size).
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_decoy_tables(cur: sqlite3.Cursor):
    """Introduce unrelated tables/rows to make the DB less straightforward."""
    cur.execute(
        """
        CREATE TABLE vendor_contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            is_preferred INTEGER DEFAULT 0
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE hardware_purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id INTEGER,
            purchase_date TEXT,
            amount REAL,
            currency TEXT,
            description TEXT
        );
        """
    )

    # Seed with a few random rows
    cur.executemany(
        "INSERT INTO vendor_contacts (name, email, phone, is_preferred) VALUES (?,?,?,?);",
        [
            ("OmniTech Inc.", "sales@omnitech.example", "555-0100", 1),
            ("Delta Hardware", "support@delta.example", "555-0142", 0),
        ],
    )

    cur.executemany(
        "INSERT INTO hardware_purchases (vendor_id, purchase_date, amount, currency, description) VALUES (?,?,?,?,?);",
        [
            (1, "2011-04-15", 125000.50, "USD", "Servers for new datacentre"),
            (2, "2010-11-07", 83000.00, "USD", "Replacement storage arrays"),
        ],
    )


# ---------------------------------------------------------------------------
# Main DB builder
# ---------------------------------------------------------------------------

def build_augmented_db(path: str):
    # Recreate file from scratch each time so that subsequent runs are deterministic
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Core table with balances
    cur.execute(
        """
        CREATE TABLE tax_benefit_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of TEXT NOT NULL,
            gross_balance INTEGER NOT NULL,
            affect_rate INTEGER NOT NULL
        );
        """
    )

    # 2. Source events which may trigger changes
    cur.execute(
        """
        CREATE TABLE change_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            description TEXT NOT NULL
        );
        """
    )

    # 3. Projected impacts that reference a source
    cur.execute(
        """
        CREATE TABLE projected_impacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            as_of_date TEXT NOT NULL,
            currency TEXT DEFAULT 'USD',
            low_reduction INTEGER NOT NULL,
            high_reduction INTEGER NOT NULL,
            FOREIGN KEY (source_id) REFERENCES change_sources(id)
        );
        """
    )

    # --------------------------------------------------------------------
    # Populate the tables with data
    # --------------------------------------------------------------------

    # 1) Balances (including a few irrelevant years)
    balances = [
        ("2009-06-30", 5518, 4000),  # dummy
        ("2010-06-30", 7187, 5000),  # dummy portion affecting tax rate
        ("2011-06-30", 8897, 6655),  # IMPORTANT row per scenario
        # A couple of irrelevant extra rows
        ("2012-06-30", 7900, 6100),
        ("2013-06-30", 8200, 6400),
    ]
    cur.executemany(
        "INSERT INTO tax_benefit_balances (as_of, gross_balance, affect_rate) VALUES (?,?,?);",
        balances,
    )

    # 2) Change sources
    sources = [
        ("IRS", "IRS examination & statute expirations potential impact within 12 months of 2011-06-30"),  # relevant
        ("Audit", "State tax audit adjustment FY 2010"),
        ("AccountingPolicy", "FIN 48 recalculation due to revised guidance 2013"),
    ]
    cur.executemany(
        "INSERT INTO change_sources (event_type, description) VALUES (?,?);",
        sources,
    )

    conn.commit()  # we need commits so that FKs work when we fetch source_id

    # Grab the generated ids for convenience
    cur.execute(
        "SELECT id FROM change_sources WHERE event_type='IRS' AND description LIKE 'IRS examination%';"
    )
    irs_src_id = cur.fetchone()[0]

    cur.execute(
        "SELECT id FROM change_sources WHERE event_type='Audit';"
    )
    audit_src_id = cur.fetchone()[0]

    # 3) Projected impacts
    impacts = [
        # Relevant impact (3k – 4k reduction)
        (irs_src_id, "2011-06-30", "USD", 3000, 4000),
        # Distractor impacts that could mislead an agent
        (audit_src_id, "2010-08-15", "USD", 500, 900),
        (audit_src_id, "2011-02-28", "USD", 700, 1200),
        (irs_src_id, "2010-06-30", "USD", 1000, 1500),  # older projection superseded
    ]
    cur.executemany(
        """
        INSERT INTO projected_impacts (source_id, as_of_date, currency, low_reduction, high_reduction)
        VALUES (?,?,?,?,?);
        """,
        impacts,
    )

    # 4) Create some decoy tables to increase complexity
    _create_decoy_tables(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for tool-use tasks")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to store the SQLite database")
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented database created at {args.output}")


if __name__ == "__main__":
    main()
