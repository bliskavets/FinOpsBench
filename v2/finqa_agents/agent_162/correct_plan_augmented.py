import argparse

from tools_augmented import (
    get_risk_category_id,
    get_fiscal_year_id,
    get_var_value,
)


def solve_question() -> str:
    """Answer whether 2016 average daily VaR for interest-rate risk exceeded
    that of equity-price risk.

    The augmented DB uses integer surrogate keys, therefore the procedure is:
    1. Resolve human-readable names (risk category + calendar year) to their
       internal identifiers with `get_risk_category_id` / `get_fiscal_year_id`.
    2. Fetch the numeric VaR values for the metric name ``avg_daily_var``.
    3. Compare and output "yes"/"no".
    """

    # Step 1 – translate to primary keys
    cid_interest = get_risk_category_id("interest rates")
    cid_equity = get_risk_category_id("equity prices")
    year_id_2016 = get_fiscal_year_id(2016)

    # Step 2 – fetch metric values (in $ millions)
    interest_var = get_var_value(cid_interest, year_id_2016, "avg_daily_var")
    equity_var = get_var_value(cid_equity, year_id_2016, "avg_daily_var")

    # Step 3 – compare
    return "yes" if interest_var > equity_var else "no"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for VaR comparison (augmented DB).")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = solve_question()
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()