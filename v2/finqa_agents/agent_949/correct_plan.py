import argparse
from tools import (
    list_debt_years_between,
    get_debt_maturity_for_year,
    calculate_range,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the mathematical range of Devon Energy debt maturities for 2018-2020 (in millions)."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # 1. Identify the relevant years via the helper tool.
    years = list_debt_years_between(2018, 2020)
    if set(years) != {"2018", "2019", "2020"}:
        raise RuntimeError(
            f"Unexpected year set returned from DB: {years}. Expected 2018-2020 inclusive."
        )

    # 2. Fetch the debt amount for each year.
    amounts = [get_debt_maturity_for_year(y) for y in years]

    # 3. Calculate the range (max - min).
    debt_range = calculate_range(amounts)

    # 4. Output the result as a string.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(debt_range))


if __name__ == "__main__":
    main()