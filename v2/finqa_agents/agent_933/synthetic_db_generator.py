import argparse
import sqlite3


def create_database(db_path: str):
    """Create a minimal sqlite database that contains exactly the information
    needed to compute the percentage of total floor space that belongs to the
    Aeronautics business segment.
    """

    # Connect (will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script can be re-run idempotently
    cur.execute("DROP TABLE IF EXISTS floor_space_by_segment")

    # Create the schema
    cur.execute(
        """
        CREATE TABLE floor_space_by_segment (
            segment TEXT PRIMARY KEY,
            owned   REAL NOT NULL,
            leased  REAL NOT NULL,
            gov_owned REAL NOT NULL, -- U.S. government-owned space
            total   REAL NOT NULL
        );
        """
    )

    # Data (values are in millions of square feet as taken from the scenario table)
    rows = [
        ("aeronautics",                              5.8, 2.7, 14.2, 22.7),
        ("information systems & global solutions",   2.5, 5.7, 0.0, 8.2),
        ("missiles and fire control",                4.2, 5.1, 1.3, 10.6),
        ("mission systems and training",             5.8, 5.3, 0.4, 11.5),
        ("space systems",                            8.5, 1.6, 7.9, 18.0),
        ("corporate activities",                     3.0, 0.9, 0.0, 3.9)
    ]

    cur.executemany(
        """
        INSERT INTO floor_space_by_segment (segment, owned, leased, gov_owned, total)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for floor-space scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
