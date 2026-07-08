import argparse
from datetime import date

from tools_augmented import (
    get_company_id_by_ticker,
    get_quarter_id,
    get_price_stat,
    get_trading_day_id,
    get_trading_day_price,
    percentage_change,
)


"""
correct_plan_augmented.py
=========================
This script reproduces — using ONLY the public surface provided by
`tools_augmented.py` — the full reasoning chain that leads to the numerical
answer requested by the target question:

    "What is the growth rate in the price of shares from the lowest value
     during the quarter ended December 31, 2004 and the closing price on
     March 18, 2005?"

Steps (all via tools):
1. Identify the internal `company_id` for the registrant (ticker symbol
   hard-coded as "REG" inside the augmented DB generator).
2. Locate the quarter row that corresponds to fiscal year 2004, Q4.
3. Retrieve the LOW statistic for that quarter.
4. Retrieve the CLOSING price on 2005-03-18.
5. Compute the percentage growth, rounded to one decimal place.
6. Write the formatted answer (e.g. "23.7%") to the output file supplied by
   `--output`.

NOTE:  The step-by-step procedure purposefully mirrors what an autonomous agent
would have to do.  The only difference is that we already *know* the correct
company ticker and quarter parameters, whereas the agent will have to discover
(or reason about) them at runtime.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # -------------------------------------------------------------------
    # 1. Resolve company → company_id
    # -------------------------------------------------------------------
    company_id = get_company_id_by_ticker("REG")  # Registrant Corp.

    # -------------------------------------------------------------------
    # 2. Quarter lookup: fiscal year 2004, quarter number 4 (i.e. Q4)
    # -------------------------------------------------------------------
    q4_2004_id = get_quarter_id(company_id, fiscal_year=2004, quarter_no=4)

    # -------------------------------------------------------------------
    # 3. Obtain the LOW price recorded for that quarter.
    # -------------------------------------------------------------------
    low_price_q4_2004 = get_price_stat(q4_2004_id, "low")

    # -------------------------------------------------------------------
    # 4. Retrieve closing price on 18 March 2005.
    # -------------------------------------------------------------------
    trade_date_str = date(2005, 3, 18).isoformat()  # "2005-03-18"
    trading_day_id = get_trading_day_id(company_id, trade_date_str)
    closing_price_mar_18_2005 = get_trading_day_price(trading_day_id, "close")

    # -------------------------------------------------------------------
    # 5. Compute percentage growth.
    # -------------------------------------------------------------------
    growth_pct = percentage_change(low_price_q4_2004, closing_price_mar_18_2005)

    answer = f"{growth_pct}%"  # e.g. "23.7%"

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()