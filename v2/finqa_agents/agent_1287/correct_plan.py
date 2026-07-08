import argparse

from tools import (
    compute_sales_change,
    absolute_value,
    subtract_numbers,
    round_to_one_decimal,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # 1. Compute year-over-year sales deltas (millions of USD).
    #    Negative numbers indicate decreases.
    change_2010 = compute_sales_change(2009, 2010)  # 2010 vs. 2009
    change_2009 = compute_sales_change(2008, 2009)  # 2009 vs. 2008

    # 2. Convert to absolute magnitudes of the declines.
    decline_2010 = absolute_value(change_2010)  # 41.9
    decline_2009 = absolute_value(change_2009)  # 129.2

    # 3. Determine how much smaller the 2010 decline was than the 2009 decline.
    raw_result = subtract_numbers(decline_2009, decline_2010)  # 87.3

    # 4. Round to one decimal place as presented in the source document.
    final_answer = round_to_one_decimal(raw_result)  # 87.3

    # 5. Persist the answer as a plain string.
    with open(args.output, "w") as f_out:
        f_out.write(str(final_answer))


if __name__ == "__main__":
    main()