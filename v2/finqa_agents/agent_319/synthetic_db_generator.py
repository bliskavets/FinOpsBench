import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a synthetic SQLite database capturing the relevant senior notes information."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists to keep the generator idempotent
    cur.execute("DROP TABLE IF EXISTS senior_notes")

    # Simple schema modelling each note that appears in the scenario
    cur.execute(
        """
        CREATE TABLE senior_notes (
            note_id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            principal_amount_millions REAL NOT NULL
        )
        """
    )

    # Rows strictly necessary for answering the question
    notes_data = [
        ("Floating rate due December 15 2015", 500.0),
        ("Floating rate due December 15 2016", 350.0),
        # Additional rows that appear in the narrative but are *not* needed to compute the ratio
        ("1.20% note due December 15 2016", 650.0),
        ("2.25% note due December 15 2018", 750.0),
        ("Discount and issuance costs", -2.0),
    ]

    cur.executemany(
        "INSERT INTO senior_notes (description, principal_amount_millions) VALUES (?, ?)",
        notes_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database should be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure the parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
