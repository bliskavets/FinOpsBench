import argparse
from tools_augmented import (
    get_annual_metric_amount,
    calculate_percentage_change,
    format_percentage,
)


def main(output_path: str):
    """Derive the requested percentage increase using the augmented tool set."""
    metric_name = "interest net of capitalized interest"

    # Step 1: Pull the annual 10-K metric amounts for 2016 and 2017 via tool abstraction.
    amount_2016 = get_annual_metric_amount(2016, metric_name)
    amount_2017 = get_annual_metric_amount(2017, metric_name)

    # Step 2: Compute the year-over-year percentage change.
    pct_increase = calculate_percentage_change(amount_2016, amount_2017)

    # Step 3: Format to three decimal places with trailing percent sign.
    answer_str = format_percentage(pct_increase, decimals=3)

    # Step 4: Persist answer.
    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()
    main(args.output)
