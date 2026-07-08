import argparse
from typing import List

# Import the augmented tool-kit
from tools_augmented import (
    list_espp_program_names,
    get_program_id,
    list_years_with_data,
    get_shares_issued,
    get_weighted_avg_price,
    calculate_dollar_value,
    aggregate_values,
)

# Constants that define the target query -------------------------------------
TARGET_PROGRAM_NAME = "Employee Stock Purchase Plan"
TARGET_YEARS: List[int] = [2007, 2008, 2009]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total dollar value of ESPP issuances (2007-2009) using the augmented tool-set.",
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1) Identify the right ESPP programme
    # ---------------------------------------------------------------------
    available_programs = list_espp_program_names()
    if TARGET_PROGRAM_NAME not in available_programs:
        raise ValueError(f"Target programme '{TARGET_PROGRAM_NAME}' not found. Available: {available_programs}")

    program_id = get_program_id(TARGET_PROGRAM_NAME)

    # ---------------------------------------------------------------------
    # 2) Ensure data exist for the requested years
    # ---------------------------------------------------------------------
    years_with_data = set(list_years_with_data(program_id))
    missing_years = [yr for yr in TARGET_YEARS if yr not in years_with_data]
    if missing_years:
        raise ValueError(f"ESPP data missing for years: {missing_years}")

    # ---------------------------------------------------------------------
    # 3) Retrieve share counts & prices, then compute yearly dollar values
    # ---------------------------------------------------------------------
    yearly_values: List[float] = []
    for year in TARGET_YEARS:
        shares = get_shares_issued(program_id, year)
        price = get_weighted_avg_price(program_id, year)
        value = calculate_dollar_value(shares, price)
        yearly_values.append(value)

    # ---------------------------------------------------------------------
    # 4) Aggregate yearly totals → grand total
    # ---------------------------------------------------------------------
    total_value = aggregate_values(yearly_values)

    # ---------------------------------------------------------------------
    # 5) Persist the answer (format as fixed-point with two decimals)
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(f"{total_value:.2f}")


if __name__ == "__main__":
    main()
