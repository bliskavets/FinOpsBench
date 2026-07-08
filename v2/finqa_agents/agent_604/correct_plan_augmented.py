import argparse

# Import ONLY the public tools from the augmented toolkit
from tools_augmented import (
    get_quarter_date_range,
    sum_repurchase_shares_in_date_range,
    sum_repurchase_cost_in_date_range,
    compute_average_price_per_share,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the average cost per share for Q1-2008 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File in which to store the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP-1  Get exact date boundaries for fiscal Q1-2008
    # ------------------------------------------------------------------
    start_date, end_date = get_quarter_date_range(2008, "Q1")

    # ------------------------------------------------------------------
    # STEP-2  Aggregate *all* repurchase executions that fall inside the
    #         quarter.  We deliberately go through the fine-grained batch
    #         tables (two hops) rather than the legacy aggregated table
    #         which contains inaccurate numbers.
    # ------------------------------------------------------------------
    total_shares = sum_repurchase_shares_in_date_range(start_date, end_date)  # absolute # of shares
    total_cost   = sum_repurchase_cost_in_date_range(start_date, end_date)    # absolute USD cost

    # ------------------------------------------------------------------
    # STEP-3  Compute the average price per share in USD
    # ------------------------------------------------------------------
    average_price = compute_average_price_per_share(total_shares, total_cost)

    # ------------------------------------------------------------------
    # STEP-4  Persist the answer formatted with two decimal places
    # ------------------------------------------------------------------
    answer = f"{average_price:.2f}"
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)

if __name__ == "__main__":
    main()
