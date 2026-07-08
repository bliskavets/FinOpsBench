import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Data used to build the augmented synthetic database.  
# All monetary amounts are expressed in *thousands* of U.S. dollars, exactly as reported
# in the disclosure that underlies the task.  Additional rows that are **not** required
# for the answer are purposely injected to create a more realistic – and noisy –
# environment for downstream agents.
# --------------------------------------------------------------------------------------

# Core disclosure years (needed for the answer)
CORE_FUTURE_PAYMENTS = {
    "2011": 257_971,
    "2012": 254_575,
    "2013": 251_268,
    "2014": 246_392,
    "2015": 238_035,
    # Special, non-year label
    "thereafter": 2_584_332,
}

# A few decoy / historical rows that should *not* matter for the question
DECOY_HISTORICAL_PAYMENTS = {
    "2008": 190_000,
    "2009": 195_500,
    "2010": 200_750,
}

# Aggregate total that ties to the disclosure (core future payments ONLY)
DISCLOSURE_TOTAL = 3_832_573  # thousands

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------


def _create_schema(cur: sqlite3.Cursor):
    """Create the set of tables that form the augmented schema."""

    # Main table holding *individual* rental-payment commitments on a per-label basis
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_payments_yearly (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT NOT NULL UNIQUE,   -- e.g. "2011", "thereafter"
            fiscal_year INTEGER,              -- null when label is non-numerical (e.g. "thereafter")
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Table enumerating *logical* reporting periods (e.g. "next_24_months", "five_year_window")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_name TEXT NOT NULL UNIQUE,
            description TEXT
        );
        """
    )

    # Bridge table linking a period to its constituent yearly rows
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS period_composition (
            period_id INTEGER NOT NULL,
            year_id   INTEGER NOT NULL,
            FOREIGN KEY (period_id) REFERENCES payment_periods(id),
            FOREIGN KEY (year_id)   REFERENCES rental_payments_yearly(id),
            PRIMARY KEY (period_id, year_id)
        );
        """
    )

    # A *summary* table that materialises selected aggregates for quick lookup.  It is
    # intentionally partial: not every conceivable period gets its own summary row.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rental_payment_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_name TEXT NOT NULL UNIQUE,
            total_amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Completely unrelated (distractor) table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            currency_code TEXT NOT NULL,
            rate REAL NOT NULL,
            as_of DATE NOT NULL
        );
        """
    )


# --------------------------------------------------------------------------------------
# Data population helpers
# --------------------------------------------------------------------------------------


def _populate_yearly_payments(cur: sqlite3.Cursor):
    """Insert both core and decoy yearly payment rows."""
    rows = []
    for label, amt in {**DECOY_HISTORICAL_PAYMENTS, **CORE_FUTURE_PAYMENTS}.items():
        try:
            fiscal_year = int(label) if label.isdigit() else None
        except ValueError:
            fiscal_year = None
        rows.append((label, fiscal_year, amt))

    cur.executemany(
        "INSERT OR REPLACE INTO rental_payments_yearly (year_label, fiscal_year, amount_thousands) VALUES (?, ?, ?);",
        rows,
    )


def _populate_periods_and_composition(cur: sqlite3.Cursor):
    """Create logical periods and link them to the underlying yearly rows."""

    # Fetch the IDs for 2011 and 2012 rows – these are required for the target period.
    cur.execute(
        "SELECT id FROM rental_payments_yearly WHERE year_label IN ('2011', '2012') ORDER BY year_label;"
    )
    year_ids_2011_2012 = [row[0] for row in cur.fetchall()]

    # 1) Insert the period definition for the *next 24 months*
    cur.execute(
        "INSERT OR REPLACE INTO payment_periods (period_name, description) VALUES (?, ?);",
        (
            "next_24_months",
            "Obligations falling due in fiscal years 2011 and 2012." ,
        ),
    )
    period_id = cur.lastrowid

    # 2) Build the bridge rows
    cur.executemany(
        "INSERT OR REPLACE INTO period_composition (period_id, year_id) VALUES (?, ?);",
        [(period_id, yid) for yid in year_ids_2011_2012],
    )

    # 3) Pre-compute and store the summary for this period – *this row is *not* mandatory*
    # for answering the question (because it can be derived by summing the components), but
    # its presence offers alternative tool-use trajectories.
    cur.execute(
        """
        SELECT SUM(amount_thousands) FROM rental_payments_yearly WHERE id IN (
            SELECT year_id FROM period_composition WHERE period_id = ?
        );
        """,
        (period_id,),
    )
    total_next_24 = cur.fetchone()[0]

    cur.execute(
        "INSERT OR REPLACE INTO rental_payment_summaries (period_name, total_amount_thousands) VALUES (?, ?);",
        ("next_24_months", total_next_24),
    )

    # Also store the *overall* future total so that agents have a shortcut if they want.
    cur.execute(
        "INSERT OR REPLACE INTO rental_payment_summaries (period_name, total_amount_thousands) VALUES (?, ?);",
        ("future_total", DISCLOSURE_TOTAL),
    )


def _populate_distractors(cur: sqlite3.Cursor):
    """Fill the FX table with random-looking data to increase schema complexity."""
    sample_fx_rows = [
        ("EUR", 1.09, "2023-12-31"),
        ("JPY", 0.0071, "2023-12-31"),
        ("GBP", 1.27, "2023-12-31"),
        ("MXN", 0.059, "2023-12-31"),
    ]
    cur.executemany(
        "INSERT INTO fx_rates (currency_code, rate, as_of) VALUES (?, ?, ?);",
        sample_fx_rows,
    )


# --------------------------------------------------------------------------------------
# Public entry point
# --------------------------------------------------------------------------------------


def create_augmented_database(db_path: str):
    """Build the SQLite database at the given path with the augmented schema."""
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_yearly_payments(cur)
    _populate_periods_and_composition(cur)
    _populate_distractors(cur)

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()