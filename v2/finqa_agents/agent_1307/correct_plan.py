import argparse

# Import the helper tools crafted in step-3
from tools import (
    get_property_valuation,
    get_company_interest_percent,
    convert_percent_to_fraction,
    convert_millions_to_dollars,
    multiply_values,
)


PROPERTY_NAME = "521 fifth avenue"  # The acquisition we are interested in


def compute_company_share() -> int:
    """Compute the company’s dollar share of the 521 Fifth Avenue transaction.

    Steps (mirrors the tool chain the agent is expected to discover):
        1. Retrieve the total valuation of the property (in millions USD).
        2. Retrieve the percentage economic interest the company acquired.
        3. Convert that percentage to a decimal fraction.
        4. Convert the valuation from millions to plain dollars.
        5. Multiply the two figures to obtain the company’s share in dollars.
    """
    valuation_million = get_property_valuation(PROPERTY_NAME)  # step-1
    percent_interest = get_company_interest_percent(PROPERTY_NAME)  # step-2

    interest_fraction = convert_percent_to_fraction(percent_interest)  # step-3
    valuation_dollars = convert_millions_to_dollars(valuation_million)  # step-4

    share_dollars = multiply_values(interest_fraction, valuation_dollars)  # step-5

    # Round to nearest whole dollar to avoid FP artefacts and cast to int.
    return int(round(share_dollars))


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan – compute company share for 521 Fifth Avenue acquisition."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer = str(compute_company_share())

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
