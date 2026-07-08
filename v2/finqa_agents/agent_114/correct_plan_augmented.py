import argparse
from typing import List

# Import the richer tool-set built on top of the augmented DB
from tools_augmented import (
    get_company_identifier,
    get_category_identifier,
    get_years_with_liability,
    get_liability_amount,
)

# ---------------------------------------------------------------------------
# Business constants inferred from the *scenario description* (not the table)
# ---------------------------------------------------------------------------
COMPANY_TICKER = "PPG"  # The narrative is about PPG Industries Inc.
CATEGORY_HINT   = "interest and penalties"  # Sufficient to match the full text
YEAR_LOW  = 2001
YEAR_HIGH = 2013


# ---------------------------------------------------------------------------
# Helper functions implementing the reasoning chain
# ---------------------------------------------------------------------------

def _filter_years(years: List[int]) -> List[int]:
    """Return only those elements of *years* that fall inside
    [YEAR_LOW, YEAR_HIGH] inclusive.
    """
    return sorted([y for y in years if YEAR_LOW <= y <= YEAR_HIGH])


def compute_required_average() -> float:
    """Follow a step-by-step plan using the available tools to calculate the
    average liabilities for interest & penalties on unrecognised tax benefits
    booked by PPG between 2001 and 2013 (inclusive)."""

    # 1. Resolve human-friendly identifiers → internal numeric IDs
    company_id = get_company_identifier(COMPANY_TICKER)
    if company_id is None:
        raise RuntimeError(f"Company ticker '{COMPANY_TICKER}' not found in DB")

    category_id = get_category_identifier(CATEGORY_HINT)
    if category_id is None:
        raise RuntimeError("Could not locate the tax liability category that "
                           "matches our hint string")

    # 2. Retrieve every year for which the DB carries a liability figure for
    #    the (company, category) pair.
    all_years = get_years_with_liability(company_id, category_id)

    # 3. Keep only the fiscal years inside the 2001-2013 window specified in
    #    the question.
    target_years = _filter_years(all_years)
    if not target_years:
        raise RuntimeError("No liability data available for the 2001-2013 range")

    # 4. Fetch the monetary amount for each target year.
    amounts = []
    for yr in target_years:
        amt = get_liability_amount(company_id, category_id, yr)
        if amt is not None:
            amounts.append(amt)

    if not amounts:
        raise RuntimeError("Failed to retrieve numeric liability values.")

    # 5. Compute the arithmetic mean.
    return sum(amounts) / len(amounts)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    avg_value = compute_required_average()

    # Format with one decimal place, e.g. "11.3"
    answer = f"{avg_value:.1f}"

    with open(output_path, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using the augmented DB & tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
