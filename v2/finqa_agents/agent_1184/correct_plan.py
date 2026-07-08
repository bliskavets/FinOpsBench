import argparse
from tools import (
    get_unvested_award_count,
    get_weighted_average_fair_value,
    multiply_numbers,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Fetch the raw figures we need via the provided tools.
    # ------------------------------------------------------------------
    year = 2009
    unvested_count = get_unvested_award_count(year)  # → 1,441,499
    avg_fair_value = get_weighted_average_fair_value(year)  # → 44.89 (USD)

    # ------------------------------------------------------------------
    # Step-2: Compute the total dollar value using the arithmetic helper.
    # ------------------------------------------------------------------
    total_value = multiply_numbers(unvested_count, avg_fair_value)

    # ------------------------------------------------------------------
    # Step-3: Format the answer exactly as required and write it out.
    # ------------------------------------------------------------------
    answer = f"$ {total_value:,.2f} \n"  # e.g. "$ 64,708,890.11 \n"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()