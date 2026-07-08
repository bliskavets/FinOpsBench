import argparse

from tools import (
    get_operating_lease_expense,
    get_capital_lease_gross_cost,
    compute_percentage,
)


def main(output_path: str):
    """Derive the required percentage using the exposed tools and persist it."""

    # 1. Retrieve 2015 figures via the database-abstraction tools
    rental_expense_2015 = get_operating_lease_expense(2015)
    gross_cost_2015 = get_capital_lease_gross_cost(2015)

    # 2. Compute the percentage (rounded to 1 decimal place) via helper tool
    pct = compute_percentage(rental_expense_2015, gross_cost_2015, decimals=1)

    # 3. Format as required (string with % sign)
    answer = f"{pct}%"

    # 4. Persist answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute what percentage rental expense makes up of gross cost of facilities funded in 2015 using defined tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    main(args.output)
