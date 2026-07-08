import argparse, math

from tools import (
    get_commitment_amount_for_year,
    get_total_contractual_commitments,
)

"""
This script represents the *reference solution* that an automated agent is
expected to discover by invoking the available tools.  It intentionally
follows a multi-step reasoning chain:

1. Ask the tool for the amount committed for the single calendar bucket
   labelled "2017".
2. Ask another tool for the grand total of commitments across **all** years.
3. Compute the relative share of 2017 as a percentage of the grand total.
4. Round **down** to the nearest whole percent, because the annual report
   presents percentages as whole numbers and the true ratio (≈8.77 %) should
   map to "8%".
5. Persist the answer in the file path supplied via --output.
"""

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # --- Step 1: fetch the 2017 amount (in millions) -----------------------
    amt_2017 = get_commitment_amount_for_year("2017")

    # --- Step 2: fetch the grand total amount (in millions) ---------------
    grand_total = get_total_contractual_commitments()

    # --- Step 3: compute percentage contribution --------------------------
    raw_percent = (amt_2017 / grand_total) * 100.0

    # Floor to the nearest integer to match disclosure convention ("8%")
    percent_whole = math.floor(raw_percent + 1e-12)  # guard for FP error
    answer = f"{percent_whole}%"

    # --- Step 4: write result --------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()