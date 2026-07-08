import argparse
import os
import sqlite3


DEFAULT_DB_PATH = "synthetic_finance.db"
DB_PATH_ENV = "SYNTHETIC_FINANCE_DB_PATH"


def get_db_path() -> str:
    """Return the path to the SQLite database generated in step-2.

    We first look for an environment variable so that unit tests / the
    evaluation harness can relocate the DB if they wish; otherwise we fall
    back to the canonical file name produced by *synthetic_db_generator.py*.
    """
    return os.getenv(DB_PATH_ENV, DEFAULT_DB_PATH)


def fetch_facility_totals(conn: sqlite3.Connection):
    """Return a tuple ``(total_owned, total_leased)`` extracted from the DB."""
    cur = conn.cursor()

    cur.execute(
        """
        SELECT
            SUM(CASE WHEN ownership = 'Owned'  THEN count ELSE 0 END) AS owned_sum,
            SUM(CASE WHEN ownership = 'Leased' THEN count ELSE 0 END) AS leased_sum
        FROM facility_counts;
        """
    )
    row = cur.fetchone()

    owned_total = row[0] or 0
    leased_total = row[1] or 0
    return owned_total, leased_total


def compute_percentage(part: int, whole: int, decimals: int = 2) -> str:
    """Return *part* as a percentage of *whole* formatted to *decimals* places."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0.")
    pct = round((part / whole) * 100, decimals)
    return f"{pct:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage of leased manufacturing & processing facilities from the synthetic DB.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()

    db_path = get_db_path()
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Expected SQLite database not found at: {db_path}")

    with sqlite3.connect(db_path) as conn:
        owned_total, leased_total = fetch_facility_totals(conn)

    total_facilities = owned_total + leased_total
    answer = compute_percentage(leased_total, total_facilities, decimals=2)

    # Persist the answer where the evaluation harness expects it.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
