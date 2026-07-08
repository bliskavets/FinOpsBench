import argparse

# Import the tool abstractions built on top of the SQLite DB
from tools import (
    list_years_with_expense,
    get_expense,
    calculate_percentage_change,
)


PLAN_CATEGORY = "defined benefit"  # what the scenario calls the Non-US plan
REGION = "Non-US"
TARGET_YEAR = 2010  # "new" value in percentage-change speak
REFERENCE_YEAR = 2009  # "old" value


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % change in Non-US defined-benefit expense from 2009 → 2010"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1) (Optional) sanity-check that the DB really contains the expected years.
    available_years = list_years_with_expense(PLAN_CATEGORY, REGION)
    if TARGET_YEAR not in available_years or REFERENCE_YEAR not in available_years:
        raise RuntimeError(
            f"Database is missing one of the required years: {REFERENCE_YEAR}, {TARGET_YEAR}."
        )

    # 2) Pull the raw expense figures (already expressed in millions of USD).
    new_value = get_expense(PLAN_CATEGORY, REGION, TARGET_YEAR)
    old_value = get_expense(PLAN_CATEGORY, REGION, REFERENCE_YEAR)

    # 3) Convert the two raw figures into a percentage-change figure rounded to 1-dp.
    pct_change = calculate_percentage_change(new_value, old_value)

    answer = f"{pct_change}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
