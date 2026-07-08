import argparse
from datetime import date

# Import ONLY the high-level tools from the augmented toolkit
from tools_augmented import (
    list_equity_compensation_plans,
    get_plan_requires_additional_approval,
    list_award_types_for_plan,
    get_award_quantity,
    get_remaining_shares_available,
)


###############################################################################
# Helper functions                                                            #
###############################################################################

def _select_plans_without_extra_approval() -> list[str]:
    """Return names of all equity-compensation plans that can keep issuing
    shares *without* any additional shareholder approval.
    """
    candidates = []
    for plan in list_equity_compensation_plans():
        if not get_plan_requires_additional_approval(plan):
            candidates.append(plan)
    if not candidates:
        raise RuntimeError("No plan found that meets the \"no additional approvals\" criterion.")
    return candidates


def _latest_award_year(plan_name: str, start_year: int = 2025, end_year: int = 2010) -> int:
    """Heuristically determine the most recent *fiscal year* in which the plan
    granted either shares or units.  We search backwards from *start_year*
    (default 2025) down to *end_year* (default 2010) and return the first year
    that shows a non-zero grant.
    """
    award_types = list_award_types_for_plan(plan_name)
    for year in range(start_year, end_year - 1, -1):
        total = 0
        for t in award_types:
            # We are specifically interested in *shares* and *units* (ignore others)
            if t.lower() not in {"share", "unit"}:
                continue
            total += get_award_quantity(plan_name, year, t)
        if total > 0:
            return year
    raise RuntimeError(f"Could not find any award activity for plan '{plan_name}' in the searched range.")


def _annual_issuance_for_year(plan_name: str, fiscal_year: int) -> int:
    """Compute the total number of instruments (shares + units) granted under
    *plan_name* in *fiscal_year*.
    """
    shares = get_award_quantity(plan_name, fiscal_year, "share")
    units  = get_award_quantity(plan_name, fiscal_year, "unit")
    return shares + units


def compute_years_remaining() -> float:
    """Core computation following the business logic described in the annual
    report:  years_remaining = shares_available / annual_issuance.  We first
    identify the relevant plan (one that does *not* require additional
    approvals), determine its latest fiscal-year issuance rate, pull the
    shares still available, then perform the division.
    """
    # Step-1: Identify relevant plan(s)
    candidate_plans = _select_plans_without_extra_approval()

    # If multiple plans fit, we compute the metric for each and (arbitrarily)
    # return the smallest remaining horizon (most conservative view).  For
    # this dataset we expect exactly one candidate.
    horizons = []
    for plan in candidate_plans:
        latest_year = _latest_award_year(plan)
        annual_issuance = _annual_issuance_for_year(plan, latest_year)
        if annual_issuance == 0:
            # Avoid division by zero; skip such edge cases.
            continue
        # The availability snapshot we care about is 2018-09-30 per the report
        shares_available = get_remaining_shares_available(plan, date(2018, 9, 30))
        horizons.append(shares_available / annual_issuance)

    if not horizons:
        raise RuntimeError("Could not compute any horizon because annual issuance is zero for all candidates.")

    # Business convention: round to one decimal place.
    years_remaining = round(min(horizons), 1)
    return years_remaining


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute years of stock issuance remaining under the directors' restricted stock plan (augmented environment).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = f"{compute_years_remaining()}"

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
