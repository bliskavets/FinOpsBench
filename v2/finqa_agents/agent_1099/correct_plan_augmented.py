import argparse
import os

from tools_augmented import (
    get_metric_value_by_name,
    compute_operating_income_return,
)

# ---------------------------------------------------------------------------
# Correct plan for AUGMENTED environment (non-agentic)
# ---------------------------------------------------------------------------
# Steps
# 1. For the segment "performance and applied coatings" retrieve 2005 net sales
#    and 2005 segment income figures via the convenience tool
#    `get_metric_value_by_name`.  This internally performs two DB look-ups
#    (segment→id and metric→id) ensuring our reasoning chain remains multi-hop.
# 2. Compute the operating-income return (margin) using the dedicated helper
#    `compute_operating_income_return`.
# 3. Format the result to one decimal place followed by a percent sign and
#    persist to the output path passed on the CLI.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    SEGMENT = "performance and applied coatings"
    YEAR = 2005

    # --- Step 1: obtain raw numbers ---------------------------------------
    net_sales = get_metric_value_by_name(SEGMENT, "net_sales", YEAR)
    segment_income = get_metric_value_by_name(SEGMENT, "segment_income", YEAR)

    # --- Step 2: compute margin -------------------------------------------
    margin_pct = compute_operating_income_return(net_sales, segment_income)

    # --- Step 3: format and write -----------------------------------------
    answer = f"{margin_pct:.1f}%"
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()