import argparse
import os
import sqlite3


def create_database(db_path: str):
    """Create a synthetic SQLite database containing stock-option award information."""

    # Remove an existing DB with the same name so that repeated runs start cleanly
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    # The table models the summary of stock-option awards for a single
    # report date (2015-12-26).  Only the fields required to answer the
    # task are strictly necessary, but the remaining numeric columns are
    # included so that the DB looks realistic and can be extended later.
    cur.execute(
        """
        CREATE TABLE stock_option_awards (
            id                             INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date                    TEXT NOT NULL,
            category                       TEXT NOT NULL,   -- e.g. vested / expected_to_vest / total
            num_options_millions           REAL NOT NULL,   -- Number of options (in millions)
            weighted_avg_exercise_price    REAL,            -- $ value
            weighted_avg_remaining_years   REAL,            -- contractual term
            aggregate_intrinsic_millions   REAL             -- intrinsic value (in millions)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data for the task
    # ------------------------------------------------------------------
    seed_rows = [
        # report_date    category             num_options   w.a. price   w.a. years   intrinsic value
        ("2015-12-26",  "vested",            43.8,         21.07,       1.8,         609),
        ("2015-12-26",  "expected_to_vest",  9.6,          24.07,       4.1,         104),
        ("2015-12-26",  "total",             53.4,         21.61,       2.2,         713),
    ]

    cur.executemany(
        """
        INSERT INTO stock_option_awards (
            report_date,
            category,
            num_options_millions,
            weighted_avg_exercise_price,
            weighted_avg_remaining_years,
            aggregate_intrinsic_millions
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        seed_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
