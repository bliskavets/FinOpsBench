import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Corrected plan – step-4
# ---------------------------------------------------------------------------
# The previous implementation relied on the helper function
# ``get_quarterly_total_shares`` but the underlying database stores the
# quarterly aggregate as the literal period name "total fourth quarter" *without*
# the year.  Because the helper concatenated the year ("total fourth quarter
# 2010") the lookup failed and an exception was raised.
#
# Rather than changing the shared tool-layer we make the plan more robust by
# computing the fourth-quarter aggregate ourselves – we already have a tool that
# returns the monthly figures.  Summing October, November and December gives us
# the same number whilst avoiding the brittle string matching.
# ---------------------------------------------------------------------------

from tools import (
    get_monthly_shares_purchased,
    calculate_percentage,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute what portion of the total shares repurchased in the fourth "
            "quarter of 2010 occurred during October 2010.  The result is "
            "returned as a percentage string rounded to one decimal place."
        )
    )
    parser.add_argument(
        "--output", required=True, help="File where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Retrieve the monthly share-repurchase figures for Q4-2010.
    # ------------------------------------------------------------------
    october_shares = get_monthly_shares_purchased("october 2010")
    november_shares = get_monthly_shares_purchased("november 2010")
    december_shares = get_monthly_shares_purchased("december 2010")

    q4_total_shares = october_shares + november_shares + december_shares

    # ------------------------------------------------------------------
    # 2️⃣  Convert to the requested percentage format (one decimal place).
    # ------------------------------------------------------------------
    answer = calculate_percentage(october_shares, q4_total_shares, decimals=1)

    # ------------------------------------------------------------------
    # 3️⃣  Persist the answer so that the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
