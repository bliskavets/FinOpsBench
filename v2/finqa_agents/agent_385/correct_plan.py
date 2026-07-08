import argparse

# Import the abstractions (tools) that the future agent will also rely on
from tools import (
    get_opening_balance_thousands,
    get_closing_balance_thousands,
    calculate_percentage_change,
)


def main():
    """Derive the required answer purely via the exposed tool APIs."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to store the answer")
    args = parser.parse_args()

    # 1. Fetch the opening and closing balances for fiscal-year 2011
    opening = get_opening_balance_thousands(2011)
    closing = get_closing_balance_thousands(2011)

    # 2. Compute the % change using the helper tool
    pct_change = calculate_percentage_change(opening, closing)

    # 3. Format exactly as expected (e.g., 61.5%) and persist
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
