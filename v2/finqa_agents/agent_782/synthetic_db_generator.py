import argparse
import sqlite3
from pathlib import Path

def create_database(path: str):
    """Create a SQLite database representing Kilimanjaro catastrophe-bond note issuances."""
    # Ensure parent directory exists
    Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS note_issuances")

    # Create schema
    cur.execute(
        """
        CREATE TABLE note_issuances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer          TEXT NOT NULL,
            issue_date      TEXT NOT NULL,          -- ISO date YYYY-MM-DD
            value_thousand  INTEGER NOT NULL,       -- Dollar value expressed in thousands
            series          TEXT                    -- Series name / identifier
        )
        """
    )

    # Insert synthetic data based on the scenario description
    issuances = [
        # (issuer, issue_date, value_thousand, series)
        ("Kilimanjaro", "2014-04-24", 450000, "series 2014-1"),
        ("Kilimanjaro", "2014-11-18", 500000, "series 2014-2"),
        ("Kilimanjaro", "2015-12-01", 625000, "series 2015-1"),
        ("Kilimanjaro", "2017-04-13", 950000, "series 2017-1"),
        ("Kilimanjaro", "2017-04-13", 300000, "series 2017-2"),
    ]

    cur.executemany(
        "INSERT INTO note_issuances (issuer, issue_date, value_thousand, series) VALUES (?,?,?,?)",
        issuances,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for Kilimanjaro note issuances.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()