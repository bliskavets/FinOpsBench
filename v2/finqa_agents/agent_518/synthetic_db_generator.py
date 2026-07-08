import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create a minimal SQLite database that contains only the data
    necessary to answer the pension-liability question.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Table of plans (only one needed for this scenario)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id       INTEGER PRIMARY KEY,
            plan_name     TEXT NOT NULL UNIQUE
        );
        """
    )

    # 2) Table of liabilities captured at different reference dates
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_liabilities (
            liability_id  INTEGER PRIMARY KEY,
            plan_id       INTEGER NOT NULL,
            reference_tag TEXT NOT NULL,   -- e.g. 'acquisition_date', '2008-12-31'
            amount_mil    REAL    NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # Insert the single plan we care about
    cur.execute(
        "INSERT OR IGNORE INTO plans (plan_id, plan_name) VALUES (?, ?);",
        (1, "BFI Post-Retirement Healthcare Plan"),
    )

    # Insert the two liability figures mentioned in the disclosure
    liabilities = [
        (1, "acquisition_date", 1.2),   # $1.2 million at acquisition date
        (1, "2008-12-31",       1.3),   # $1.3 million at December 31 2008
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO plan_liabilities (plan_id, reference_tag, amount_mil)
        VALUES (?, ?, ?);
        """,
        liabilities,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists (helpful when the script is run in empty dirs)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
