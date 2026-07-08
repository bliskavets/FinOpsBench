import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create a SQLite database containing synthetic financial information relevant to the
    question.  For this first (non-augmented) version we keep the schema small – only what
    is strictly needed to compute the required net change.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: money_pool_receivables
    # ------------------------------------------------------------------
    # Columns
    #   company            – text, company identifier (e.g., "Entergy New Orleans")
    #   year               – integer, fiscal year (e.g., 2016)
    #   receivable_thousands – integer, receivable amount (in thousands of dollars)
    #
    # The question only involves Entergy New Orleans for 2015 & 2016, but we add a few
    # extra rows so the table does not look trivial.
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS money_pool_receivables (
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            receivable_thousands INTEGER NOT NULL,
            PRIMARY KEY (company, year)
        );
        """
    )

    # Insert rows for Entergy New Orleans
    data = [
        ("Entergy New Orleans", 2013, 4737),
        ("Entergy New Orleans", 2014, 442),
        ("Entergy New Orleans", 2015, 15794),
        ("Entergy New Orleans", 2016, 14215),
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO money_pool_receivables (company, year, receivable_thousands)
        VALUES (?, ?, ?);""",
        data,
    )

    # A couple of decoy companies/years (not needed for the answer but make the db look normal)
    decoys = [
        ("Entergy Louisiana", 2015, 8300),
        ("Entergy Louisiana", 2016, 9020),
        ("UtilityCo Alpha", 2015, 1200),
        ("UtilityCo Alpha", 2016, 1350),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO money_pool_receivables (company, year, receivable_thousands) VALUES (?, ?, ?);",
        decoys,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()