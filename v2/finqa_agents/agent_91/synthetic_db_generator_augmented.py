import argparse
import sqlite3
from pathlib import Path
from datetime import date
import random

"""
Augmented Synthetic Database Generator
=====================================
The goal of this generator is to create a *richer* schema that still contains
all the data required to answer the question:
    "What would be the total common stock par value if all authorized shares were outstanding?"

Compared with the minimal database, the information is now scattered across a
handful of related tables and mixed with plenty of irrelevant data intended to
confuse naïve retrieval strategies.

Schema (relevant part)
----------------------
companies (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    cik         TEXT                -- fictitious SEC CIK code
);

share_classes (
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(id),
    class_symbol    TEXT NOT NULL,            -- e.g. "COM", "PFD-A"
    share_type      TEXT NOT NULL             -- "common" | "preferred" | etc.
);

authorisations (
    id              INTEGER PRIMARY KEY,
    share_class_id  INTEGER NOT NULL REFERENCES share_classes(id),
    authorised_shares INTEGER NOT NULL,
    board_approval_date TEXT NOT NULL         -- ISO date string
);

par_values (
    id              INTEGER PRIMARY KEY,
    share_class_id  INTEGER NOT NULL REFERENCES share_classes(id),
    par_value       REAL,                     -- NULL for no-par stock
    currency        TEXT NOT NULL DEFAULT 'USD',
    effective_date  TEXT NOT NULL             -- ISO date
);

Irrelevant / noise tables (not used by the correct plan) are also created to
increase complexity but are not documented here for brevity.
"""

# -----------------------------
# Constants – scenario values
# -----------------------------
COMPANY_UNDER_TEST = {
    "name": "Skyworks Solutions, Inc.",
    "cik": "0000009999",  # fictitious
    "share_classes": [
        {
            "class_symbol": "COM",
            "share_type": "common",
            "authorised_shares": 525_000_000,
            "par_value": 0.25,
        },
        {
            "class_symbol": "PFD",
            "share_type": "preferred",
            "authorised_shares": 25_000_000,
            "par_value": None,  # no-par preferred stock
        },
    ],
}

# Two additional fake companies with randomised data to act as distractors
FAKE_COMPANIES = [
    {
        "name": "Globex Corporation",
        "cik": "0000012345",
        "share_classes": [
            {
                "class_symbol": "GBX",
                "share_type": "common",
                "authorised_shares": 2_000_000_000,
                "par_value": 0.01,
            },
            {
                "class_symbol": "GBX-P",
                "share_type": "preferred",
                "authorised_shares": 50_000_000,
                "par_value": 1.00,
            },
        ],
    },
    {
        "name": "Initech Holdings",
        "cik": "0000098765",
        "share_classes": [
            {
                "class_symbol": "INIT",
                "share_type": "common",
                "authorised_shares": 750_000_000,
                "par_value": 0.10,
            },
        ],
    },
]

# Irrelevant noise generators -------------------------------------------------

def _insert_noise_financial_records(conn: sqlite3.Connection, company_ids: list[int]):
    """Create and fill a couple of noise tables with arbitrary data so that the
    database looks more realistic. These tables are *never* used by the tools,
    but might lure an unexperienced agent into futile exploration.
    """
    cur = conn.cursor()

    # Market prices table (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_prices (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL REFERENCES companies(id),
            price REAL NOT NULL,
            price_date TEXT NOT NULL
        );
        """
    )
    for comp_id in company_ids:
        # generate 30 random daily prices
        for day_offset in range(30):
            price = round(random.uniform(10, 150), 2)
            cur.execute(
                "INSERT INTO market_prices (company_id, price, price_date) VALUES (?, ?, ?);",
                (comp_id, price, date(2023, 1, 1 + day_offset).isoformat()),
            )

    # Insider transactions table (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS insider_transactions (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL REFERENCES companies(id),
            insider_name TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            shares INTEGER NOT NULL,
            transaction_date TEXT NOT NULL
        );
        """
    )
    txn_types = ["buy", "sell"]
    for comp_id in company_ids:
        for _ in range(20):
            cur.execute(
                "INSERT INTO insider_transactions (company_id, insider_name, transaction_type, shares, transaction_date) "
                "VALUES (?, ?, ?, ?, ?);",
                (
                    comp_id,
                    random.choice(["John Doe", "Jane Smith", "Alex Johnson"]),
                    random.choice(txn_types),
                    random.randint(1_000, 50_000),
                    date(2023, random.randint(1, 12), random.randint(1, 28)).isoformat(),
                ),
            )

    conn.commit()

# -----------------------------------------------------------------------------
# Core generation logic --------------------------------------------------------
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop potentially existing tables to allow re-generation
    cur.executescript(
        """
        DROP TABLE IF EXISTS par_values;
        DROP TABLE IF EXISTS authorisations;
        DROP TABLE IF EXISTS share_classes;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Core schema
    cur.executescript(
        """
        CREATE TABLE companies (
            id     INTEGER PRIMARY KEY,
            name   TEXT NOT NULL UNIQUE,
            cik    TEXT
        );

        CREATE TABLE share_classes (
            id             INTEGER PRIMARY KEY,
            company_id     INTEGER NOT NULL REFERENCES companies(id),
            class_symbol   TEXT NOT NULL,
            share_type     TEXT NOT NULL
        );

        CREATE TABLE authorisations (
            id                 INTEGER PRIMARY KEY,
            share_class_id     INTEGER NOT NULL REFERENCES share_classes(id),
            authorised_shares  INTEGER NOT NULL,
            board_approval_date TEXT NOT NULL
        );

        CREATE TABLE par_values (
            id             INTEGER PRIMARY KEY,
            share_class_id INTEGER NOT NULL REFERENCES share_classes(id),
            par_value      REAL,
            currency       TEXT NOT NULL DEFAULT 'USD',
            effective_date TEXT NOT NULL
        );
        """
    )
    conn.commit()


def insert_company_with_data(conn: sqlite3.Connection, company_dict: dict):
    """Insert *company_dict* into the database according to the schema and return
    the generated company_id.
    """
    cur = conn.cursor()

    # Insert company
    cur.execute(
        "INSERT INTO companies (name, cik) VALUES (?, ?);",
        (company_dict["name"], company_dict["cik"]),
    )
    company_id = cur.lastrowid

    for sc in company_dict["share_classes"]:
        # Insert share class
        cur.execute(
            "INSERT INTO share_classes (company_id, class_symbol, share_type) VALUES (?, ?, ?);",
            (company_id, sc["class_symbol"], sc["share_type"]),
        )
        share_class_id = cur.lastrowid

        # Insert authorisation record
        cur.execute(
            "INSERT INTO authorisations (share_class_id, authorised_shares, board_approval_date) VALUES (?, ?, ?);",
            (
                share_class_id,
                sc["authorised_shares"],
                date(2007, 3, 15).isoformat(),
            ),
        )

        # Insert par value record (NULL allowed)
        cur.execute(
            "INSERT INTO par_values (share_class_id, par_value, effective_date) VALUES (?, ?, ?);",
            (
                share_class_id,
                sc["par_value"],
                date(2007, 3, 15).isoformat(),
            ),
        )

    conn.commit()
    return company_id


def create_database(db_path: Path):
    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)

        # Insert the company under test first
        company_ids = [insert_company_with_data(conn, COMPANY_UNDER_TEST)]

        # Insert distractor companies
        for fake in FAKE_COMPANIES:
            company_ids.append(insert_company_with_data(conn, fake))

        # Add noise tables / records
        _insert_noise_financial_records(conn, company_ids)


# -----------------------------------------------------------------------------
# CLI entry-point --------------------------------------------------------------
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database with distractors.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create or overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)
    print(f"Augmented synthetic finance DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
