import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator produces a significantly richer SQLite database than
its minimal predecessor.  The goal is to lengthen the reasoning chain an agent
has to traverse while *still* keeping the correct answer derivable.

Key design choices that add complexity:
  • Multiple companies are present – only one (Applied Materials, ticker AMAT)
    is relevant to the final answer.
  • Dividend information is now split across two granular tables and is
    additionally accompanied by unrelated financial data that can act as
    distractors (share-repurchases, stock-splits, etc.).
  • All monetary columns carry a *currency* tag to allow for potential
    multi-currency rows (again a distraction; all AMAT figures are in USD).

Schema overview (summary):
  companies
  ---------
  • company_id   INTEGER  PK
  • name         TEXT     (e.g. "Applied Materials Inc.")
  • ticker       TEXT

  dividend_payments              # Total cash actually *paid* per FY
  ------------------
  • id            INTEGER  PK
  • company_id    INTEGER  FK → companies.company_id
  • fiscal_year   INTEGER
  • total_paid_million REAL   -- amount *in the stated currency*
  • currency      TEXT        -- 'USD', 'EUR', etc.

  dividend_declarations          # Per-share amounts *declared* per quarter
  ----------------------
  • id            INTEGER  PK
  • company_id    INTEGER  FK → companies.company_id
  • fiscal_year   INTEGER
  • quarter       INTEGER  (1-4)
  • dividend_per_share REAL  -- in the stated currency
  • currency      TEXT

  # --- Distractor tables (not needed for the correct plan) ---
  share_repurchases
  stock_splits
  stock_prices_daily

Only the first three tables are required for computing the 2013 outstanding
share count, yet the presence of extra tables and extra rows forces an agent to
navigate a noisier environment.
"""

###############################################################################
# Helpers – create schema & populate data
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop any prior incarnation (idempotency during re-runs)
    cur.executescript(
        """
        DROP TABLE IF EXISTS stock_prices_daily;
        DROP TABLE IF EXISTS stock_splits;
        DROP TABLE IF EXISTS share_repurchases;
        DROP TABLE IF EXISTS dividend_declarations;
        DROP TABLE IF EXISTS dividend_payments;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Core tables -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            ticker     TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_payments (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id         INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            total_paid_million REAL    NOT NULL,
            currency           TEXT    NOT NULL,
            UNIQUE(company_id, fiscal_year),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_declarations (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id         INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            quarter            INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            dividend_per_share REAL    NOT NULL,
            currency           TEXT    NOT NULL,
            UNIQUE(company_id, fiscal_year, quarter),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    # Distractor tables -----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_repurchases (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            amount_million REAL    NOT NULL,
            currency       TEXT    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_splits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            split_date  TEXT    NOT NULL,   -- ISO YYYY-MM-DD
            ratio       REAL    NOT NULL,   -- e.g. 2.0 for 2-for-1
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_prices_daily (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            trade_date  TEXT    NOT NULL,   -- ISO date
            close_price REAL    NOT NULL,
            currency    TEXT    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Insert companies
    # ------------------------------------------------------------------
    companies = [
        (1, "Applied Materials Inc.", "AMAT"),
        (2, "Intel Corporation", "INTC"),
        (3, "NVIDIA Corporation", "NVDA"),
    ]
    cur.executemany("INSERT INTO companies (company_id, name, ticker) VALUES (?, ?, ?);", companies)

    # ------------------------------------------------------------------
    # Insert dividend *payments*  (totals per fiscal year)
    # ------------------------------------------------------------------
    dividend_payments_rows = [
        # company_id, fiscal_year, total_paid_million, currency
        # -- Applied Materials (company_id = 1)
        (1, 2015, 487.0, "USD"),
        (1, 2014, 485.0, "USD"),
        (1, 2013, 456.0, "USD"),
        # -- Intel (distractor numbers)
        (2, 2015, 4548.0, "USD"),
        (2, 2014, 4461.0, "USD"),
        (2, 2013, 4532.0, "USD"),
        # -- NVIDIA (distractor numbers, note EUR currency to confuse)
        (3, 2015, 325.0, "EUR"),
        (3, 2014, 298.0, "EUR"),
        (3, 2013, 285.0, "EUR"),
    ]
    cur.executemany(
        """
        INSERT INTO dividend_payments (company_id, fiscal_year, total_paid_million, currency)
        VALUES (?, ?, ?, ?);
        """,
        dividend_payments_rows,
    )

    # ------------------------------------------------------------------
    # Insert dividend *declarations*  (per-share, per quarter)
    # ------------------------------------------------------------------
    declarations_rows = []

    # --- Applied Materials (AMAT) ------------------------------------------------
    # FY-2013 → Q1-Q3: 0.10  |  Q4: 0.09
    for q in (1, 2, 3):
        declarations_rows.append((1, 2013, q, 0.10, "USD"))
    declarations_rows.append((1, 2013, 4, 0.09, "USD"))

    # FY-2014 → four quarters × 0.10
    for q in range(1, 5):
        declarations_rows.append((1, 2014, q, 0.10, "USD"))

    # FY-2015 → four quarters × 0.10
    for q in range(1, 5):
        declarations_rows.append((1, 2015, q, 0.10, "USD"))

    # --- Intel (INTC) – distractor ------------------------------------------------
    for fy, per_share in [(2013, 0.90), (2014, 0.92), (2015, 0.96)]:
        for q in range(1, 5):
            declarations_rows.append((2, fy, q, per_share / 4.0, "USD"))

    # --- NVIDIA (NVDA) – distractor, different currency ---------------------------
    for fy, per_share in [(2013, 0.25), (2014, 0.34), (2015, 0.40)]:
        for q in range(1, 5):
            declarations_rows.append((3, fy, q, per_share / 4.0, "EUR"))

    cur.executemany(
        """
        INSERT INTO dividend_declarations (company_id, fiscal_year, quarter, dividend_per_share, currency)
        VALUES (?, ?, ?, ?, ?);
        """,
        declarations_rows,
    )

    # ------------------------------------------------------------------
    # Populate *distractor* tables with synthetic noise
    # ------------------------------------------------------------------
    share_repurchases_rows = [
        # (company_id, fiscal_year, amount_million, currency)
        (1, 2015, 1500.0, "USD"),
        (2, 2015, 4000.0, "USD"),
        (3, 2015, 800.0, "EUR"),
    ]
    cur.executemany(
        "INSERT INTO share_repurchases (company_id, fiscal_year, amount_million, currency) VALUES (?, ?, ?, ?);",
        share_repurchases_rows,
    )

    stock_splits_rows = [
        # (company_id, split_date, ratio)
        (2, "2014-07-15", 2.0),
    ]
    cur.executemany(
        "INSERT INTO stock_splits (company_id, split_date, ratio) VALUES (?, ?, ?);",
        stock_splits_rows,
    )

    # A very small sample for daily prices (distractor)
    stock_prices_rows = [
        # (company_id, trade_date, close_price, currency)
        (1, "2015-10-26", 15.02, "USD"),
        (2, "2015-10-26", 33.11, "USD"),
        (3, "2015-10-26", 20.45, "EUR"),
    ]
    cur.executemany(
        "INSERT INTO stock_prices_daily (company_id, trade_date, close_price, currency) VALUES (?, ?, ?, ?);",
        stock_prices_rows,
    )

    conn.commit()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (will be overwritten if exists).",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure clean slate

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic finance DB created → {db_path}")


if __name__ == "__main__":
    main()
