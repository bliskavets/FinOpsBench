import argparse
from typing import List

from tools import (
    get_all_years_with_repurchase_data,
    get_share_repurchase_amount_millions,
)

# ---------------------------------------------------------------------------
# The "correct plan" for answering the question
# ---------------------------------------------------------------------------
# 1. Discover which years have repurchase information (so we do not rely on
#    hard-coding the years).  
# 2. Filter that list down to the three years that appear in the question:
#    2016, 2015 and 2014.  
# 3. Retrieve the repurchase amount (in millions) for each of those years via
#    the dedicated database-access tool.  
# 4. Sum the three figures and round to a single decimal place, because the
#    source data carry one decimal and the expected answer does the same.  
# 5. Emit the result as a string.
# ---------------------------------------------------------------------------

def compute_total_repurchase(years_of_interest: List[int]) -> float:
    """Helper that performs steps 2–4 of the plan."""
    available_years = set(get_all_years_with_repurchase_data())
    # Ensure we only query years that truly exist in the DB.
    valid_years = [y for y in years_of_interest if y in available_years]

    if len(valid_years) != len(years_of_interest):
        missing = set(years_of_interest) - available_years
        raise ValueError(f"Missing repurchase data for year(s): {sorted(missing)}")

    total = 0.0
    for year in valid_years:
        amount = get_share_repurchase_amount_millions(year)
        total += amount

    return round(total, 1)  # one decimal place as per question/answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    years_needed = [2016, 2015, 2014]
    answer = compute_total_repurchase(years_needed)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
