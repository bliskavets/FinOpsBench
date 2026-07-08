import argparse
import os
import re
import sqlite3
from typing import Optional

# ----------------------------------------------------------------------------
# Raw table data replicated from the scenario (numbers are expressed in *thousands*)
# ----------------------------------------------------------------------------
RAW_TABLE = [
    ("short-term debt obligations", "$ 26677", "$ 26677", "$ 2014", "$ 2014", "$ 2014"),
    ("cash premium on convertible notes due march 2012 ( 1 )", "23558", "23558", "2014", "2014", "2014"),
    ("other commitments ( 2 )", "5170", "3398", "1772", "2014", "2014"),
    ("operating lease obligations", "37788", "8247", "13819", "9780", "5942"),
    ("contingent consideration for business combinations ( 3 )", "59400", "58400", "1000", "2014", "2014"),
    ("other long-term liabilities ( 4 )", "34199", "2683", "769", "146", "30601"),
    ("total ( 5 )", "$ 186792", "$ 122963", "$ 17360", "$ 9926", "$ 36543"),
]


# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def _clean_number(val: str) -> int:
    """Strip dollar signs / commas / whitespace and convert to *int* (thousands)."""
    if val is None:
        return 0
    cleaned = re.sub(r"[\$,]", "", val).strip()
    return int(cleaned) if cleaned else 0


# ----------------------------------------------------------------------------
# Core DB-creation routine
# ----------------------------------------------------------------------------

def create_db(db_path: str) -> None:
    """Create a SQLite database with a single table `payment_obligations`."""

    # Start fresh — remove pre-existing file so that repeated invocations are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE payment_obligations (
            obligation TEXT PRIMARY KEY,
            total INTEGER,
            less_than_1_year INTEGER,
            one_to_three_years INTEGER,
            three_to_five_years INTEGER,
            thereafter INTEGER
        )
        """
    )

    # Insert the rows
    for obligation, total, lt1, y1_3, y3_5, after in RAW_TABLE:
        cur.execute(
            "INSERT INTO payment_obligations VALUES (?,?,?,?,?,?)",
            (
                obligation.lower(),  # store in lower-case for easier matching
                _clean_number(total),
                _clean_number(lt1),
                _clean_number(y1_3),
                _clean_number(y3_5),
                _clean_number(after),
            ),
        )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main() -> None:
    """Parse CLI arguments and build the SQLite database."""
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")

    # NOTE: Historically some harnesses pass `--db_path`, others pass `--output`.
    #       We transparently support *either* so that the script does not break.
    parser.add_argument("--db_path", default=None, help="Path where the SQLite DB will be created")
    parser.add_argument(
        "--output",
        default=None,
        help="Alias for --db_path (retained for backward-compatibility)",
    )

    args = parser.parse_args()

    # Determine the target path, preferring --db_path when both are supplied
    db_path: Optional[str] = args.db_path or args.output or "synthetic_finance.db"

    create_db(db_path)


if __name__ == "__main__":
    main()
