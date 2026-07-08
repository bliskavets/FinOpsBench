import argparse
from pathlib import Path

from tools_augmented import (
    get_metric_value,
    calculate_annual_recognition,
)


CATEGORY = "RSU_NONVESTED"
PERIOD = "2017-12-31"


def main():
    parser = argparse.ArgumentParser(
        description="Compute expected RSU cost recognised in the next year (augmented DB version)."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer should be written."
    )
    args = parser.parse_args()

    # 1. Retrieve the total unrecognised cost and remaining life via the abstracted tools
    total_unrecognised = get_metric_value(
        PERIOD, CATEGORY, "total_unrecognized_comp_cost"
    )
    remaining_life = get_metric_value(PERIOD, CATEGORY, "remaining_life_years")

    # 2. Calculate the amount expected to be recognised in one year
    amount_one_year = calculate_annual_recognition(total_unrecognised, remaining_life)

    # 3. The expected answer is an integer in millions, so round to the nearest whole number
    answer = str(round(amount_one_year))

    # 4. Persist the result
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
