import argparse

# Import the high-level tools that abstract away the DB and maths
from tools import (
    get_basic_net_income_loss_attributable_to_common_shareholders,
    get_diluted_net_income_loss_attributable_to_common_shareholders,
    calculate_percentage_ratio,
    format_ratio_as_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Compute requested financial percentage for 2008.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    target_year = 2008

    # 1. Retrieve the two required metrics through the provided tools (1st hop each)
    basic_val = get_basic_net_income_loss_attributable_to_common_shareholders(target_year)
    diluted_val = get_diluted_net_income_loss_attributable_to_common_shareholders(target_year)

    # 2. Calculate the percentage relationship (3rd hop)
    ratio = calculate_percentage_ratio(basic_val, diluted_val)

    # 3. Turn it into the required string representation (4th hop)
    answer = format_ratio_as_percentage(ratio, decimals=1)

    # 4. Persist the answer
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
