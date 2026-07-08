"""correct_plan_augmented.py

Reference solution for the *augmented* environment.
---------------------------------------------------
Using ONLY the public API offered in `tools_augmented.py`, this script
retrieves the beginning- and ending-of-year balances for Advance Auto
Parts, Inc.’s allowance for doubtful accounts receivable during fiscal
year 2015, computes the percentage change, and writes the formatted
answer to the file supplied via `--output`.

The step sequence intentionally demonstrates a multi-hop tool usage that
an agent is expected to reproduce (or improve upon).
"""

from __future__ import annotations

import argparse
from typing import List

from tools_augmented import (
    list_companies,
    list_fiscal_years,
    get_fiscal_period_id,
    fetch_allowance_balance,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Constants that reflect the natural-language wording of the question
# ---------------------------------------------------------------------------
TARGET_COMPANY = "Advance Auto Parts, Inc."
TARGET_FISCAL_YEAR = 2015  # “during 2015” in the schedule wording


def _select_company(companies: List[str]) -> str:
    """Return the exact company name that matches *TARGET_COMPANY* (case-insensitive)."""
    for name in companies:
        if name.lower() == TARGET_COMPANY.lower():
            return name  # return the canonical spelling as stored in DB
    raise ValueError("Target company not found in DB – data generation bug?")


def main(output_path: str):
    # 1) Discover what companies exist and pick the one we care about.
    available_companies = list_companies()
    company_name_in_db = _select_company(available_companies)

    # 2) Enumerate fiscal years for that company and verify that 2015 exists.
    fiscal_years = list_fiscal_years(company_name_in_db)
    if TARGET_FISCAL_YEAR not in fiscal_years:
        raise ValueError("Fiscal year 2015 missing for Advance Auto Parts – DB corrupt?")

    # 3) Obtain a DB primary-key that uniquely identifies the (company, year) tuple.
    fiscal_period_id = get_fiscal_period_id(company_name_in_db, TARGET_FISCAL_YEAR)

    # 4) Retrieve beginning and ending balances.
    begin_balance = fetch_allowance_balance(fiscal_period_id, "begin")
    end_balance = fetch_allowance_balance(fiscal_period_id, "end")

    # 5) Calculate the percentage change with one-decimal precision.
    pct_change = calculate_percentage_change(begin_balance, end_balance)
    answer = f"{pct_change}%"  # matches the formatting used in earlier steps

    # 6) Persist the answer for the evaluation harness.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the ground-truth answer for the augmented environment."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()
    main(args.output)
