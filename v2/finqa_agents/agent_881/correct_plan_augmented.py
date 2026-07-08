import sys
from pathlib import Path
from typing import List

# Import the high-level tools that sit on top of the *augmented* database
from tools_augmented import (
    get_company_id,
    get_retirement_plan_ids,
    get_quarterly_contributions,
    calculate_percentage_change,
)


COMPANY_NAME = "American Tower Corporation"
TARGET_PLAN_TYPE = "401k"
YEAR_OLD = 2001
YEAR_NEW = 2002


def total_yearly_contribution(quarterly_amounts: List[int]) -> int:
    """Helper that adds up the 4 quarterly numbers into a full-year figure."""
    if len(quarterly_amounts) != 4:
        raise ValueError("Expected a 4-element list (one per quarter).")
    return sum(quarterly_amounts)


def main(output_path: Path):
    # 1) Resolve the numeric ID of the company.
    company_id = get_company_id(COMPANY_NAME)

    # 2) Obtain the ID(s) of that company’s 401(k) retirement plan(s).
    plan_ids = get_retirement_plan_ids(company_id, plan_type=TARGET_PLAN_TYPE)
    if not plan_ids:
        raise RuntimeError("No 401(k) plan found for the specified company.")

    # The dataset was built such that there is exactly one relevant 401(k) plan.
    plan_id = plan_ids[0]

    # 3) Retrieve quarterly contribution amounts for the two target years.
    qtrs_2001 = get_quarterly_contributions(plan_id, YEAR_OLD)
    qtrs_2002 = get_quarterly_contributions(plan_id, YEAR_NEW)

    # 4) Aggregate to annual totals.
    total_2001 = total_yearly_contribution(qtrs_2001)
    total_2002 = total_yearly_contribution(qtrs_2002)

    # 5) Compute percentage change from 2001 ➜ 2002.
    pct_change = calculate_percentage_change(total_2001, total_2002)

    # 6) Format to one decimal place followed by the % sign (as in ground truth).
    answer = f"{pct_change:.1f}%"

    # 7) Persist the answer to the requested output path.
    output_path.write_text(answer)


if __name__ == "__main__":
    # Parse --output argument (defaults to "answer.txt" when not provided)
    output_file = "answer.txt"
    if "--output" in sys.argv:
        try:
            output_file = sys.argv[sys.argv.index("--output") + 1]
        except (ValueError, IndexError):
            raise ValueError("--output flag provided without a valid path")

    main(Path(output_file))
