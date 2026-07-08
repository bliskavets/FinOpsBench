import argparse
from tools import (
    get_total_tier1_common_under_basel3,
    get_current_tier1_common_ratio,
    get_minimum_required_ratio,
)


def compute_minimum_tier1_common():
    """Return the minimum Tier 1 common equity (in millions) required to meet
    the 6.5 % Basel III standard, based on information retrievable via the
    available tools.

    Steps
    -----
    1.   Obtain the firm’s reported Tier 1 common equity under Basel III.
    2.   Obtain the firm’s current Tier 1 common ratio (Basel III –
         standardised approach) and the regulatory minimum ratio (6.5 %).
    3.   Scale the reported amount down in proportion to the ratio change:

            minimum_amount = reported_amount * min_ratio / current_ratio

         The result is rounded to the nearest million because all figures in
         the database are expressed in whole millions.
    """

    # 1. Amount of Tier 1 Common Equity under Basel III (in millions)
    tier1_common_mn = get_total_tier1_common_under_basel3()  # 151 202

    # 2. Ratios (in percent)
    current_ratio = get_current_tier1_common_ratio()  # 9.4
    minimum_ratio = get_minimum_required_ratio()      # 6.5

    # 3. Scale the amount to the minimum ratio
    scaled_amount = round(tier1_common_mn * minimum_ratio / current_ratio)

    return str(scaled_amount)  # ‘104554’


def main():
    parser = argparse.ArgumentParser(
        description="Compute the required minimum Tier 1 common equity under the 6.5 % Basel III standard."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_minimum_tier1_common()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
