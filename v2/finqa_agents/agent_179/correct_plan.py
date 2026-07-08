import argparse

# Import the public-facing tools created in step 3
from tools import get_total_fair_value, get_vesting_year_range

CATEGORY = "restricted_stock_and_rsu"
TARGET_YEAR = 2017


def compute_annual_comp_expense(year: int, category: str) -> float:
    """Derive the annual compensation expense in millions using the tools.

    Steps:
    1. Obtain the total fair value (in millions) of the grant.
    2. Obtain the vesting period lower & upper bounds (years).
    3. Use the average of those bounds as the assumed vesting period.
    4. Annual expense = total fair value ÷ average vesting period.
    """
    fair_value_mil = get_total_fair_value(year, category)
    low_years, high_years = get_vesting_year_range(year, category)

    average_years = (low_years + high_years) / 2
    annual_expense = fair_value_mil / average_years

    # Round to one decimal place, matching the disclosure format
    return round(annual_expense, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that uses the defined tools to compute the answer.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer = compute_annual_comp_expense(TARGET_YEAR, CATEGORY)

    # Write out the answer as a plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
