import argparse
from typing import Optional

# Import the high-level abstractions ("tools") that wrap DB access.
from tools import (
    get_net_income_increase_millions,
    get_income_tax_benefit_millions,
)


def compute_ratio_for_year(year: int) -> Optional[float]:
    """Return the ratio (benefit / increase) for the provided fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2011).

    Returns
    -------
    float | None
        The computed ratio rounded to two decimals, or ``None`` if the data is
        incomplete.
    """
    # First hop –  retrieve the increase in net income for the year.
    increase = get_net_income_increase_millions(year)

    # Second hop –  retrieve the income-tax benefit for the same year.
    benefit = get_income_tax_benefit_millions(year)

    if increase is None or benefit is None or increase == 0:
        return None

    ratio = benefit / increase
    # Round to two decimals to match the reporting convention.
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of income-tax benefit to net-income increase for 2011 using the provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # The task explicitly concerns fiscal year 2011.
    answer = compute_ratio_for_year(2011)

    if answer is None:
        raise RuntimeError("Required data not found in the synthetic database.")

    # Persist the answer as a plain string (e.g., "1.74").
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
