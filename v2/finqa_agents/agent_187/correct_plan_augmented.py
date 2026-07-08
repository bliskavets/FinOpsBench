import argparse

# Import augmented tools
from tools_augmented import (
    get_price,
    calculate_percentage_decrease,
    absolute_difference,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the variation between the percentage decreases of JPMorgan Chase and the S&P 500 index between 2017 and 2018."
    )
    parser.add_argument(
        "--output", required=True, help="File where the computed answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Fetch raw price figures for both entities
    # ------------------------------------------------------------------
    jpm_2017 = get_price("jpmorgan_chase", 2017)
    jpm_2018 = get_price("jpmorgan_chase", 2018)

    sp500_2017 = get_price("s&p_500_index", 2017)
    sp500_2018 = get_price("s&p_500_index", 2018)

    # ------------------------------------------------------------------
    # Step 2 – Compute the individual percentage decreases
    # ------------------------------------------------------------------
    jpm_pct_decrease = calculate_percentage_decrease(jpm_2017, jpm_2018)
    sp500_pct_decrease = calculate_percentage_decrease(sp500_2017, sp500_2018)

    # ------------------------------------------------------------------
    # Step 3 – Compute the absolute variation between the two decreases
    # ------------------------------------------------------------------
    variation_pct = absolute_difference(jpm_pct_decrease, sp500_pct_decrease)

    # ------------------------------------------------------------------
    # Step 4 – Format the final answer
    # ------------------------------------------------------------------
    answer = format_percentage(variation_pct, decimals=1)

    # Persist result so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
