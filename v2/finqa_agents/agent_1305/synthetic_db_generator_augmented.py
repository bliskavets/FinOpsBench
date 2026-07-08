import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic **augmented** database generator.

Compared with the simple version, the augmented schema intentionally
spreads the single figure we ultimately care about (year-end 2013 cash &
cash equivalents) across multiple relational hops and adds unrelated
records so that an agent must perform filtering and reasoning rather than
blind pattern matching.

Schema (ER-style overview)
──────────────────────────────────────────────────────────────────────────
TABLE years
    id                INTEGER  PK
    fiscal_year       INTEGER  -- e.g. 2013
    reporting_currency TEXT    -- always "USD" for simplicity

TABLE account_types
    id                INTEGER  PK
    name              TEXT UNIQUE -- e.g. "cash_and_cash_equivalents"

TABLE accounts
    id                INTEGER  PK
    year_id           INTEGER  FK → years(id)
    account_type_id   INTEGER  FK → account_types(id)
    -- (think of this as the GL account opened for a given year)

TABLE balances
    id                INTEGER  PK
    account_id        INTEGER  FK → accounts(id)
    balance_type      TEXT            -- "beginning", "ending", "average"
    amount_bln        REAL            -- value *in billions*

Plus a couple of *noise* tables to make the DB look more realistic.
"""

# ---------------------------------------------------------------------------
# Constants with the authoritative values we need for the correct answer
# ---------------------------------------------------------------------------
ANSWER_CASH_BALANCE_2013 = 54.07  # $bn – target answer remains unchanged


# ---------------------------------------------------------------------------
# Data generation helpers
# ---------------------------------------------------------------------------

def seed_noise_balances(rng: random.Random, num_entries: int = 50):
    """Return a list[tuple] ready for executemany() insertion into *balances*.

    These rows are completely irrelevant to the question and are here only
    to enlarge the search space.  They randomly pick an *account_id* that
    will exist by the time the rows are inserted and assign random numbers.
    Because we do not know the effective *account_id* values before the
    full schema exists, the caller must post-process the tuples to replace
    the placeholder first element with a real ID.
    """
    rows = []
    for _ in range(num_entries):
        balance_type = rng.choice(["beginning", "ending", "average"])
        amount = round(rng.uniform(1.0, 150.0), 2)  # billions
        rows.append((None, balance_type, amount))  # account_id is None for now
    return rows


# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: Path, seed: int = 42):
    rng = random.Random(seed)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Wipe any pre-existing objects so re-runs are deterministic
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS balances;
        DROP TABLE IF EXISTS accounts;
        DROP TABLE IF EXISTS account_types;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS derivative_metrics;
        PRAGMA foreign_keys = ON;
        """
    )

    # Core tables
    cur.executescript(
        """
        CREATE TABLE years (
            id              INTEGER PRIMARY KEY,
            fiscal_year     INTEGER NOT NULL UNIQUE,
            reporting_currency TEXT NOT NULL
        );

        CREATE TABLE account_types (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY,
            year_id INTEGER NOT NULL,
            account_type_id INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (account_type_id) REFERENCES account_types(id)
        );

        CREATE TABLE balances (
            id INTEGER PRIMARY KEY,
            account_id INTEGER NOT NULL,
            balance_type TEXT NOT NULL, -- e.g. beginning / ending
            amount_bln REAL NOT NULL,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        );
        """
    )

    # A couple of *noise* tables that will never be used by the correct plan
    cur.executescript(
        """
        CREATE TABLE fx_rates (
            id INTEGER PRIMARY KEY,
            year_id INTEGER,
            currency TEXT,
            usd_rate REAL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );

        CREATE TABLE derivative_metrics (
            id INTEGER PRIMARY KEY,
            year_id INTEGER,
            metric_name TEXT,
            metric_value REAL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # Populate *years*
    cur.executemany(
        "INSERT INTO years (fiscal_year, reporting_currency) VALUES (?, ?);",
        [
            (2012, "USD"),
            (2013, "USD"),
            (2014, "USD"),
        ],
    )

    # Cache mapping: year → id
    cur.execute("SELECT id, fiscal_year FROM years;")
    year_id_map = {fy: _id for _id, fy in cur.fetchall()}

    # Populate *account_types*
    account_types = [
        "cash_and_cash_equivalents",
        "loans_receivable",
        "trading_assets",
        "total_liabilities",
    ]
    cur.executemany(
        "INSERT INTO account_types (name) VALUES (?);",
        [(name,) for name in account_types],
    )

    # Cache mapping: name → id
    cur.execute("SELECT id, name FROM account_types;")
    acc_type_id_map = {name: _id for _id, name in cur.fetchall()}

    # Populate *accounts* for all year/type combos
    accounts_rows = []
    for fy in (2012, 2013, 2014):
        for acct_name in account_types:
            accounts_rows.append((year_id_map[fy], acc_type_id_map[acct_name]))
    cur.executemany(
        "INSERT INTO accounts (year_id, account_type_id) VALUES (?, ?);",
        accounts_rows,
    )

    # Cache mapping: (year, acct_type) → account_id
    cur.execute(
        """
        SELECT a.id, y.fiscal_year, t.name
          FROM accounts a
          JOIN years y   ON y.id = a.year_id
          JOIN account_types t ON t.id = a.account_type_id;
        """
    )
    account_lookup = {(fy, name): acc_id for acc_id, fy, name in cur.fetchall()}

    # Populate *balances*
    balance_rows = []

    # 1. Authoritative figures for cash & cash equivalents (ending balances)
    authoritative_balances = {
        2012: 72.67,
        2013: ANSWER_CASH_BALANCE_2013,  # 54.07 (answer)
        2014: 57.60,
    }
    for fy, amount in authoritative_balances.items():
        acc_id = account_lookup[(fy, "cash_and_cash_equivalents")]
        balance_rows.append((acc_id, "ending", amount))

    # 2. Beginning balances for cash (noise but plausible)
    beginning_balances = {
        2012: 56.01,
        2013: 65.61,
        2014: 50.54,
    }
    for fy, amount in beginning_balances.items():
        acc_id = account_lookup[(fy, "cash_and_cash_equivalents")]
        balance_rows.append((acc_id, "beginning", amount))

    # 3. Generate random ending balances for *other* accounts
    for fy in (2012, 2013, 2014):
        for acct_name in ("loans_receivable", "trading_assets", "total_liabilities"):
            acc_id = account_lookup[(fy, acct_name)]
            # random but stable via seed
            amount = round(rng.uniform(10.0, 500.0), 2)
            balance_rows.append((acc_id, "ending", amount))

    # 4. Add additional random noise rows (unrelated years / accounts)
    extra_noise_rows = seed_noise_balances(rng, num_entries=75)
    # Replace the placeholder None with an actual random account_id
    all_account_ids = list(account_lookup.values())
    for idx, row in enumerate(extra_noise_rows):
        rand_acc_id = rng.choice(all_account_ids)
        extra_noise_rows[idx] = (rand_acc_id, row[1], row[2])

    balance_rows.extend(extra_noise_rows)

    cur.executemany(
        "INSERT INTO balances (account_id, balance_type, amount_bln) VALUES (?, ?, ?);",
        balance_rows,
    )

    # Populate *fx_rates* and *derivative_metrics* with dummy data (complete noise)
    for fy in (2012, 2013, 2014):
        cur.execute(
            "INSERT INTO fx_rates (year_id, currency, usd_rate) VALUES (?, ?, ?);",
            (year_id_map[fy], "EUR", round(rng.uniform(0.8, 1.3), 3)),
        )
        cur.execute(
            "INSERT INTO derivative_metrics (year_id, metric_name, metric_value) VALUES (?, ?, ?);",
            (year_id_map[fy], "notional", round(rng.uniform(1000, 5000), 0)),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Create the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_augmented_database(db_path)


if __name__ == "__main__":
    main()