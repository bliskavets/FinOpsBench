import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script demonstrates the "gold" (oracle) reasoning chain that converts the
# raw facts stored inside `synthetic_finance.db` into the final answer to the
# question:
#
#     "As of December 31, 2012, what was the year-to-date percent of the share
#      repurchase under the program for $4.2 billion?"
#
# The computation proceeds in four logical steps:
#   1. Fetch cumulative shares repurchased (in millions) for the date
#      "2012-12-31" using TOOL #1.
#   2. Fetch cumulative cash spent (in billions of USD) for the same date using
#      TOOL #2.
#   3. Derive the raw ratio (shares-per-USD on a million/million basis) via
#      TOOL #3.
#   4. Convert the ratio into a human-readable percentage string via TOOL #4.
#
# The result is written to the path supplied via the `--output` CLI argument.
# -----------------------------------------------------------------------------

from tools import (
    get_total_shares_repurchased,
    get_total_cash_spent,
    compute_repurchase_ratio,
    ratio_to_percentage_string,
)


AS_OF_DATE = "2012-12-31"  # ISO-8601 date reference used throughout


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    output_path = Path(args.output)

    # --------------------------------------------------------------
    # 1. Retrieve raw programme metrics from the database via tools
    # --------------------------------------------------------------
    shares_millions = get_total_shares_repurchased(AS_OF_DATE)
    cash_billions = get_total_cash_spent(AS_OF_DATE)

    # --------------------------------------------------------------
    # 2. Compute ratio (shares-per-USD)
    # --------------------------------------------------------------
    ratio = compute_repurchase_ratio(shares_millions, cash_billions)

    # --------------------------------------------------------------
    # 3. Format as percentage with one decimal place
    # --------------------------------------------------------------
    answer = ratio_to_percentage_string(ratio, decimals=1)

    # --------------------------------------------------------------
    # 4. Persist answer for evaluation harness
    # --------------------------------------------------------------
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
