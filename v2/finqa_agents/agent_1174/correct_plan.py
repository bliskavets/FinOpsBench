import argparse
from pathlib import Path

from tools import (
    list_available_years_for_liability,
    get_deferred_comp_benefit_liability,
    calculate_percentage_decrease,
)


def solve() -> str:
    """Derive the requested percentage decrease using only the public tools.

    1. Discover which years are present in the database (demonstrates that the
       agent can explore the data landscape).
    2. Pick the two consecutive years of interest (2017 ➜ 2018) required by the
       original natural-language question.
    3. Fetch their respective amounts via the dedicated accessor.
    4. Compute and format the percentage decrease.
    """

    # 1. Discover available years (not strictly required but shows multi-hop)
    years_available = list_available_years_for_liability()

    # 2. Ensure the required years exist
    if 2017 not in years_available or 2018 not in years_available:
        raise ValueError("Required liability data for 2017 or 2018 is missing from the database.")

    # 3. Retrieve the liability amounts
    amt_2017 = get_deferred_comp_benefit_liability(2017)
    amt_2018 = get_deferred_comp_benefit_liability(2018)

    # 4. Calculate formatted percentage decrease (2017 → 2018)
    answer = calculate_percentage_decrease(previous_value=amt_2017, current_value=amt_2018, decimals=2)

    return answer


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer using provided tools.")
    parser.add_argument("--output", required=True, type=Path, help="File path where the answer will be written.")
    args = parser.parse_args()

    result = solve()

    # Ensure output directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
