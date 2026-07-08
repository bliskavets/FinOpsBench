import argparse
import sqlite3


def create_database(db_path: str):
    """Create and populate the synthetic finance database with the minimal
    structure necessary to answer the question about the share of consolidated
    communities among all communities.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Start fresh every time to keep reproducibility when the script is re-run
    cur.execute("DROP TABLE IF EXISTS community_summary")

    # A very small schema – only what is required for the question
    cur.execute(
        """
        CREATE TABLE community_summary (
            category TEXT PRIMARY KEY,    -- e.g. consolidated, total, etc.
            communities INTEGER NOT NULL, -- number of communities
            units       INTEGER           -- number of units (irrelevant for the question)
        )
        """
    )

    # The figures are taken from the scenario’s table snippet
    rows = [
        ("consolidated",   303, 100595),
        ("unconsolidated", 1,   269),
        ("total",          304, 100864),
    ]
    cur.executemany(
        "INSERT INTO community_summary (category, communities, units) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()