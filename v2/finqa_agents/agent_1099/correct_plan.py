import argparse
import os

from tools import (
    fetch_segment_id,
    get_segment_financials,
    compute_operating_income_return,
)

# ---------------------------------------------------------------------------
# Correct plan implementation (non-agentic)
# ---------------------------------------------------------------------------
# Strategy
# --------
# 1. Obtain the internal database id for the “performance and applied coatings”
#    business segment via `fetch_segment_id`.
# 2. Retrieve the 2005 financials (net sales & segment income) for that segment
#    using `get_segment_financials`.
# 3. Compute the operating-income return (margin) with
#    `compute_operating_income_return`.
# 4. Format the numeric answer to one decimal place followed by a percent sign
#    and persist it to the file supplied via the `--output` CLI argument.
#
# The script purposefully relies solely on the high-level tools as the future
# agent would do, mirroring the multi-hop reasoning path we expect.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Name & year are hard-coded per the task statement.
    SEGMENT_NAME = "performance and applied coatings"
    YEAR = 2005

    # Step 1: map segment name to id
    segment_id = fetch_segment_id(SEGMENT_NAME)

    # Step 2: pull required financial numbers
    fin = get_segment_financials(segment_id, YEAR)
    net_sales = fin["net_sales_millions"]
    seg_income = fin["segment_income_millions"]

    # Step 3: compute the margin as a percentage
    margin_pct = compute_operating_income_return(net_sales, seg_income)

    # Step 4: format – match reference answer precision (one decimal place)
    answer = f"{margin_pct:.1f}%"

    # Persist answer
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()