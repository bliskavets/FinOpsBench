#!/usr/bin/env python3
"""
correct_plan_augmented.py
-------------------------
Ground-truth solution for the *augmented* environment.  It mirrors the
multi-step reasoning path that an autonomous tool-using agent is
expected to discover when answering

    "What was the percent of the change in the unrecognized tax benefits
     from 2008 to 2009?"

Compared with the initial version, the required figures now live in a
more complex schema (quarterly table, multiple companies).  The plan
implemented here deliberately walks through several tools from
*tools_augmented.py* so that:

1. It looks up Aon's internal primary key via the human-readable name;
2. It fetches the Q4 balances for 2008 and 2009;
3. It computes the percentage change;
4. It formats the number as a percentage string with one decimal; and
5. It persists the answer to the path supplied via --output.

No literal answer string is hard-coded – if the underlying data change,
this script will still compute the correct result as long as the tools
behave according to their contracts.
"""

import argparse
from pathlib import Path

from tools_augmented import (
    get_company_id_by_name,
    get_quarterly_tax_benefit_balance,
    compute_percentage_change,
    format_as_percent,
)

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reference solution using the augmented tool-set",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the answer string will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------
    # 1. Identify the company in the DB
    # ------------------------------------------------------------
    company_id = get_company_id_by_name("Aon")

    # ------------------------------------------------------------
    # 2. Retrieve the relevant quarter-end balances (Q4 = year-end)
    # ------------------------------------------------------------
    balance_2008_q4 = get_quarterly_tax_benefit_balance(company_id, year=2008, quarter=4)
    balance_2009_q4 = get_quarterly_tax_benefit_balance(company_id, year=2009, quarter=4)

    # ------------------------------------------------------------
    # 3. Compute the percentage change (negative -> decrease)
    # ------------------------------------------------------------
    percent_change = compute_percentage_change(balance_2008_q4, balance_2009_q4)

    # ------------------------------------------------------------
    # 4. Human-friendly formatting (one decimal place + "%")
    # ------------------------------------------------------------
    answer_str = format_as_percent(percent_change, decimals=1)

    # ------------------------------------------------------------
    # 5. Persist so the grader can verify it
    # ------------------------------------------------------------
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
