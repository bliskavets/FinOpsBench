import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py

This *augmented* version of the synthetic-database generator deliberately
splits the relevant data across several related tables and sprinkles in
irrelevant / misleading rows so that an agent must perform additional
reasoning steps (joins, filters, etc.) to uncover the facts that matter for
answering the target question:

    "In 2011, what percentage of common stocks were issued from treasury
     stock from stock-option activity?"

Schema overview
---------------
1. share_classes
   • share_class_id   (PK)
   • share_class_name ('common', 'preferred', …)

2. authorized_shares
   • fiscal_year
   • share_class_id   (FK → share_classes)
   • category         (e.g. 'equity_compensation_future_issuance')
   • shares           (INTEGER)
   (composite PK: fiscal_year, share_class_id, category)

3. treasury_activity
   • activity_id      (PK AUTOINCREMENT)
   • fiscal_year
   • activity_type    ('stock_option_exercise', 'share_buyback', …)
   • share_class_id   (FK → share_classes)
   • shares_affected  (INTEGER – positive when shares *leave* treasury)
   • notes            (TEXT)

4. equity_compensation  ← legacy table kept only as a decoy.  Some values
                         intentionally conflict with the authoritative
                         data above.

Only a handful of rows are *required* to compute the correct answer; the
rest create noise so that multi-hop tool usage is necessary.
"""

###############################################################################
# Helper – build DB
###############################################################################

def build_database(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. share_classes
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_classes (
            share_class_id   INTEGER PRIMARY KEY,
            share_class_name TEXT UNIQUE NOT NULL
        );
        """
    )

    share_classes = [
        (1, "common"),
        (2, "preferred"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO share_classes (share_class_id, share_class_name) VALUES (?, ?);",
        share_classes,
    )

    # ------------------------------------------------------------------
    # 2. authorized_shares
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS authorized_shares (
            fiscal_year    INTEGER NOT NULL,
            share_class_id INTEGER NOT NULL,
            category       TEXT NOT NULL,
            shares         INTEGER NOT NULL,
            PRIMARY KEY (fiscal_year, share_class_id, category),
            FOREIGN KEY (share_class_id) REFERENCES share_classes (share_class_id)
        );
        """
    )

    needed_row = (2011, 1, "equity_compensation_future_issuance", 35304422)

    random_authorizations = [
        (2011, 1, "employee_stock_purchase_plan", 2_500_000),
        (2011, 2, "equity_compensation_future_issuance", 5_000_000),
        (2010, 1, "equity_compensation_future_issuance", 33_250_000),
        (2009, 1, "equity_compensation_future_issuance", 32_500_000),
        (2012, 1, "equity_compensation_future_issuance", 36_500_000),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO authorized_shares (fiscal_year, share_class_id, category, shares) VALUES (?, ?, ?, ?);",
        [needed_row] + random_authorizations,
    )

    # ------------------------------------------------------------------
    # 3. treasury_activity
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS treasury_activity (
            activity_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER NOT NULL,
            activity_type   TEXT NOT NULL,
            share_class_id  INTEGER NOT NULL,
            shares_affected INTEGER NOT NULL,
            notes           TEXT,
            FOREIGN KEY (share_class_id) REFERENCES share_classes (share_class_id)
        );
        """
    )

    real_activity = (
        2011,
        "stock_option_exercise",
        1,      # common shares
        731_336,
        "Issued from treasury stock upon option exercises during the year",
    )

    extra_activities = [
        (2011, "share_buyback",         1, -1_200_000, "Open-market repurchases"),
        (2011, "dividend_reinvestment", 1,    180_000, "DRIP"),
        (2010, "stock_option_exercise", 1,    710_000, "Prior-year option exercises"),
        (2011, "stock_option_exercise", 2,     45_000, "Preferred-class options"),
        (2012, "stock_option_exercise", 1,    800_000, "Next-year option exercises"),
    ]

    cur.executemany(
        """
        INSERT INTO treasury_activity (fiscal_year, activity_type, share_class_id, shares_affected, notes)
        VALUES (?, ?, ?, ?, ?);
        """,
        [real_activity] + extra_activities,
    )

    # ------------------------------------------------------------------
    # 4. Legacy decoy table: equity_compensation
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_compensation (
            fiscal_year INTEGER PRIMARY KEY,
            total_authorized_shares     INTEGER NOT NULL,
            shares_available_next_year  INTEGER NOT NULL,
            shares_issued_from_treasury INTEGER NOT NULL
        );
        """
    )

    legacy_rows = [
        (2009, 32_000_000, 31_000_000, 640_000),
        (2010, 33_000_000, 32_000_000, 705_000),
        # <- **Intentionally wrong numbers for 2011**
        (2011, 34_000_000, 33_000_000, 600_000),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO equity_compensation VALUES (?, ?, ?, ?);",
        legacy_rows,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
