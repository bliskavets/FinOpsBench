import argparse

from tools_augmented import (
    get_primary_segment,
    get_year_end_balance,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Discover the company’s primary reporting segment
    # ------------------------------------------------------------------
    primary_segment = get_primary_segment()

    # ------------------------------------------------------------------
    # STEP 2 – Retrieve year-end valuation-allowance balances for 2012 & 2013
    # ------------------------------------------------------------------
    bal_2012 = get_year_end_balance(primary_segment, 2012)
    bal_2013 = get_year_end_balance(primary_segment, 2013)

    # ------------------------------------------------------------------
    # STEP 3 – Compute the percentage change between the two balances
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(bal_2012, bal_2013)

    # ------------------------------------------------------------------
    # STEP 4 – Persist the result
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()