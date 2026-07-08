import argparse
import sqlite3
from pathlib import Path


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that stores each capital component used to build Basel III Tier 1 Common
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            component TEXT UNIQUE NOT NULL,
            amount_millions INTEGER NOT NULL
        );
        """
    )

    # Table that stores different Basel capital ratios (percent values)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS basel_ratios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            approach TEXT UNIQUE NOT NULL,
            ratio_pct REAL NOT NULL
        );
        """
    )

    # Table that stores risk-weighted-asset figures (in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS risk_weighted_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            approach TEXT UNIQUE NOT NULL,
            rwa_millions INTEGER NOT NULL
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert capital components (all figures expressed in millions)
    capital_rows = [
        ("Tier1Common_Basel1", 148_887),
        ("AOCI_Adjustment", 1_474),
        ("Addback_Basel1_Deductions", 1_780),
        ("Deferred_Tax_Asset_Deduction", -741),
        ("Other_Adjustments", -198),
        ("Tier1Common_Basel3", 151_202),  # presented directly in the table for convenience
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO capital_components (component, amount_millions) VALUES (?, ?);",
        capital_rows,
    )

    # Insert Basel ratios (percent values)
    ratio_rows = [
        ("Basel3_Standardised", 9.4),
        ("Basel3_Advanced", 9.5),
        ("Minimum_Requirement", 6.5),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO basel_ratios (approach, ratio_pct) VALUES (?, ?);",
        ratio_rows,
    )

    # Insert RWA data (in millions)
    rwa_rows = [
        ("Basel3_Advanced", 1_590_873),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO risk_weighted_assets (approach, rwa_millions) VALUES (?, ?);",
        rwa_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for Basel III capital question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()