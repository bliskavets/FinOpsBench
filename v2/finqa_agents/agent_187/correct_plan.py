import argparse

# Import the tools we prepared in step 3
from tools import (
    get_price_for_entity_and_year,
    compute_percentage_decrease,
    compute_absolute_difference,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage variation")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # 1. Fetch raw figures for the two entities for 2017 and 2018
    jpm_2017 = get_price_for_entity_and_year("jpmorgan_chase", 2017)
    jpm_2018 = get_price_for_entity_and_year("jpmorgan_chase", 2018)

    sp500_2017 = get_price_for_entity_and_year("s&p_500_index", 2017)
    sp500_2018 = get_price_for_entity_and_year("s&p_500_index", 2018)

    # 2. Compute the percentual decrease for each entity
    jpm_decrease_pct = compute_percentage_decrease(jpm_2017, jpm_2018)
    sp500_decrease_pct = compute_percentage_decrease(sp500_2017, sp500_2018)

    # 3. Calculate the absolute variation between the two decreases
    variation_pct = compute_absolute_difference(jpm_decrease_pct, sp500_decrease_pct)

    # 4. Format the result as a percentage string with one decimal place
    answer = format_as_percentage(variation_pct, decimals=1)

    # 5. Persist the answer so the test harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()