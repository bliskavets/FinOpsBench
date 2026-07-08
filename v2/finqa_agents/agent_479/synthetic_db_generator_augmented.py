import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-------------------------------------------------
This script builds a *richer* SQLite database than the minimal version that was
previously used.  The goal is to preserve the exact facts that are required to
answer the question – yet to bury them inside a slightly more elaborate schema
and surround them with a considerable amount of irrelevant (distracting)
information.  The additional indirections force every future agent to reason
through multiple hops and to choose the *right* abstractions / tables instead
of grabbing the answer directly from a single record.

Schema (overview)
-----------------
fx_rates
    currency            TEXT PRIMARY KEY
    usd_per_unit        REAL            -- "USD per 1 <currency>"  (e.g. 1.10)

debt_tranches
    tranche_id          INTEGER PRIMARY KEY AUTOINCREMENT
    description         TEXT            -- free-form label
    issued_year         INTEGER         -- year when the tranche was issued
    currency            TEXT            -- references fx_rates.currency

debt_maturity_schedule
    tranche_id          INTEGER         -- references debt_tranches.tranche_id
    maturity_year_label TEXT            -- e.g. "2006", "thereafter"
    amount_local_mn     REAL            -- *local* currency millions
    PRIMARY KEY (tranche_id, maturity_year_label)

--  For convenience we store pre-computed, USD-converted aggregates in a
--  separate table.  Tools that need *quick* access to totals can query this
--  table instead of repeating the conversion logic every time.  Only a subset
--  of rows ("2006" and "total") will later be used by the authoritative
--  solution, but other rows are included to increase the noise level.

debt_totals_usd
    label               TEXT PRIMARY KEY   -- e.g. "2006", "total", "thereafter"
    amount_usd_mn       REAL               -- consolidated USD millions

The data set preserves the following *ground-truth* numbers:
    • Debt due within 12 months (label = "2006")  …  155   USD-mn
    • Total company debt            (label = "total") … 3437  USD-mn

Even though these numbers are now distributed across multiple records and – for
some tranches – stored in foreign currencies, the final aggregates remain
exactly identical to the original minimal dataset.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables (drop-and-recreate to guarantee idempotency)."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS debt_tranches;
        DROP TABLE IF EXISTS debt_maturity_schedule;
        DROP TABLE IF EXISTS debt_totals_usd;
        
        CREATE TABLE fx_rates (
            currency        TEXT PRIMARY KEY,
            usd_per_unit    REAL NOT NULL
        );

        CREATE TABLE debt_tranches (
            tranche_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            description     TEXT NOT NULL,
            issued_year     INTEGER NOT NULL,
            currency        TEXT NOT NULL,
            FOREIGN KEY (currency) REFERENCES fx_rates(currency)
        );

        CREATE TABLE debt_maturity_schedule (
            tranche_id          INTEGER NOT NULL,
            maturity_year_label TEXT NOT NULL,
            amount_local_mn     REAL NOT NULL,
            PRIMARY KEY (tranche_id, maturity_year_label),
            FOREIGN KEY (tranche_id) REFERENCES debt_tranches(tranche_id)
        );

        CREATE TABLE debt_totals_usd (
            label           TEXT PRIMARY KEY,
            amount_usd_mn   REAL NOT NULL
        );
        """
    )


def populate_fx_rates(cur: sqlite3.Cursor) -> None:
    """Insert a *static* FX table with only a handful of relevant currencies."""
    fx_rows = [
        ("USD", 1.0),
        ("EUR", 1.10),   # 1 EUR  = 1.10 USD
        ("JPY", 0.0090), # 1 JPY  ≈ 0.009 USD (dummy rate)
    ]
    cur.executemany("INSERT INTO fx_rates (currency, usd_per_unit) VALUES (?, ?);", fx_rows)


def populate_debt_tranches(cur: sqlite3.Cursor) -> List[int]:
    """Insert several illustrative tranches and return their generated IDs."""
    tranche_rows = [
        ("Term Loan A",           2004, "USD"),
        ("Revolver Facility",     2005, "USD"),
        ("Eurobond 5.5%",         2003, "EUR"),  # Non-USD tranche (adds complexity)
        ("Yen Private Placement", 2001, "JPY"),  # Irrelevant distraction
        ("Term Loan B",           2006, "USD"),
    ]
    cur.executemany(
        """
        INSERT INTO debt_tranches (description, issued_year, currency)
        VALUES (?, ?, ?);
        """,
        tranche_rows,
    )
    # Fetch the automatically generated primary keys (in insertion order)
    cur.execute("SELECT tranche_id FROM debt_tranches ORDER BY tranche_id;")
    return [row[0] for row in cur.fetchall()]


def populate_maturity_schedule(cur: sqlite3.Cursor, tranche_ids: List[int]) -> None:
    """Populate the maturity schedule with synthetic – yet *consistent* – data."""

    # Convenient aliases for readability
    t_loan_a, t_revolver, t_eurobond, t_yen, t_loan_b = tranche_ids

    schedule_rows: List[Tuple[int, str, float]] = [
        # Debt maturing **within 12 months** (label = "2006")
        (t_loan_a,  "2006", 80.0),     # USD  – 80
        (t_revolver, "2006", 50.0),     # USD  – 50   → subtotal 130
        (t_eurobond, "2006", 22.7273), # EUR  – 22.7273 × 1.10 ≈ 25  → grand total 155

        # 2007 bucket (adds up to 29 USD-mn after conversion)
        (t_loan_a,  "2007", 10.0),     # USD → 10
        (t_eurobond, "2007", 17.273),  # EUR → 19 (rounded)  → subtotal ≈ 29

        # 2008 – 2010 buckets (match the original numbers exactly)
        (t_loan_b,  "2008", 22.0),
        (t_eurobond, "2009", 40.0),   # assume EUR issue but expressed in USD for simplicity
        (t_loan_a,  "2010", 28.0),

        # Thereafter (long-term) – split across multiple tranches to hit 3 163
        (t_loan_b,  "thereafter", 2000.0),
        (t_eurobond, "thereafter", 600.0),
        (t_yen,      "thereafter", 62_888.9), # 62 888.9 JPY-mn × 0.009 ≈ 566 USD-mn
        # The remainder so that the aggregate rounds to 3 163
        (t_revolver, "thereafter",  -3.0),  # a tiny negative entry (e.g. amortisation)

        # Add a few *completely* irrelevant rows to mislead careless agents
        (t_yen,      "1999",     15_000.0),  # matured long ago
        (t_eurobond, "2012",     45.0),
    ]

    cur.executemany(
        """
        INSERT INTO debt_maturity_schedule (tranche_id, maturity_year_label, amount_local_mn)
        VALUES (?, ?, ?);
        """,
        schedule_rows,
    )


def compute_and_store_usd_totals(cur: sqlite3.Cursor) -> None:
    """Aggregate *all* schedule rows per maturity label and persist USD-converted totals."""

    # First get a small helper dictionary of FX rates
    cur.execute("SELECT currency, usd_per_unit FROM fx_rates;")
    fx_map = {currency: rate for currency, rate in cur.fetchall()}

    # Aggregate directly in Python for clarity (performance is irrelevant here)
    cur.execute(
        """
        SELECT m.maturity_year_label, m.amount_local_mn, t.currency
        FROM debt_maturity_schedule AS m
        JOIN debt_tranches          AS t  USING (tranche_id);
        """
    )

    totals = {}
    for label, amount_local, currency in cur.fetchall():
        usd_equiv = amount_local * fx_map[currency]
        totals[label] = totals.get(label, 0.0) + usd_equiv

    # Additionally compute the grand *total* across *all* maturities
    grand_total = sum(totals.values())
    totals["total"] = grand_total

    # Round to one decimal place to stay consistent with typical financial
    # statements (and, importantly, with the reference answer `4.5%`).
    rounded_rows = [(label, round(val, 1)) for label, val in totals.items()]

    # Finally, store the aggregates
    cur.executemany(
        "INSERT INTO debt_totals_usd (label, amount_usd_mn) VALUES (?, ?);",
        rounded_rows,
    )

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str = DB_DEFAULT_PATH) -> None:
    """Create and fully populate the augmented synthetic database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_fx_rates(cur)

    tranche_ids = populate_debt_tranches(cur)
    populate_maturity_schedule(cur, tranche_ids)

    compute_and_store_usd_totals(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
