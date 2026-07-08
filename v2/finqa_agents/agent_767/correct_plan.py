import argparse
from tools import (
    get_monthly_shares_purchased_thousands,
    get_quarter_total_shares_purchased_thousands,
)


def calculate_percentage(part: int, whole: int, decimals: int = 1) -> float:
    """Return percentage of `part` over `whole`, rounded to the given decimals."""
    if whole == 0:
        raise ZeroDivisionError("Total value for percentage calculation is zero.")
    return round(part / whole * 100, decimals)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of December shares in Q4 2018 repurchases.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # -------------------- STEP 1: Fetch atomic facts via tools -------------------- #
    december_shares_thousands = get_monthly_shares_purchased_thousands(2018, "December")
    q4_total_shares_thousands = get_quarter_total_shares_purchased_thousands(2018, 4)

    # -------------------- STEP 2: Derive the required percentage ------------------ #
    percent = calculate_percentage(december_shares_thousands, q4_total_shares_thousands, decimals=1)

    answer_str = f"{percent}%"

    # -------------------- STEP 3: Persist answer --------------------------------- #
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()
