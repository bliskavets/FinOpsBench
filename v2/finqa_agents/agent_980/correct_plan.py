import argparse
from tools import (
    get_financial_metric_amount,
    calculate_percentage_change,
    format_percentage,
)

def main(output_path: str):
    """Compute the required percentage increase and persist the answer."""
    metric_name = "interest net of capitalized interest"

    # 1. Retrieve required metric amounts for 2016 and 2017 via the provided tools.
    amount_2016 = get_financial_metric_amount(2016, metric_name)
    amount_2017 = get_financial_metric_amount(2017, metric_name)

    # 2. Calculate percentage change using the helper tool.
    pct_increase = calculate_percentage_change(amount_2016, amount_2017)

    # 3. Format the numeric answer into the requested percentage string.
    answer_str = format_percentage(pct_increase, decimals=3)

    # 4. Write answer to the designated output file.
    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()
    main(args.output)
