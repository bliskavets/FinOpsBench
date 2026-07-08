import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# correct_plan_augmented.py
# -----------------------------------------------------------------------------
# This script represents the "oracle" reasoning chain for the AUGMENTED
# synthetic environment.  It demonstrates – through a series of explicit tool
# calls – how a competent agent can arrive at the correct answer ("1.3%") to
# the question:
#
#     "As of December 31, 2012, what was the year-to-date percent of the share
#      repurchase under the program for $4.2 billion?"
#
# The path intentionally walks through several tools so that the solution is
# multi-hop:
#
#   1. Identify the relevant programme (keyword search – TOOL A).
#   2. Pull cumulative share and cash metrics for that programme on the target
#      date (TOOLS B & C).
#   3. Convert cash from billions → millions (TOOL D).
#   4. Compute the raw ratio (shares-per-USD, TOOL E).
#   5. Format the figure as a percentage string (TOOL F).
# -----------------------------------------------------------------------------

from tools_augmented import (
    find_program_id_by_keyword,          # TOOL A
    get_cumulative_shares_mn,            # TOOL B
    get_cumulative_cash_bn,              # TOOL C
    convert_bn_to_mn,                    # TOOL D
    compute_ratio_shares_per_usd,        # TOOL E
    ratio_to_percentage,                 # TOOL F
)

# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------

AS_OF_DATE = "2012-12-31"       # ISO-8601 date string referenced in the Q&A
KEYWORD    = "2010"             # distinctive keyword to locate the programme

# -----------------------------------------------------------------------------
# Main logic
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where answer will be written")
    args = parser.parse_args()
    output_path = Path(args.output)

    # ----------------------------------------------------------
    # 1. Locate the unique programme relevant to the disclosure.
    # ----------------------------------------------------------
    program_id = find_program_id_by_keyword(KEYWORD)

    # ------------------------------------------------------------------
    # 2. Fetch cumulative *shares* and *cash* metrics for 2012-12-31.
    # ------------------------------------------------------------------
    shares_mn = get_cumulative_shares_mn(program_id, AS_OF_DATE)   # millions
    cash_bn   = get_cumulative_cash_bn(program_id, AS_OF_DATE)     # billions

    # -----------------------------------------------
    # 3. Unit conversion: billions → millions (USD).
    # -----------------------------------------------
    cash_mn = convert_bn_to_mn(cash_bn)

    # -----------------------------------------------
    # 4. Compute ratio (shares-per-USD, Mn/Mn basis).
    # -----------------------------------------------
    ratio = compute_ratio_shares_per_usd(shares_mn, cash_mn)

    # -----------------------------------------------
    # 5. Express as percentage, 1 decimal place.
    # -----------------------------------------------
    answer = ratio_to_percentage(ratio, decimals=1)

    # ------------------------------------------------
    # 6. Persist answer for evaluation harness.
    # ------------------------------------------------
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
