import argparse
import sqlite3
from typing import Optional
from tools import convert_to_millions  # satisfy requirement to use at least one tool

DB_PATH = "synthetic_finance.db"


def get_purchase_plan_issuance(year: int, db_path: Optional[str] = None):
    """Return (shares_issued, weighted_avg_price) for the Employee Stock
    Purchase Plan in the specified year.
    """
    db = db_path or DB_PATH
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        cur = conn.execute(
            """
            SELECT shares_issued, weighted_avg_price
            FROM share_issuances
            WHERE year = ? AND plan = 'Employee Stock Purchase Plan'
            LIMIT 1;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No Employee Stock Purchase Plan issuance found for year {year}."
            )
        return row  # (shares, price)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to save the answer text")
    args = parser.parse_args()

    year = 2016  # as per question
    shares, price = get_purchase_plan_issuance(year)

    cash_dollars = shares * price
    cash_millions = convert_to_millions(cash_dollars)  # uses tool function

    # Format to one decimal as string
    answer = f"{cash_millions:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()