import argparse
from typing import List

from tools import (
    identify_current_maturity_labels,
    get_amount_for_maturity,
    get_total_non_recourse_debt,
)


def compute_current_debt_percentage(as_of_year: int = 2010) -> str:
    """Return the percentage of non-recourse debt that is *current*.

    Parameters
    ----------
    as_of_year : int, optional
        Fiscal year-end that defines the term *current*.  Debt maturing in
        *as_of_year* + 1 is considered current.  Default is 2010, matching the
        question prompt.

    Returns
    -------
    str
        Percentage formatted as an integer followed by the percent sign, e.g.
        "17%".
    """

    # 1. Determine which maturity buckets qualify as current.
    current_labels: List[str] = identify_current_maturity_labels(as_of_year)
    if not current_labels:
        raise ValueError("No maturity buckets identified as current.")

    # 2. Sum the dollar amounts (in millions) for those current buckets.
    current_amount = sum(get_amount_for_maturity(lbl) for lbl in current_labels)

    # 3. Fetch the total outstanding non-recourse debt.
    total_amount = get_total_non_recourse_debt()

    # 4. Compute the percentage and format the output.
    percentage = round((current_amount / total_amount) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer into.")
    args = parser.parse_args()

    answer = compute_current_debt_percentage()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
