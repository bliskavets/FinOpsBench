import argparse

from tools_augmented import (
    get_instrument_ids_by_maturity_year,
    sum_principal_amounts,
    calculate_ratio,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute ratio of floating-rate notes maturing 2015 vs 2016 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: fetch IDs of floating-rate instruments maturing in 2015 & 2016
    # ------------------------------------------------------------------
    ids_2015 = get_instrument_ids_by_maturity_year(2015, rate_type="Floating")
    ids_2016 = get_instrument_ids_by_maturity_year(2016, rate_type="Floating")

    # ------------------------------------------------------------------
    # Step 2: aggregate principal amounts for each year (should be single ids
    # but the code is robust to multiple matches)
    # ------------------------------------------------------------------
    amt_2015 = sum_principal_amounts(ids_2015)
    amt_2016 = sum_principal_amounts(ids_2016)

    # ------------------------------------------------------------------
    # Step 3: compute the ratio and format to two decimals
    # ------------------------------------------------------------------
    ratio = calculate_ratio(amt_2015, amt_2016, decimals=2)

    # ------------------------------------------------------------------
    # Step 4: persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    main()