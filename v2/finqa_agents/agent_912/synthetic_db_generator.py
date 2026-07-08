import argparse
import sqlite3
from pathlib import Path

# Data needed for answering the question
DATA = [
    # period, description, amount (in thousands USD)
    ("2011-09-30", "balance at september 30 2011", 32136),
    ("2012-09-28", "balance at september 28 2012", 52380),
]

def build_database(db_path: Path):
    """Create an SQLite database containing the minimal schema and data required
    to compute the percentage change in gross unrecognized tax benefits
    between the two reported periods (2011 and 2012)."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to guarantee idempotency
    cur.execute("DROP TABLE IF EXISTS unrecognized_tax_benefit_balances")

    # Create schema
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefit_balances (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            period      TEXT NOT NULL,      -- YYYY-MM-DD date string when the balance is reported
            description TEXT NOT NULL,      -- textual description as appears in the note
            amount      INTEGER NOT NULL    -- amount in thousands of USD
        );
        """
    )

    # Insert synthetic rows
    cur.executemany(
        "INSERT INTO unrecognized_tax_benefit_balances (period, description, amount) VALUES (?,?,?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)

if __name__ == "__main__":
    main()
