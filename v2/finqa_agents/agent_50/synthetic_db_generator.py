import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create SQLite database modeling stock amounts before and after Visa's true-up."""

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if already exists for idempotency during repeated tests
    cur.execute("DROP TABLE IF EXISTS stock_true_up")

    # Create table that stores the share amounts pre- and post-true-up
    cur.execute(
        """
        CREATE TABLE stock_true_up (
            class_name       TEXT PRIMARY KEY,
            pre_true_up      INTEGER NOT NULL,
            post_true_up     INTEGER NOT NULL
        )
        """
    )

    # Populate the table with the figures extracted from the scenario
    data = [
        ("class usa", 426_390_481, 400_251_872),
        ("class eu (series i)", 62_213_201, 62_213_201),
        ("class eu (series ii)", 27_904_464, 27_904_464),
        ("class eu (series iii)",     549_587,    549_587),
        ("class canada", 22_034_685, 21_595_528),
        ("class ap",    119_100_481, 141_780_635),
        ("class lac",    80_137_915,  85_835_549),
        ("class cemea",  36_749_698,  34_949_123),
    ]

    cur.executemany(
        "INSERT INTO stock_true_up (class_name, pre_true_up, post_true_up) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for Visa true-up scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
