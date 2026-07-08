import argparse

from tools import get_dividend_amount_for_year, compute_percentage_change


def main() -> str:
    """Implement the step-by-step plan using the exposed tools.

    1. Retrieve the 2009 cash-dividend amount (USD millions).
    2. Retrieve the 2010 cash-dividend amount (USD millions).
    3. Compute the percentage change 2009 → 2010.
    4. Return the growth rate as a string with one-decimal precision and a
       trailing percent sign, e.g. "26.8%".
    """

    amount_2009 = get_dividend_amount_for_year(2009)
    amount_2010 = get_dividend_amount_for_year(2010)

    growth_rate = compute_percentage_change(amount_2009, amount_2010)

    # Format per expected answer style
    return f"{growth_rate:.1f}%"


# ---------------------------------------------------------------------------
# CLI entry-point (required by evaluation harness)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
