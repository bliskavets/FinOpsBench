import argparse
import sqlite3
from pathlib import Path
import random
import itertools

# ---------------------------------------------------------------------------
# Helper functions -----------------------------------------------------------
# ---------------------------------------------------------------------------


def _ensure_parent(path: str | Path) -> None:
    """Create parent directory of *path* if it does not exist."""
    Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Core generator -------------------------------------------------------------
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str | Path = "synthetic_finance.db") -> None:
    """Create a *richer* SQLite database with multiple tables and noisy data.

    The schema is designed so that the allowance-for-uncollectible-accounts
    year-end balances can still be obtained (now via a join), but several other
    accounts and reference tables are also present to add complexity.
    """

    _ensure_parent(db_path)
    db_path = str(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any pre-existing objects so script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS fiscal_calendar;
        DROP TABLE IF EXISTS accounts;
        DROP TABLE IF EXISTS account_aliases;
        DROP TABLE IF EXISTS year_end_balances;
        DROP TABLE IF EXISTS journal_entries;
        """
    )

    # ---- Reference tables --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_calendar (
            period_code   TEXT PRIMARY KEY,   -- e.g. 'DEC31', 'MAR31'
            period_label  TEXT NOT NULL      -- human-readable label
        );
        """
    )

    fiscal_periods = [
        ("DEC31", "December 31 (Year-end)"),
        ("MAR31", "March 31"),
        ("JUN30", "June 30"),
        ("SEP30", "September 30"),
    ]
    cur.executemany("INSERT INTO fiscal_calendar VALUES (?, ?);", fiscal_periods)

    # ---- Core master data --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE accounts (
            account_id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_name TEXT NOT NULL UNIQUE,
            account_type TEXT                -- e.g. ASSET, CONTRA-ASSET, LIABILITY
        );
        """
    )

    accounts = [
        ("Cash and Cash Equivalents", "ASSET"),
        ("Accounts Receivable", "ASSET"),
        ("Allowance for Uncollectible Accounts", "CONTRA-ASSET"),  # <-- relevant
        ("Inventory", "ASSET"),
        ("Accounts Payable", "LIABILITY"),
        ("Deferred Tax Liability", "LIABILITY"),
    ]
    cur.executemany("INSERT INTO accounts (account_name, account_type) VALUES (?, ?);", accounts)

    # Aliases (noise + optional indirection)
    cur.execute(
        """
        CREATE TABLE account_aliases (
            alias          TEXT PRIMARY KEY,
            canonical_id   INTEGER NOT NULL REFERENCES accounts(account_id)
        );
        """
    )

    # Map a couple of aliases
    cur.execute("SELECT account_id FROM accounts WHERE account_name = ?;", ("Allowance for Uncollectible Accounts",))
    allowance_id = cur.fetchone()[0]
    alias_rows = [
        ("Allowance for Doubtful Accounts", allowance_id),
        ("Bad Debt Reserve", allowance_id),
    ]
    cur.executemany("INSERT INTO account_aliases VALUES (?, ?);", alias_rows)

    # ---- Fact table with noise -------------------------------------------
    cur.execute(
        """
        CREATE TABLE year_end_balances (
            account_id   INTEGER NOT NULL REFERENCES accounts(account_id),
            fiscal_year  INTEGER NOT NULL,
            period_code  TEXT    NOT NULL REFERENCES fiscal_calendar(period_code),
            balance      REAL    NOT NULL,   -- signed monetary amount
            PRIMARY KEY (account_id, fiscal_year, period_code)
        );
        """
    )

    # Helper to add random monetary values to irrelevant rows
    def random_balance() -> float:
        return round(random.uniform(-200, 500), 2)

    # Insert balances for several accounts across multiple years and periods.
    # Relevant data (DEC31 balances for allowance contra-account) must match
    # the original scenario: 2016 = -40, 2017 = -42, 2018 = -45.

    # 1. Insert irrelevant data first (other periods & accounts)
    cur.execute("SELECT account_id FROM accounts WHERE account_name != ?;", ("Allowance for Uncollectible Accounts",))
    other_account_ids = [r[0] for r in cur.fetchall()]

    years = range(2015, 2020)
    periods = ["DEC31", "MAR31", "JUN30", "SEP30"]

    noise_rows = []
    for acc_id, yr, prd in itertools.product(other_account_ids, years, periods):
        # create plenty of decoys
        noise_rows.append((acc_id, yr, prd, random_balance()))

    # 2. Relevant rows for allowance account
    relevant_rows = [
        (allowance_id, 2016, "DEC31", -40.0),
        (allowance_id, 2017, "DEC31", -42.0),
        (allowance_id, 2018, "DEC31", -45.0),
    ]

    # Also add irrelevant periods for allowance account
    for yr in years:
        if (yr, "DEC31") in [(2016, "DEC31"), (2017, "DEC31"), (2018, "DEC31")]:
            continue  # already added
        for prd in ["MAR31", "JUN30", "SEP30"]:
            noise_rows.append((allowance_id, yr, prd, random_balance()))

    # Combine and insert
    cur.executemany(
        "INSERT INTO year_end_balances (account_id, fiscal_year, period_code, balance) VALUES (?, ?, ?, ?);",
        noise_rows + relevant_rows,
    )

    # ---- Extra noisy table: journal entries -------------------------------
    # Not needed for the question but increases DB size and potential traps.
    cur.execute(
        """
        CREATE TABLE journal_entries (
            entry_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date   TEXT    NOT NULL,
            description  TEXT,
            debit_acct   INTEGER REFERENCES accounts(account_id),
            credit_acct  INTEGER REFERENCES accounts(account_id),
            amount       REAL    NOT NULL
        );
        """
    )

    # Populate with synthetic irrelevant entries
    for _ in range(200):
        debit = random.choice(other_account_ids)
        credit = random.choice(other_account_ids)
        cur.execute(
            "INSERT INTO journal_entries (entry_date, description, debit_acct, credit_acct, amount) VALUES (?, ?, ?, ?, ?);",
            (
                f"2018-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
                "Synthetic auto generated entry",
                debit,
                credit,
                round(random.uniform(1000, 50000), 2),
            ),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint -------------------------------------------------------------
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with extra complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
