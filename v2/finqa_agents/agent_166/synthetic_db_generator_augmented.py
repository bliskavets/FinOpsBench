import argparse
import sqlite3
import random

"""synthetic_db_generator_augmented.py

This generator builds a more elaborate SQLite database than the minimal one.
The idea is to make the information required to compute the percentage change
in Redeemable Non-controlling Interests (RNCI) harder to discover – the agent
must navigate through two tables instead of one and ignore plenty of decoy
information.

Schema created
--------------
1. reports
   - report_id INTEGER PRIMARY KEY AUTOINCREMENT
   - year       INTEGER  (e.g. 2009)
   - report_type TEXT    (e.g. 'annual', 'quarter_Q4', ...)

2. balance_sheet_items
   - report_id  INTEGER  (FK to reports.report_id)
   - item_name  TEXT     (e.g. 'cash_and_equivalents', 'redeemable_noncontrolling_interests')
   - amount_usd INTEGER  (whole-dollar figure)

3. income_statement_items  (pure distraction, never needed)
   - report_id  INTEGER
   - item_name  TEXT
   - amount_usd INTEGER
"""

# ----------------------------------------------------------------------------
# Helper for populating decoy items
# ----------------------------------------------------------------------------

def random_amount(low: int = 10_000, high: int = 5_000_000) -> int:
    """Return a random integer dollar amount between *low* and *high*."""
    return random.randint(low, high)


# ----------------------------------------------------------------------------
# Core generator
# ----------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop if exist (idempotent)
    cur.execute("DROP TABLE IF EXISTS balance_sheet_items")
    cur.execute("DROP TABLE IF EXISTS income_statement_items")
    cur.execute("DROP TABLE IF EXISTS reports")

    # Create tables
    cur.execute(
        """
        CREATE TABLE reports (
            report_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            report_type TEXT    NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE balance_sheet_items (
            report_id   INTEGER NOT NULL,
            item_name   TEXT    NOT NULL,
            amount_usd  INTEGER NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(report_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE income_statement_items (
            report_id  INTEGER NOT NULL,
            item_name  TEXT    NOT NULL,
            amount_usd INTEGER NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(report_id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate reports for several years & types (both relevant and decoy)
    # ------------------------------------------------------------------
    YEARS = [2007, 2008, 2009, 2010, 2011]
    REPORT_TYPES = [
        "annual",          # <-- the one actually needed
        "quarter_Q4",      # decoy
        "quarter_Q3",      # more noise
    ]

    report_ids = {}
    for yr in YEARS:
        for rtype in REPORT_TYPES:
            cur.execute("INSERT INTO reports (year, report_type) VALUES (?, ?)", (yr, rtype))
            rid = cur.lastrowid
            report_ids[(yr, rtype)] = rid

    # ------------------------------------------------------------------
    # Embed the real RNCI balances in the ANNUAL reports only.
    # For other report types we inject unrelated (decoy) values.
    # ------------------------------------------------------------------
    true_balances = {
        2008: 1_177_978,
        2009: 1_251_628,
        2010: 1_327_974,
    }

    for (yr, rtype), rid in report_ids.items():
        # Standard balance-sheet line items we will always insert
        standard_items = [
            ("cash_and_equivalents", random_amount()),
            ("total_assets", random_amount(1_000_000, 10_000_000)),
            ("total_liabilities", random_amount(500_000, 8_000_000)),
        ]
        cur.executemany(
            "INSERT INTO balance_sheet_items (report_id, item_name, amount_usd) VALUES (?, ?, ?)",
            [(rid, name, amt) for name, amt in standard_items],
        )

        # Add the Redeemable NCI line – true value ONLY for annual, random otherwise
        if rtype == "annual" and yr in true_balances:
            amount = true_balances[yr]
        else:
            amount = random_amount(100_000, 2_000_000)  # decoy value
        cur.execute(
            "INSERT INTO balance_sheet_items (report_id, item_name, amount_usd) VALUES (?, ?, ?)",
            (rid, "redeemable_noncontrolling_interests", amount),
        )

        # Populate income_statement_items purely as noise
        income_items = [
            ("revenue", random_amount(1_000_000, 20_000_000)),
            ("net_income", random_amount(10_000, 500_000)),
        ]
        cur.executemany(
            "INSERT INTO income_statement_items (report_id, item_name, amount_usd) VALUES (?, ?, ?)",
            [(rid, name, amt) for name, amt in income_items],
        )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
