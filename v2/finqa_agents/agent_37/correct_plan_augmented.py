import argparse
from typing import List

from tools_augmented import (
    search_companies,
    get_company_id,
    list_all_line_item_codes,
    find_line_item_codes_by_keywords,
    get_financial_amount,
    calculate_percentage_change,
    format_as_whole_percent,
)


def _select_single(items: List[str], description: str) -> str:
    """Return the *single* item in `items` or raise an error if ambiguous/empty."""
    if not items:
        raise RuntimeError(f"No matches found while looking for {description}.")
    if len(items) > 1:
        # Deterministically pick the first in alphabetical order to keep behaviour
        # reproducible, but also *warn* via exception to surface unintended schema drift.
        raise RuntimeError(
            f"Ambiguous matches ({len(items)}) encountered while resolving {description}: {items}"
        )
    return items[0]


def main():
    parser = argparse.ArgumentParser(
        description="Correct reference script – computes the % change in Total Trade Receivables Net (2015→2016) "
        "using ONLY the public tool interface defined in tools_augmented.py."
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate the target *company* via a keyword search -> surrogate key.
    # ------------------------------------------------------------------
    candidate_companies = search_companies("fidelity")
    company_name = _select_single(candidate_companies, "company name containing 'fidelity'")
    company_id = get_company_id(company_name)
    if company_id is None:
        raise RuntimeError("Internal error: unable to map company name to ID even though it was just discovered.")

    # ------------------------------------------------------------------
    # 2. Discover the canonical *line-item code* for Total Trade Receivables Net.
    #    We purposefully avoid hard-coding the exact snake_case to remain robust
    #    to potential schema tweaks.
    # ------------------------------------------------------------------
    keywords = ["total", "trade", "receivables", "net"]
    line_item_candidates = find_line_item_codes_by_keywords(keywords)
    line_item_code = _select_single(line_item_candidates, "line item for Total Trade Receivables Net")

    # ------------------------------------------------------------------
    # 3. Fetch the numeric amounts for 2015 and 2016 (values are in USD millions).
    # ------------------------------------------------------------------
    amount_2016 = get_financial_amount(company_id, line_item_code, 2016)
    amount_2015 = get_financial_amount(company_id, line_item_code, 2015)

    if amount_2016 is None or amount_2015 is None:
        raise RuntimeError("Required financial data not found in the augmented DB.")

    # ------------------------------------------------------------------
    # 4. Compute the year-over-year percentage change and format nicely.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(amount_2016, amount_2015)
    answer = format_as_whole_percent(pct_change)

    # ------------------------------------------------------------------
    # 5. Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
