import argparse
import sqlite3


def create_acquisitions_table(conn):
    cur = conn.cursor()
    # Remove the table if it already exists so that the generator is idempotent
    cur.execute("DROP TABLE IF EXISTS acquisitions")

    # Basic structure sufficient to compute the percentage asked in the task
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_date TEXT,          -- ISO-8601 date string (YYYY-MM-DD)
            segment TEXT,                   -- Business segment responsible for the acquisition
            target TEXT,                    -- Name of the acquired company
            purchase_price_million REAL,    -- Total purchase consideration (in millions USD)
            net_tangible_assets_million REAL -- Net tangible assets acquired (in millions USD)
        )
        """
    )
    conn.commit()


def populate_sample_data(conn):
    """Insert a handful of realistic rows. Only the first one is needed for the
    target question, the rest are distractors / extra context."""

    acquisitions = [
        # Data relevant to the question
        (
            "2005-12-20",   # acquisition_date
            "Commercial",   # segment
            "CorpHealth",   # target
            54.2,            # purchase_price_million
            6.0              # net_tangible_assets_million
        ),
        # Additional rows (not required to answer the question but helpful for realism)
        (
            "2005-02-16",
            "Government",
            "CarePlus",
            444.9,
            53.292  # extracted from scenario ($53,292k)
        ),
        (
            "2006-01-15",
            "Commercial",
            "CHA Health",
            60.0,
            None    # Allocation still in progress; value unknown
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO acquisitions (
            acquisition_date,
            segment,
            target,
            purchase_price_million,
            net_tangible_assets_million
        ) VALUES (?,?,?,?,?)
        """,
        acquisitions,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_acquisitions_table(conn)
        populate_sample_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()