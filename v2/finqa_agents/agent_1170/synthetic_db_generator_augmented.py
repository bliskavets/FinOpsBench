import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime

"""
Augmented synthetic database generator
-------------------------------------
This version substantially enriches the simple schema used in the first
iteration.  The goal is two-fold:
  1. Keep the *ground-truth* numbers that are necessary to answer the target
     question (total commercial mortgage securitisations for 2013 & 2012).
  2. Surround those numbers with realistic yet distracting data so an agent
     has to navigate multiple tables/relations instead of querying a single
     flat table.

Schema overview
===============
asset_category
    id              INTEGER  PK
    name            TEXT     UNIQUE  (canonical name, e.g. "Commercial Mortgages")
    description     TEXT

alias_map
    id              INTEGER  PK
    alias           TEXT     UNIQUE  (e.g. "CMBS", "comm mortgage")
    category_id     INTEGER  FK -> asset_category.id

securitization_amounts
    id              INTEGER  PK
    category_id     INTEGER  FK -> asset_category.id
    fiscal_year     INTEGER
    amount_mn       INTEGER   (amount in millions)

credit_performance   -- purely decorative, not required for the answer
    id              INTEGER  PK
    category_id     INTEGER  FK
    fiscal_year     INTEGER
    default_rate    REAL

collateralised_trades -- more noise
    id              INTEGER  PK
    trade_date      TEXT (ISO)
    category_id     INTEGER  FK
    notional_mn     INTEGER
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _ensure_dir(path: str):
    Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)


def _random_rate():
    """Return a random default rate between 0% and 10%."""
    return round(random.uniform(0, 10), 2)


def create_augmented_db(db_path: str):
    _ensure_dir(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any pre-existing artefacts so generator is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS collateralised_trades;
        DROP TABLE IF EXISTS credit_performance;
        DROP TABLE IF EXISTS securitization_amounts;
        DROP TABLE IF EXISTS alias_map;
        DROP TABLE IF EXISTS asset_category;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE asset_category (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            description  TEXT
        );

        CREATE TABLE alias_map (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            alias        TEXT UNIQUE NOT NULL,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_category(id)
        );

        CREATE TABLE securitization_amounts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            amount_mn    INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_category(id)
        );

        CREATE TABLE credit_performance (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id    INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            default_rate   REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_category(id)
        );

        CREATE TABLE collateralised_trades (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_date     TEXT NOT NULL,
            category_id    INTEGER NOT NULL,
            notional_mn    INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_category(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate core tables
    # ------------------------------------------------------------------
    categories = [
        ("Commercial Mortgages", "Loans secured on commercial real estate"),
        ("Residential Mortgages", "Loans secured on residential property"),
        ("Other Financial Assets", "Miscellaneous securitisable assets"),
        ("Collateralised Debt Obligations", "Structured finance obligations"),
        ("Auto Loans", "Loans for automobile purchases"),
    ]

    cur.executemany(
        "INSERT INTO asset_category (name, description) VALUES (?, ?)", categories
    )

    # Build a mapping from name -> id for convenience
    cur.execute("SELECT id, name FROM asset_category")
    cat_id_lookup = {name: cid for cid, name in cur.fetchall()}

    # Aliases to make retrieval less trivial
    alias_rows = [
        ("commercial mortgages", cat_id_lookup["Commercial Mortgages"]),
        ("comm mortgage", cat_id_lookup["Commercial Mortgages"]),
        ("CMBS", cat_id_lookup["Commercial Mortgages"]),
        ("residential mortgages", cat_id_lookup["Residential Mortgages"]),
        ("RMBS", cat_id_lookup["Residential Mortgages"]),
        ("other financial assets", cat_id_lookup["Other Financial Assets"]),
    ]
    cur.executemany(
        "INSERT INTO alias_map (alias, category_id) VALUES (?, ?)", alias_rows
    )

    # Definitive numbers – include noise for other years/assets
    securitisation_data = [
        # Commercial mortgages (critical for answer)
        (cat_id_lookup["Commercial Mortgages"], 2013, 6086),
        (cat_id_lookup["Commercial Mortgages"], 2012, 300),
        # Intentionally *omit* 2011 so an agent must reason why it's absent.
        # Add a decoy 2014 record.
        (cat_id_lookup["Commercial Mortgages"], 2014, 5120),

        # Residential mortgages
        (cat_id_lookup["Residential Mortgages"], 2013, 29772),
        (cat_id_lookup["Residential Mortgages"], 2012, 33755),
        (cat_id_lookup["Residential Mortgages"], 2011, 40131),

        # Other financial assets
        (cat_id_lookup["Other Financial Assets"], 2013, 2014),
        (cat_id_lookup["Other Financial Assets"], 2012, 2014),
        (cat_id_lookup["Other Financial Assets"], 2011, 269),

        # CDOs (noise)
        (cat_id_lookup["Collateralised Debt Obligations"], 2013, 8000),
        (cat_id_lookup["Collateralised Debt Obligations"], 2012, 7500),
    ]
    cur.executemany(
        "INSERT INTO securitization_amounts (category_id, fiscal_year, amount_mn) VALUES (?, ?, ?)",
        securitisation_data,
    )

    # Credit performance table – not needed for answer but makes DB richer
    credit_perf_rows = []
    for cat_name in cat_id_lookup:
        for yr in (2011, 2012, 2013, 2014):
            credit_perf_rows.append(
                (
                    cat_id_lookup[cat_name],
                    yr,
                    _random_rate(),
                )
            )
    cur.executemany(
        "INSERT INTO credit_performance (category_id, fiscal_year, default_rate) VALUES (?, ?, ?)",
        credit_perf_rows,
    )

    # Collateralised trades (noise)
    trades_rows = []
    today = datetime.utcnow().date()
    for _ in range(100):
        cat_choice = random.choice(list(cat_id_lookup.values()))
        random_days = random.randint(0, 365 * 5)
        trade_date = today.replace(year=today.year - random.randint(0, 5)).isoformat()
        notional = random.randint(100, 10000)
        trades_rows.append((trade_date, cat_choice, notional))
    cur.executemany(
        "INSERT INTO collateralised_trades (trade_date, category_id, notional_mn) VALUES (?, ?, ?)",
        trades_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()