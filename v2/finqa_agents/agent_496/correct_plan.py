import argparse

from tools import (
    get_absolute_valuation_movement,
    calculate_percentage_increase,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percent increase in valuation allowance reductions between 2016 and 2018 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Step 1: fetch absolute amounts for the reductions in 2016 and 2018
    base_year = 2016
    comparison_year = 2018

    reductions_2016 = get_absolute_valuation_movement(base_year, "reductions")
    reductions_2018 = get_absolute_valuation_movement(comparison_year, "reductions")

    # Step 2: compute percentage increase
    percent_increase = calculate_percentage_increase(reductions_2016, reductions_2018)

    # Step 3: format answer to one decimal place followed by a percent sign
    answer = f"{percent_increase:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
