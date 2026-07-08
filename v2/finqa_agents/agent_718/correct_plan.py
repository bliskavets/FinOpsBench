import argparse
import sqlite3
from pathlib import Path

# We will re-use the helper functions that are already exposed as *public tools*
# so that the final plan demonstrably calls at least one real tool.
from tools import get_useful_life, compute_annual_amortization, DB_PATH


def fetch_combined_intangibles_millions() -> float:
    """Pull the total intangible-assets figure (in millions) from the DB.

    The purchase_price_allocation table stores the value in *thousands* of USD.
    We therefore convert it to millions before returning it so that it matches
    the units expected by the `compute_annual_amortization` tool.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT value_thousands
            FROM purchase_price_allocation
            WHERE item = 'intangible assets'
            """
        )
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("Intangible assets line not found in the synthetic DB.")
        value_thousands = row[0]  # e.g. 117_990 (USD 000s)

    # Convert to millions with two-decimal precision to retain the 0.99 component
    value_millions = value_thousands / 1000.0  # 117.99
    return value_millions


def main(output_path: str):
    # Step 1 – get the *combined* intangible assets carrying amount (in millions).
    total_intangibles_millions = fetch_combined_intangibles_millions()

    # Step 2 – obtain the appropriate useful life in years through the "policy" tool.
    # Any of the intangible categories will do because both share the same 20-year life.
    useful_life_years = get_useful_life("customer-related")  # returns 20

    # Step 3 – compute the annual amortisation expense using the dedicated tool.
    annual_amort_millions = compute_annual_amortization(
        total_intangibles_millions, useful_life_years
    )

    # Step 4 – format the answer with one decimal place as required (e.g. "5.8").
    answer_str = f"{annual_amort_millions:.1f}"

    # Persist to the requested output file.
    Path(output_path).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the annual amortisation expense for the customer-related and network location intangibles."
    )
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    main(args.output)