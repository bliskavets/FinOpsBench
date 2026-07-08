import argparse
import random
import sqlite3
from pathlib import Path


# ---------------------------------------------------------------------------
# Helper functions for data generation
# ---------------------------------------------------------------------------

def _create_schema(cur):
    """Create an augmented schema with separate account & balance tables."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS accounts;
        DROP TABLE IF EXISTS account_balances;

        CREATE TABLE accounts (
            account_id      INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            category        TEXT NOT NULL            -- e.g. interest_penalty_liability, tax_liability, revenue
        );

        -- Each row stores the year-end (EoY) balance in millions of USD for a
        -- given account and year.
        CREATE TABLE account_balances (
            account_id      INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_million  REAL    NOT NULL,
            PRIMARY KEY (account_id, year),
            FOREIGN KEY (account_id) REFERENCES accounts(account_id)
        );
        """
    )


def _insert_core_interest_penalty_accounts(cur):
    """Insert the real data rows that are necessary to answer the question."""
    # Two liability accounts that together form the total liability we care
    # about.  Neither has any liability at year-end 2017 – the correct answer
    # remains 0 – but other years carry balances to create distraction.
    interest_penalty_accounts = [
        (1, "Interest & Penalties Liability – Corporate", "interest_penalty_liability"),
        (2, "Interest & Penalties Liability – Subsidiary", "interest_penalty_liability"),
    ]
    cur.executemany("INSERT INTO accounts VALUES (?, ?, ?);", interest_penalty_accounts)

    balances = [
        # account_id, year, amount_million
        # Corporate account has positive balances except in 2017
        (1, 2016, 1.0),
        (1, 2017, 0.0),   # <- key zero balance
        (1, 2018, 1.0),
        # Subsidiary account never carried a liability in the sample period
        (2, 2016, 0.0),
        (2, 2017, 0.0),
        (2, 2018, 0.0),
    ]
    cur.executemany("INSERT INTO account_balances VALUES (?, ?, ?);", balances)


def _insert_decoy_accounts(cur, rng: random.Random):
    """Insert additional accounts and randomised balances to increase noise."""
    decoy_categories = [
        ("Deferred Tax Liability", "tax_liability"),
        ("Goodwill", "asset"),
        ("Operating Revenue", "revenue"),
        ("Accrued Expenses", "expense"),
    ]

    next_account_id = 10  # start IDs for decoys high to avoid collision
    years = [2016, 2017, 2018]

    for name, category in decoy_categories:
        account_id = next_account_id
        next_account_id += 1
        cur.execute("INSERT INTO accounts VALUES (?, ?, ?);", (account_id, name, category))

        # Populate pseudo-random but plausible balances
        for yr in years:
            if category in {"asset", "revenue"}:
                base = rng.uniform(50, 200)  # bigger magnitudes
            elif category == "expense":
                base = rng.uniform(10, 80)
            else:  # tax liability
                base = rng.uniform(0, 5)
            # Add slight yearly variance
            amount = round(base + rng.uniform(-2, 2), 2)
            cur.execute(
                "INSERT INTO account_balances VALUES (?, ?, ?);",
                (account_id, yr, amount),
            )


# ---------------------------------------------------------------------------
# Public function invoked by the CLI
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path, seed: int = 42):
    """Create a more complex SQLite database for the agentic task."""
    rng = random.Random(seed)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_core_interest_penalty_accounts(cur)
    _insert_decoy_accounts(cur, rng)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB for the liability question"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    parser.add_argument(
        "--seed",
        default=42,
        type=int,
        help="Random seed to make decoy numbers reproducible",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_database(db_path, seed=args.seed)


if __name__ == "__main__":
    main()
