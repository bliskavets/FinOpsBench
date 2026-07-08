import argparse
import sqlite3
from pathlib import Path
from random import randint, choice, seed

# --------------------------------------------------------------------------------------
# Synthetic DB generator (AUGMENTED version)
# --------------------------------------------------------------------------------------
# This generator purposefully complicates the schema compared with the basic version by
# introducing normalised tables (accounts, fiscal_years, rollforward_entries) and by
# seeding the DB with additional, distracting data that are NOT relevant for answering
# the target question.  The critical information needed to compute the 2017 percentage
# change in the Valuation Allowance roll-forward is still present, but it is now hidden
# behind foreign-key relations and surrounded by noise records.
# --------------------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table of financial accounts that can have roll-forward activity
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Table listing fiscal years (so we do not expose them directly in the roll-forward)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # Normalised roll-forward entries.  Each row represents *one* line (beginning /
    # expense / ending) for a specific account and year.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rollforward_entries (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            account_id      INTEGER NOT NULL,
            entry_type      TEXT CHECK(entry_type IN ('beginning','expense','ending')) NOT NULL,
            amount_usd_thousands INTEGER NOT NULL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY(account_id)     REFERENCES accounts(id)
        );
        """
    )

    conn.commit()


def _insert_account(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO accounts(name) VALUES (?)", (name,))
    cur.execute("SELECT id FROM accounts WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _insert_year(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("INSERT OR IGNORE INTO fiscal_years(year) VALUES (?)", (year,))
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?", (year,))
    return cur.fetchone()[0]


def _add_entry(cur: sqlite3.Cursor, fiscal_year_id: int, account_id: int, entry_type: str, amount: int):
    cur.execute(
        """
        INSERT INTO rollforward_entries (fiscal_year_id, account_id, entry_type, amount_usd_thousands)
        VALUES (?,?,?,?)
        """,
        (fiscal_year_id, account_id, entry_type, amount),
    )


def populate_core_data(conn: sqlite3.Connection):
    """Insert the *true* figures required to answer the task."""
    cur = conn.cursor()

    # Ensure deterministic IDs for key rows
    val_allow_id = _insert_account(cur, "valuation allowance")
    fy_2017_id = _insert_year(cur, 2017)
    fy_2016_id = _insert_year(cur, 2016)
    fy_2015_id = _insert_year(cur, 2015)

    # 2017 vital numbers
    _add_entry(cur, fy_2017_id, val_allow_id, "beginning", 96838)
    _add_entry(cur, fy_2017_id, val_allow_id, "expense",   30445)
    _add_entry(cur, fy_2017_id, val_allow_id, "ending",    127283)

    # Prior years (may be tempting but not part of the computation)
    _add_entry(cur, fy_2016_id, val_allow_id, "beginning", 98966)
    _add_entry(cur, fy_2016_id, val_allow_id, "expense",   -2128)
    _add_entry(cur, fy_2016_id, val_allow_id, "ending",    96838)

    _add_entry(cur, fy_2015_id, val_allow_id, "beginning", 85207)
    _add_entry(cur, fy_2015_id, val_allow_id, "ending",    98966)

    conn.commit()


def populate_noise_data(conn: sqlite3.Connection):
    """Insert unrelated (distractor) data so that the DB looks more realistic."""
    cur = conn.cursor()

    seed(42)  # deterministic noise

    # Create some extra accounts
    other_accounts = [
        "deferred tax asset reserve",
        "goodwill impairment reserve",
        "depreciation reserve",
        "inventory obsolescence",
        "credit loss allowance",
    ]

    fiscal_years = list(range(2013, 2024))

    for acc_name in other_accounts:
        acc_id = _insert_account(cur, acc_name)
        # Random beginning / ending / expense for random subset of years
        for yr in fiscal_years:
            if randint(0, 1):
                fy_id = _insert_year(cur, yr)
                # fabricate some numbers (both positive and negative changes)
                begin_amt = randint(10_000, 200_000)
                expense = randint(-20_000, 30_000)
                end_amt = begin_amt + expense
                _add_entry(cur, fy_id, acc_id, "beginning", begin_amt)
                _add_entry(cur, fy_id, acc_id, "expense",   expense)
                _add_entry(cur, fy_id, acc_id, "ending",    end_amt)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB for the valuation allowance roll-forward example"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Recreate DB from scratch each time
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_noise_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
