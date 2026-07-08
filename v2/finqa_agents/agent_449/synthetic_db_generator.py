import argparse
import sqlite3
from pathlib import Path

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table capturing year-over-year *changes* in Net-Income.  We keep
    # both the numeric amount and the textual direction to mimic how the
    # wording appears in the narrative paragraph ("increased", etc.).
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_income_changes (
            year              INTEGER PRIMARY KEY,
            change_direction  TEXT    NOT NULL,   -- "increase" | "decrease"
            change_amount     REAL    NOT NULL    -- absolute value, in millions USD
        );
        """
    )

    # ------------------------------------------------------------------
    # Table with Net-Revenue figures per year (in millions USD).
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year          INTEGER PRIMARY KEY,
            revenue_amt   REAL    NOT NULL        -- in millions USD
        );
        """
    )

    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Seed data for net_income_changes – the rows **not** specifically
    # required for the 2011 calculation are inserted as well so that the
    # DB does not look tailor-made for a single query.
    rows_income = [
        (2009, "increase", 123.7),   # synthetic distractor
        (2010, "decrease", 1.4),
        (2011, "increase", 242.5),   # <- needed for the answer
        (2012, "increase", 35.1),    # another distractor
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO net_income_changes VALUES (?, ?, ?);",
        rows_income,
    )

    # Seed data for net_revenue
    rows_revenue = [
        (2009, 1010.2),  # synthetic
        (2010, 1043.7),
        (2011, 886.2),   # <- needed
        (2012, 915.8),   # synthetic
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO net_revenue VALUES (?, ?);",
        rows_revenue,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    # Ensure the directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # regenerate from scratch each time

    with sqlite3.connect(db_path) as conn:
        build_schema(conn)
        populate_seed_data(conn)

    print(f"Synthetic DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
