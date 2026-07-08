import argparse

from tools import (
    fetch_operating_expenses_for_year,
    fetch_growth_rate_operating_expenses,
    compute_previous_year_amount,
)

def main(output_path: str):
    """Derive 2000 operating-expenses (in billions) using the provided tools.

    Steps
    -----
    1. Get 2001 operating-expenses amount.
    2. Get growth-rate (%) from 2000 → 2001.
    3. Compute the 2000 amount via the arithmetic helper.
    4. Persist the answer as a string with two-decimal precision.
    """
    # 1. Later-year amount
    amount_2001 = fetch_operating_expenses_for_year(2001)

    # 2. Growth percent from 2000 → 2001
    growth_pct = fetch_growth_rate_operating_expenses(2000, 2001)

    # 3. Compute previous-year amount
    amount_2000 = compute_previous_year_amount(amount_2001, growth_pct)

    # 4. Write answer
    answer = f"{amount_2000:.2f}"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2000 operating expenses using tool calls.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()
    main(args.output)
