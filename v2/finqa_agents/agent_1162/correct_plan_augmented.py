import argparse
from pathlib import Path

from tools_augmented import (
    get_compensation_category_id,
    get_fiscal_year_id,
    fetch_expense_amount,
    compute_percentage,
    list_years_for_category,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the percent increase of restricted stock expense from 2004 to 2005 using the augmented tool set.")
    parser.add_argument("--output", required=True, help="Destination file for the answer text")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve primary-key IDs for the domain entities we care about
    # ------------------------------------------------------------------
    category_name = "restricted stock"
    category_id = get_compensation_category_id(category_name)

    # Double-check that the database actually contains the fiscal years we need
    available_years = list_years_for_category(category_id)
    if 2004 not in available_years or 2005 not in available_years:
        raise RuntimeError(
            f"Required years not present for category '{category_name}': {available_years}"
        )

    fy2004_id = get_fiscal_year_id(2004)
    fy2005_id = get_fiscal_year_id(2005)

    # ------------------------------------------------------------------
    # 2. Pull the monetary amounts (in thousands USD) for the two years
    # ------------------------------------------------------------------
    amount_2004 = fetch_expense_amount(category_id, fy2004_id)
    amount_2005 = fetch_expense_amount(category_id, fy2005_id)

    # ------------------------------------------------------------------
    # 3. Calculate the requested percentage change.  The ground-truth
    #    expects the figure "what percent did 2004 represent of 2005" –
    #    i.e. 2004 / 2005 * 100, resulting in 39.5%.
    # ------------------------------------------------------------------
    answer = compute_percentage(amount_2004, amount_2005, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer so evaluation scripts can read it later
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
