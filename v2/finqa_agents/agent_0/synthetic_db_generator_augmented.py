import argparse
import os
import sqlite3
from datetime import date

"""
Augmented Synthetic DB Generator
================================
This script builds a more elaborate SQLite database than the one used in the
basic environment.  The schema is intentionally richer so that an agent must
reason over multiple tables (via the high-level tools) to obtain the required
figure – the change in annual interest expense for fiscal-year 2009 when
3-month LIBOR moves by 100 basis points.

Schema overview
---------------
 1. libor_shift_basis
        shift_bp INTEGER PRIMARY KEY       – magnitude of LIBOR move (basis pts)
        narrative TEXT                     – human-readable description

 2. interest_expense_impact
        fiscal_year INTEGER               – e.g., 2009
        shift_bp INTEGER                  – FK → libor_shift_basis.shift_bp
        impact_millions REAL              – Δ interest expense (USD, millions)
        PRIMARY KEY (fiscal_year, shift_bp)

 3. fx_currencies             (decoy table – not needed for the answer)
 4. fx_forward_contracts      (decoy table – not needed for the answer)

Only tables (1) and (2) are required to derive the answer, but the extra tables
add noise/complexity to test an agent’s tool-selection and reasoning.
"""

def build_database(db_path: str) -> None:  # noqa: D401
    """Create a fresh SQLite DB at *db_path* with the augmented schema and data."""

    # Always start clean
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    ###########################################################################
    # 1️⃣  Core tables that matter for the solution
    ###########################################################################

    cur.execute(
        """
        CREATE TABLE libor_shift_basis (
            shift_bp    INTEGER PRIMARY KEY,
            narrative   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_expense_impact (
            fiscal_year      INTEGER,
            shift_bp         INTEGER,
            impact_millions  REAL,
            PRIMARY KEY (fiscal_year, shift_bp),
            FOREIGN KEY (shift_bp) REFERENCES libor_shift_basis(shift_bp)
        );
        """
    )

    # Populate libor_shift_basis with a few potential moves (incl. distractions)
    libor_rows = [
        (50,  "LIBOR increases by 50 bps"),
        (75,  "LIBOR increases by 75 bps"),
        (100, "LIBOR increases by 100 bps"),
        (150, "LIBOR increases by 150 bps"),
    ]
    cur.executemany("INSERT INTO libor_shift_basis VALUES (?, ?)", libor_rows)

    # Populate interest_expense_impact – include correct value + several decoys
    impact_rows = [
        # Fiscal-year 2009 (needed row + decoys for other shifts)
        (2009, 50,  1.9),   # half of 3.8 – plausible but not the answer
        (2009, 75,  2.85),  # decoy
        (2009, 100, 3.8),   # <-- correct cell for the question
        (2009, 150, 5.7),   # decoy

        # Fiscal-year 2008 (complete but irrelevant for the final answer)
        (2008, 50,  1.75),
        (2008, 100, 3.5),
        (2008, 150, 5.25),

        # Fiscal-year 2010 (forward-looking numbers – more noise)
        (2010, 100, 4.0),
    ]
    cur.executemany("INSERT INTO interest_expense_impact VALUES (?,?,?)", impact_rows)

    ###########################################################################
    # 2️⃣  Additional distraction tables (not used in answer derivation)
    ###########################################################################

    cur.execute(
        """
        CREATE TABLE fx_currencies (
            code        TEXT PRIMARY KEY,
            country     TEXT,
            vol_rating  TEXT  -- arbitrary metric to add noise
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fx_forward_contracts (
            contract_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            currency_code    TEXT,
            notional_usd     REAL,
            settlement_date  TEXT,
            fair_value_usd   REAL,
            FOREIGN KEY (currency_code) REFERENCES fx_currencies(code)
        );
        """
    )

    fx_rows = [
        ("EUR", "Eurozone", "High"),
        ("GBP", "United Kingdom", "Medium"),
        ("JPY", "Japan", "Low"),
    ]
    cur.executemany("INSERT INTO fx_currencies VALUES (?,?,?)", fx_rows)

    fx_contract_rows = [
        ("EUR", 25_000_000, str(date(2009, 12, 31)), 6_427),
        ("EUR", 25_000_000, str(date(2009, 12, 31)), -6_781),
        ("JPY", 15_000_000, str(date(2008, 11, 1)), -23_158),
    ]
    cur.executemany(
        "INSERT INTO fx_forward_contracts (currency_code, notional_usd, settlement_date, fair_value_usd) VALUES (?,?,?,?)",
        fx_contract_rows,
    )

    ###########################################################################
    # Finalise
    ###########################################################################

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for the financial scenario"
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path of the SQLite DB to create"
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
