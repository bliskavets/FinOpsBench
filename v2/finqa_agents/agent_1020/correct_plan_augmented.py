import argparse
from typing import List

from tools_augmented import (
    find_company_ids,
    get_fiscal_year_id,
    list_line_items_by_category,
    get_amount_thousands_usd,
)


# ---------------------------------------------------------------------------
# This script reproduces the correct answer ("36%") **only** by using the
# abstracted tools that are available to the agent in the augmented
# environment.  No direct SQL or hard-coding of numbers is allowed.
# ---------------------------------------------------------------------------

TARGET_COMPANY = "American Tower"  # substring is enough for lookup
TARGET_YEAR = 2012
TAX_CATEGORY = "Tax Related Assets"
DENOM_LINE_ITEM = "Total Prepaid & Other Current Assets"


def _get_company_id() -> int:
    """Locate the company id for American Tower via the fuzzy search tool."""
    matches: List = find_company_ids(TARGET_COMPANY)
    if not matches:
        raise RuntimeError("Target company not found in DB.")
    # If multiple matches are returned, pick the first alphabetically to keep
    # deterministic behaviour (the correct one is unique anyway).
    company_id, _ = sorted(matches, key=lambda t: t[1])[0]
    return company_id


def _sum_tax_related_assets(fiscal_year_id: int) -> int:
    """Sum the amounts for all line-items that fall under the *Tax Related
    Assets* category for the given fiscal year.
    """
    tax_items = list_line_items_by_category(TAX_CATEGORY)
    total = 0
    for li_name in tax_items:
        try:
            amt = get_amount_thousands_usd(fiscal_year_id, li_name)
            total += amt
        except ValueError:
            # Some tax line-items may not exist for the FY in question – ignore.
            continue
    return total


def derive_percentage() -> str:
    """Derive 2012 tax-related assets as a % of total prepaid & other current
    assets for American Tower Corporation, returning the answer as e.g. "36%".
    """
    # 1. Resolve identifiers (company → fiscal year)
    company_id = _get_company_id()
    fy_id = get_fiscal_year_id(company_id, TARGET_YEAR)

    # 2. Numerator: sum of tax-related asset line items
    numerator = _sum_tax_related_assets(fy_id)

    # 3. Denominator: total prepaid & other current assets
    denominator = get_amount_thousands_usd(fy_id, DENOM_LINE_ITEM)

    # 4. Percentage calculation – round to nearest whole number as per disclosure
    pct = round((numerator / denominator) * 100)
    return f"{pct}%"


def main(output_path: str):
    answer = derive_percentage()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the financial ratio using augmented tools only.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
