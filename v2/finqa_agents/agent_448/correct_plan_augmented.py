import argparse

from tools_augmented import (
    get_year_dim_id,
    get_metric_dim_id,
    get_metric_amount,
    subtract,
    divide,
    multiply,
)


TARGET_METRIC_NAME = "net_income_noncontrolling"  # canonical name stored in dim_metric


def main():
    parser = argparse.ArgumentParser(
        description="Reference solution (augmented DB) for computing the percentage increase of net income attributable to non-controlling interests from 2008 to 2009."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve surrogate keys for the fiscal years we need
    # ------------------------------------------------------------------
    year_id_2008 = get_year_dim_id(2008)
    year_id_2009 = get_year_dim_id(2009)

    # ------------------------------------------------------------------
    # 2. Resolve the metric_id for the target metric
    # ------------------------------------------------------------------
    metric_id = get_metric_dim_id(TARGET_METRIC_NAME)

    # ------------------------------------------------------------------
    # 3. Fetch the raw metric amounts (stored in millions of USD)
    # ------------------------------------------------------------------
    amount_2008 = get_metric_amount(year_id_2008, metric_id)
    amount_2009 = get_metric_amount(year_id_2009, metric_id)

    # ------------------------------------------------------------------
    # 4. Compute absolute difference, convert to percentage change
    #     This intentionally chains the arithmetic helper tools to enforce
    #     multi-hop reasoning.
    # ------------------------------------------------------------------
    diff = subtract(amount_2009, amount_2008)
    ratio = divide(diff, amount_2008)
    percent_value = multiply(ratio, 100.0)

    # ------------------------------------------------------------------
    # 5. Format result (one decimal place + percent sign) and persist
    # ------------------------------------------------------------------
    answer = f"{percent_value:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
