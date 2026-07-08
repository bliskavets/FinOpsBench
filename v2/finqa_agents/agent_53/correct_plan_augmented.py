import argparse
from typing import List

from tools_augmented import (
    find_company_by_name,
    list_bond_issues_for_company,
    get_issue_total_amount,
    list_tranches_for_issue,
    filter_tranches_by_year,
)


TARGET_COMPANY_KEYWORDS = "Entergy Gulf States Reconstruction Funding"  # enough to uniquely match
TARGET_SERIES_NAME = "Senior Secured Transition Bonds Series A"
TARGET_YEAR = 2022


def _get_target_company_id() -> int:
    """Return the unique company_id for the Entergy reconstruction funding SPV."""
    matches = find_company_by_name(TARGET_COMPANY_KEYWORDS)
    if not matches:
        raise ValueError("Target company not found in database.")
    # If multiple matches, pick the one whose name starts with "Entergy Gulf States"
    for m in matches:
        if m["name"].startswith("Entergy Gulf States"):
            return m["company_id"]
    # fallback – first match
    return matches[0]["company_id"]


def _get_series_issue_id(company_id: int) -> int:
    """Return the issue_id of the Series A transition bonds for the company."""
    issues = list_bond_issues_for_company(company_id)
    for issue in issues:
        if issue["series_name"].strip().lower() == TARGET_SERIES_NAME.lower():
            return issue["issue_id"]
    raise ValueError("Target bond series not found for company.")


def _sum_amount(tranches: List[dict]) -> int:
    return sum(t["amount_thousand"] for t in tranches)


def compute_percentage() -> str:
    company_id = _get_target_company_id()
    issue_id = _get_series_issue_id(company_id)

    total_amount = get_issue_total_amount(issue_id)
    tranches = list_tranches_for_issue(issue_id)
    target_tranches = filter_tranches_by_year(tranches, TARGET_YEAR)
    year_amount = _sum_amount(target_tranches)

    if total_amount == 0:
        raise ZeroDivisionError("Total bond amount is zero – cannot compute percentage.")

    percentage = round(100 * year_amount / total_amount, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute portion of Entergy securitisation bonds maturing in 2022.")
    parser.add_argument("--output", required=True, help="Path to output answer file.")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()