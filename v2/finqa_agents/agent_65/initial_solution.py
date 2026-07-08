import argparse
import json


def compute_cib_percentage():
    """Compute 2016 percentage of CIB markets NII over total NII (managed basis)."""
    # Values extracted from the provided table for 2016 (in millions)
    net_interest_income_managed = 47292  # $ 47,292 million
    cib_markets_net_interest_income = 6334  # $ 6,334 million

    percentage = (cib_markets_net_interest_income / net_interest_income_managed) * 100
    # Round to one decimal place as shown in the answer (13.4%)
    return round(percentage, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    result = f"{compute_cib_percentage()}%"

    # Write the answer out as plain text
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
