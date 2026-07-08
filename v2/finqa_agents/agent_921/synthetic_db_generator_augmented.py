import argparse
import sqlite3
from pathlib import Path
import random

# --------------------------------------------------------------------------------------
# Augmented synthetic finance database generator
# --------------------------------------------------------------------------------------
# The goal of this augmented generator is to introduce a significantly richer schema
# and a lot more data that *looks* relevant but is, in fact, a distraction for the
# concrete question that needs to be answered (percentage of 2016 capital-lease cash
# flows versus total capital-lease minimum payments).
#
# The new design separates information into normalised tables and adds two additional
# lease categories ("operating_lease" and "finance_lease") plus unrelated debt tables.
# Only the rows that belong to the "capital_lease" category are ultimately relevant,
# yet the agent must navigate through indirection (IDs → joins) to isolate them.
# --------------------------------------------------------------------------------------

CAPITAL_LEASE_SCHEDULE = {
    "2012": 84_715,
    "2013": 77_893,
    "2014": 76_296,
    "2015": 75_970,
    "2016": 75_970,
    "thereafter": 314_269,
}
TOTAL_MIN_PYMTS_CAPITAL = 705_113

# Generate noisy / decoy data for two extra lease categories so that the DB is not
# trivially simple.
YEARS_STANDARD = ["2012", "2013", "2014", "2015", "2016", "2017", "2018", "thereafter"]

random.seed(42)  # deterministic fake numbers for reproducibility

OPERATING_LEASE_SCHEDULE = {year: random.randint(10_000, 40_000) for year in YEARS_STANDARD}
FINANCE_LEASE_SCHEDULE = {year: random.randint(5_000, 25_000) for year in YEARS_STANDARD}
TOTAL_MIN_PYMTS_OPERATING = sum(OPERATING_LEASE_SCHEDULE.values())
TOTAL_MIN_PYMTS_FINANCE = sum(FINANCE_LEASE_SCHEDULE.values())

# Unrelated table – future long-term debt maturities (complete distraction)
DEBT_MATURITIES = {
    "2012": 150_000,
    "2013": 200_000,
    "2014": 250_000,
    "2015": 300_000,
    "2016": 350_000,
    "thereafter": 1_200_000,
}


def _create_schema(cur: sqlite3.Cursor):
    """Create all tables required for the augmented environment."""

    # Reference tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            label     TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_categories (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL
        );
        """
    )

    # Main fact table for lease cash flows (one row per (category, year))
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payment_schedule (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            amount_thous  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES lease_categories(id),
            FOREIGN KEY (year_id)     REFERENCES years(id)
        );
        """
    )

    # Summary metrics per category (e.g., total minimum payments, executory costs)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_totals (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            metric        TEXT NOT NULL,
            amount_thous  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES lease_categories(id)
        );
        """
    )

    # Completely unrelated table to increase schema noise
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            year        TEXT PRIMARY KEY,
            amount_thous INTEGER NOT NULL
        );
        """
    )


def _populate_reference_tables(cur: sqlite3.Cursor):
    """Insert rows into the reference tables (years, lease_categories)."""
    for year in YEARS_STANDARD:
        cur.execute("INSERT OR IGNORE INTO years (label) VALUES (?)", (year,))

    for cat in ("capital_lease", "operating_lease", "finance_lease"):
        cur.execute("INSERT OR IGNORE INTO lease_categories (name) VALUES (?)", (cat,))


def _get_year_id(cur: sqlite3.Cursor, label: str) -> int:
    cur.execute("SELECT id FROM years WHERE label = ?", (label,))
    return cur.fetchone()[0]


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM lease_categories WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _populate_lease_schedule(cur: sqlite3.Cursor):
    """Fill the lease_payment_schedule table for all three categories."""
    # Capital lease
    cap_cat_id = _get_category_id(cur, "capital_lease")
    for yr, amt in CAPITAL_LEASE_SCHEDULE.items():
        cur.execute(
            "INSERT INTO lease_payment_schedule (category_id, year_id, amount_thous) VALUES (?, ?, ?)",
            (cap_cat_id, _get_year_id(cur, yr), amt),
        )

    # Operating lease (decoy)
    op_cat_id = _get_category_id(cur, "operating_lease")
    for yr, amt in OPERATING_LEASE_SCHEDULE.items():
        cur.execute(
            "INSERT INTO lease_payment_schedule (category_id, year_id, amount_thous) VALUES (?, ?, ?)",
            (op_cat_id, _get_year_id(cur, yr), amt),
        )

    # Finance lease (decoy)
    fin_cat_id = _get_category_id(cur, "finance_lease")
    for yr, amt in FINANCE_LEASE_SCHEDULE.items():
        cur.execute(
            "INSERT INTO lease_payment_schedule (category_id, year_id, amount_thous) VALUES (?, ?, ?)",
            (fin_cat_id, _get_year_id(cur, yr), amt),
        )


def _populate_lease_totals(cur: sqlite3.Cursor):
    """Insert total minimum payments rows for each category."""
    cur.execute(
        "INSERT INTO lease_totals (category_id, metric, amount_thous) VALUES (?, ?, ?)",
        (_get_category_id(cur, "capital_lease"), "total_minimum_lease_payments", TOTAL_MIN_PYMTS_CAPITAL),
    )
    cur.execute(
        "INSERT INTO lease_totals (category_id, metric, amount_thous) VALUES (?, ?, ?)",
        (_get_category_id(cur, "operating_lease"), "total_minimum_lease_payments", TOTAL_MIN_PYMTS_OPERATING),
    )
    cur.execute(
        "INSERT INTO lease_totals (category_id, metric, amount_thous) VALUES (?, ?, ?)",
        (_get_category_id(cur, "finance_lease"), "total_minimum_lease_payments", TOTAL_MIN_PYMTS_FINANCE),
    )


def _populate_debt_maturities(cur: sqlite3.Cursor):
    for yr, amt in DEBT_MATURITIES.items():
        cur.execute("INSERT INTO debt_maturities (year, amount_thous) VALUES (?, ?)", (yr, amt))


def generate_augmented_database(db_path: Path):
    """Create a richer sqlite database with extra tables / rows / decoy data."""
    if db_path.exists():
        db_path.unlink()  # recreate fresh each time for deterministic behaviour

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Build schema
    _create_schema(cur)

    # Populate reference tables first
    _populate_reference_tables(cur)

    # Populate fact / summary / decoy tables
    _populate_lease_schedule(cur)
    _populate_lease_totals(cur)
    _populate_debt_maturities(cur)

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------------------
# Entry-point CLI
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the sqlite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    generate_augmented_database(db_path)


if __name__ == "__main__":
    main()
