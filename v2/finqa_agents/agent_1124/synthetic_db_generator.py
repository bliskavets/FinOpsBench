import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a minimal SQLite database that contains information on goodwill
    impairment events. Only the data required to answer the current question is
    inserted. The schema is intentionally simple at this stage – it will be
    extended in later steps of the environment construction process.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS goodwill_impairments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_unit TEXT NOT NULL,
            impairment_date TEXT NOT NULL,          -- ISO-8601 date string
            impairment_charge_millions INTEGER NOT NULL,
            remaining_goodwill_millions INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Data insertion – only what is strictly necessary for the question.
    # ------------------------------------------------------------------
    cur.execute(
        """
        INSERT INTO goodwill_impairments (
            reporting_unit,
            impairment_date,
            impairment_charge_millions,
            remaining_goodwill_millions
        ) VALUES (?, ?, ?, ?);
        """,
        (
            "Surface Mining & Technology",  # reporting unit of interest
            "2016-10-01",                  # October 1, 2016
            595,                            # Impairment charge (millions USD)
            629                             # Goodwill remaining post-impairment (millions USD)
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure the directory exists.
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()