import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Creates a *richer* SQLite database than the minimal one produced by
``synthetic_db_generator.py``.  The schema intentionally normalises the data
(across several tables) and injects a substantial amount of additional rows and
irrelevant entities so that tool-using agents must perform a multi-hop
reasoning chain to locate the facts that matter for the task.

Schema
======
1. company
   • id          INTEGER PRIMARY KEY
   • name        TEXT UNIQUE NOT NULL

2. valuation_method
   • id          INTEGER PRIMARY KEY
   • name        TEXT UNIQUE NOT NULL   -- e.g., "FIFO", "LIFO", "Average Cost"

3. inventory_balance
   • company_id  INTEGER  (FK → company.id)
   • year        INTEGER
   • method_id   INTEGER  (FK → valuation_method.id)
   • balance     INTEGER  -- stored in USD *thousands*
   PRIMARY KEY (company_id, year, method_id)

4. lifo_adjustment   -- **decoy** table; not required to solve the task
   • company_id  INTEGER
   • year        INTEGER
   • adjustment  INTEGER  -- (LIFO − FIFO) for convenience
   PRIMARY KEY (company_id, year)

Only the combination of (company = "Advance Auto Parts, Inc.", year = 2005,
method = FIFO vs LIFO) is relevant to the question, but we deliberately add:
• two extra valuation methods,
• multiple fiscal years (2004-2007), and
• two additional companies with randomised data,
to enlarge the state-space and entice unsophisticated agents into dead-ends.
"""

DB_FILE_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper data to populate the DB deterministically (so the build is reproducible)
# ---------------------------------------------------------------------------
random.seed(42)

COMPANIES = [
    (1, "Advance Auto Parts, Inc."),
    (2, "Generic Motors Corp."),
    (3, "Retail Auto Supplies LLC"),
]

VALUATION_METHODS = [
    (1, "FIFO"),
    (2, "LIFO"),
    (3, "Average Cost"),
    (4, "Specific Identification"),
]

YEARS = [2004, 2005, 2006, 2007]

# Ground-truth balances for the *relevant* company and methods (values in USD k)
GROUND_TRUTH_BALANCES = {
    (1, 2005, 1): 1294310,  # FIFO
    (1, 2005, 2): 1367099,  # LIFO
    (1, 2006, 1): 1380573,  # FIFO
    (1, 2006, 2): 1463340,  # LIFO
}

# ---------------------------------------------------------------------------
# DB Construction
# ---------------------------------------------------------------------------

def _create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS lifo_adjustment")
    cur.execute("DROP TABLE IF EXISTS inventory_balance")
    cur.execute("DROP TABLE IF EXISTS valuation_method")
    cur.execute("DROP TABLE IF EXISTS company")

    cur.execute(
        """
        CREATE TABLE company (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_method (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE inventory_balance (
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            method_id  INTEGER NOT NULL,
            balance    INTEGER NOT NULL,
            PRIMARY KEY (company_id, year, method_id),
            FOREIGN KEY (company_id) REFERENCES company(id),
            FOREIGN KEY (method_id)  REFERENCES valuation_method(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lifo_adjustment (
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            adjustment INTEGER NOT NULL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES company(id)
        )
        """
    )

    conn.commit()


def _populate_reference_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany("INSERT INTO company(id, name) VALUES(?, ?)", COMPANIES)
    cur.executemany(
        "INSERT INTO valuation_method(id, name) VALUES(?, ?)", VALUATION_METHODS
    )
    conn.commit()


def _populate_inventory_balances(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    rows = []

    # --- 1. Insert ground-truth rows exactly as supplied in the financial note
    for key, balance in GROUND_TRUTH_BALANCES.items():
        company_id, year, method_id = key
        rows.append((company_id, year, method_id, balance))

    # --- 2. Generate additional *decoy* rows ------------------------------
    for company_id, _ in COMPANIES:
        for year in YEARS:
            for method_id, _ in VALUATION_METHODS:
                if (company_id, year, method_id) in GROUND_TRUTH_BALANCES:
                    # already handled above
                    continue
                # Random balance between 800k and 2M (in thousands)
                balance = random.randint(800_000, 2_000_000)
                rows.append((company_id, year, method_id, balance))

    cur.executemany(
        "INSERT INTO inventory_balance(company_id, year, method_id, balance) "
        "VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()

    # Populate the lifo_adjustment table for FY 2005 & 2006 for the relevant
    # company so that inattentive agents may try to fetch the percentage directly
    # (this is NOT actually stored; it’s merely a numeric difference, *not*
    # the percentage asked for in the question).
    adjustment_rows = []
    for (company_id, year, method_id_fifo), fifo_balance in GROUND_TRUTH_BALANCES.items():
        if method_id_fifo != 1:  # we only care where method is FIFO
            continue
        lifo_balance = GROUND_TRUTH_BALANCES.get((company_id, year, 2))
        if lifo_balance is None:
            continue
        adjustment = lifo_balance - fifo_balance
        adjustment_rows.append((company_id, year, adjustment))

    cur.executemany(
        "INSERT INTO lifo_adjustment(company_id, year, adjustment) VALUES(?, ?, ?)",
        adjustment_rows,
    )
    conn.commit()


def create_database(path: str) -> None:
    db_path = Path(path)
    if db_path.exists():
        db_path.unlink()  # rebuild from scratch so the script is idempotent

    conn = sqlite3.connect(path)
    try:
        _create_tables(conn)
        _populate_reference_tables(conn)
        _populate_inventory_balances(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default=DB_FILE_DEFAULT,
        help="Where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database created at {args.output}")


if __name__ == "__main__":
    main()
