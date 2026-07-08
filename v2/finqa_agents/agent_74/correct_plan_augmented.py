import argparse
from tools_augmented import (
    list_available_years,
    get_quarterly_money_pool_amount,
    compute_percent_change,
)


def annual_from_quarters(year: int) -> float:
    """Aggregate four quarterly figures into an annual total (in thousands)."""
    return sum(get_quarterly_money_pool_amount(year, q) for q in range(1, 5))


def main(output_path: str):
    # 1. Ensure the years we need are present in the DB
    available_years = list_available_years()
    for yr in (2001, 2002):
        if yr not in available_years:
            raise RuntimeError(f"Required fiscal year {yr} not present in database.")

    # 2. Retrieve and aggregate quarterly values for each year
    amt_2001 = annual_from_quarters(2001)
    amt_2002 = annual_from_quarters(2002)

    # 3. Compute percentage change
    pct_change = compute_percent_change(amt_2001, amt_2002)

    # 4. Round to nearest integer and format
    answer = f"{round(pct_change)}%"

    # 5. Persist
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
