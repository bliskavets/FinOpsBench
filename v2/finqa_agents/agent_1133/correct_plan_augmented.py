import argparse
from pathlib import Path

from tools_augmented import (
    list_companies,
    list_periods_for_company,
    get_investment_amount,
    compute_total_investments,
    format_percentage,
)


TARGET_COMPANY = "Duke Realty Corporation"
TARGET_CATEGORY = "operating rental properties"


def _select_target_period(periods):
    """Heuristic: pick the *acquisition* period if present – that is the one
    carrying the disclosure figures referenced in the narrative.  Should the
    heuristic fail (no such period found), we raise so that the test harness
    notices immediately.
    """
    for p in periods:
        if "acquisition" in p.lower():
            return p
    raise ValueError("Could not identify the acquisition period for Duke Realty.")


def main() -> str:
    # 1. Verify the company we need is present (defensive programming)
    companies = list_companies()
    if TARGET_COMPANY not in companies:
        raise ValueError(f"Expected company '{TARGET_COMPANY}' absent from DB.")

    # 2. Discover which reporting periods exist for the target company
    periods = list_periods_for_company(TARGET_COMPANY)
    target_period = _select_target_period(periods)

    # 3. Fetch the numerator & denominator amounts for that period
    numerator = get_investment_amount(TARGET_COMPANY, target_period, TARGET_CATEGORY)
    denominator = compute_total_investments(TARGET_COMPANY, target_period)

    # 4. Convert to human-readable percentage with one decimal place
    answer = format_percentage(numerator, denominator, decimal_places=1)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute required percentage using augmented toolset.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    result = main()
    Path(args.output).write_text(result, encoding="utf-8")
