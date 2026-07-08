import argparse
from typing import List

# Import the higher-level abstractions that the agent itself will have access to
from tools_augmented import (
    list_financial_years,
    list_monthly_interest_income,
    get_effective_tax_rate,
)

# ------------------------------------------------------------
# Helper functions that emulate the reasoning steps an agent
# would need to follow by chaining the exposed tools.
# ------------------------------------------------------------

def _relevant_years() -> List[int]:
    """Return the subset of fiscal years that are relevant to the task.

    The synthetic DB purposely contains an *extra* year (2011) that should be
    ignored.  The scenario description only discussed 2008–2010, so we keep
    those three years.
    """
    all_years = list_financial_years()          # [2008, 2009, 2010, 2011]
    return [yr for yr in all_years if yr in {2008, 2009, 2010}]


def _annual_interest_income(year: int) -> float:
    """Aggregate the 12 monthly interest-income figures for *year*."""
    monthly = list_monthly_interest_income(year)  # 12 floats
    return sum(monthly)


def compute_answer() -> int:
    # ---- Step-1: collect the annual figures and compute their simple average ----
    years = _relevant_years()                    # [2008, 2009, 2010]
    if len(years) != 3:
        raise ValueError("Unexpected year selection – expected exactly three years (2008-2010).")

    total_interest = 0.0
    for yr in years:
        total_interest += _annual_interest_income(yr)
    raw_average = total_interest / len(years)    # in millions of USD

    # ---- Step-2: derive the scaling factor from effective tax rates ----
    tax_2009 = get_effective_tax_rate(2009)      # 32.0
    tax_2010 = get_effective_tax_rate(2010)      # 24.0
    scaling_factor = tax_2009 / (tax_2009 + tax_2010)

    # ---- Step-3: apply scaling factor and round to nearest integer ----
    adjusted_average = round(raw_average * scaling_factor)
    return int(adjusted_average)


# ------------------------------------------------------------
# CLI entry-point (mirrors the pattern used in previous steps)
# ------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer for the augmented environment.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
