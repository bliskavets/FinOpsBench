import argparse
from tools_augmented import (
    get_quarter_of_month,
    get_monthly_shares_purchased_thousands,
    get_quarter_total_shares_thousands,
    calculate_percentage,
)

"""correct_plan_augmented.py
--------------------------------------------------
Derive the percentage of shares repurchased in December 2018 relative to the
entire fourth-quarter 2018 repurchases using ONLY the public tools exposed in
`tools_augmented.py`.

The path intentionally chains several tool calls so that an autonomous agent
is forced to:
  1. Discover the fiscal quarter for December.
  2. Retrieve the granular December-2018 repurchase figure.
  3. Fetch the quarter aggregate for that same year/quarter.
  4. Combine the two pieces via a dedicated percentage helper.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of December 2018 share repurchases within Q4 2018 total."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Identify the quarter that December belongs to (tool call)
    # ------------------------------------------------------------------
    qtr = get_quarter_of_month("December")  # Expected → 4

    # ------------------------------------------------------------------
    # STEP 2 – Retrieve atomic figures (two tool calls)
    # ------------------------------------------------------------------
    december_shares_thousands = get_monthly_shares_purchased_thousands("December", 2018)
    qtr_total_shares_thousands = get_quarter_total_shares_thousands(2018, qtr)

    # ------------------------------------------------------------------
    # STEP 3 – Compute the required percentage (tool call)
    # ------------------------------------------------------------------
    percent = calculate_percentage(december_shares_thousands, qtr_total_shares_thousands, decimals=1)

    answer = f"{percent}%"

    # ------------------------------------------------------------------
    # STEP 4 – Persist answer for evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
