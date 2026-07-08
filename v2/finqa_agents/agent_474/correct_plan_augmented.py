import argparse

# High-level helper functions ("tools") exposed to the agent
from tools_augmented import (
    list_all_companies,
    get_period_end_date,
    get_cash_flow_amount,
    get_absolute_cash_flow_amount,
    compute_percentage,
)

###############################################################################
# Deterministic solution for the *augmented* environment                      #
###############################################################################
# Question (human reference):
#   As of December 31 2017 what was the percent of the net cash *used for
#   investing activities* to the net cash *provided by operating activities*?
#
# Available information in the augmented DB:
#   • There are multiple companies (one of them is the target; others are noise).
#   • Every company has fiscal-year records with an ISO period-end date.
#   • Cash-flow amounts are stored per (company, year, category).
#
# PLAN
# -----
# 1. Enumerate all companies via list_all_companies().  From their metadata,
#    identify the one whose name contains the keyword "TargetCo" – that is the
#    entity we need (this avoids hard-wiring the primary key).
# 2. Verify that its fiscal year 2017 closed on 2017-12-31.  This guards
#    against selecting a wrong fiscal period for companies with non-calendar
#    fiscal years (even though, in the synthetic dataset, only the target
#    company has that exact date).
# 3. Retrieve two figures for ticker=TCO & year=2017:
#       a) operating   – signed amount (positive inflow)
#       b) investing   – *absolute* amount (we need magnitude, not sign)
# 4. Compute |investing| / operating × 100, rounded to one decimal place.
# 5. Persist the resulting string (e.g. "71.3%") to the path specified by
#    --output so that the evaluation harness can compare it with the answer
#    produced by the agent under test.
###############################################################################

def _detect_target_ticker() -> str:
    """Return the ticker symbol of the company whose *name* includes
    the substring "TargetCo" (case-insensitive).
    """
    companies = list_all_companies()
    for info in companies:
        if "targetco" in info["name"].lower():
            return info["ticker"]
    raise RuntimeError("Target company not found in the synthetic database.")


def main(output_path: str) -> None:
    # Step 1: find the correct company
    ticker = _detect_target_ticker()  # should yield "TCO"

    # Step 2: make sure FY-2017 ended on 31-Dec-2017 (extra safety check)
    fy_end = get_period_end_date(ticker, 2017)
    assert fy_end == "2017-12-31", (
        f"Unexpected period-end for {ticker} FY-2017: {fy_end}")

    # Step 3: obtain the two cash-flow numbers (in millions USD)
    operating_2017 = get_cash_flow_amount(ticker, 2017, "operating")  # +22 110
    investing_2017_abs = get_absolute_cash_flow_amount(ticker, 2017, "investing")  # 15 762 (abs)

    # Step 4: convert to percentage string with one decimal place
    answer = compute_percentage(investing_2017_abs, operating_2017, decimals=1)  # "71.3%"

    # Step 5: write answer for the evaluator
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


###############################################################################
# CLI wrapper                                                                 #
###############################################################################
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Deterministic solver using the augmented tool-set")
    parser.add_argument(
        "--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    main(args.output)
