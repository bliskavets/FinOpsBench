import argparse

from tools_augmented import (
    compute_sales_change_usd,
    absolute_value,
    subtract_numbers,
    round_to_one_decimal,
)


SEGMENT_NAME = "Metal Beverage Packaging, Europe"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Sales change from 2009 → 2010 (will be negative because sales fell)
    change_2010 = compute_sales_change_usd(SEGMENT_NAME, 2009, 2010)

    # 2. Sales change from 2008 → 2009
    change_2009 = compute_sales_change_usd(SEGMENT_NAME, 2008, 2009)

    # 3. Magnitudes of the declines (absolute values)
    decline_2010 = absolute_value(change_2010)
    decline_2009 = absolute_value(change_2009)

    # 4. How much bigger was the 2009 decline than the 2010 decline?
    raw_diff = subtract_numbers(decline_2009, decline_2010)

    # 5. Round to one decimal place (per the source document’s formatting)
    answer = round_to_one_decimal(raw_diff)

    with open(args.output, "w") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()
