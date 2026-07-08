import argparse
from tools import (
    get_financial_amount,
    calculate_growth_rate,
    format_percentage,
)

# ----------------------------------------------------------------------------
# Correct plan implementation
# ----------------------------------------------------------------------------
# Goal: Compute the year-over-year growth rate for the Research & Development
#       (R&D) line item in fiscal year 2019 compared with 2018.
#
# Steps performed below:
#   1. Pull numeric amounts for R&D for 2019 and 2018 using the database
#      abstraction tool `get_financial_amount`.
#   2. Feed those figures into the analytical helper `calculate_growth_rate`
#      to obtain the decimal growth figure.
#   3. Convert that figure into a human-readable percentage string via
#      `format_percentage`.
#   4. Persist the answer to the path supplied through `--output`.
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # Step 1: fetch amounts
    r_and_d_2019 = get_financial_amount("research_and_development", 2019)
    r_and_d_2018 = get_financial_amount("research_and_development", 2018)

    # Step 2: compute growth rate (decimal form)
    growth_decimal = calculate_growth_rate(r_and_d_2019, r_and_d_2018)

    # Step 3: format as percentage with one decimal place
    answer = format_percentage(growth_decimal)

    # Step 4: write answer to file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
