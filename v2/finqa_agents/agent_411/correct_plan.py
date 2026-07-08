import argparse
from typing import List
from tools import (
    list_espp_years,
    get_espp_issuance_data,
    calculate_yearly_espp_value,
)


TARGET_YEARS: List[int] = [2007, 2008, 2009]


def main():
    parser = argparse.ArgumentParser(description="Compute total ESPP issuance value 2007-2009 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1) Identify which of the target years are represented in the DB via the helper tool
    available_years = set(list_espp_years())
    years_to_process = [yr for yr in TARGET_YEARS if yr in available_years]
    if len(years_to_process) != len(TARGET_YEARS):
        missing = set(TARGET_YEARS) - available_years
        raise ValueError(f"ESPP data missing for years: {sorted(missing)}")

    # 2) Retrieve issuance data for each year and compute individual dollar values
    yearly_values = []
    for yr in years_to_process:
        data = get_espp_issuance_data(yr)
        value = calculate_yearly_espp_value(data["shares"], data["price"])
        yearly_values.append(value)

    # 3) Aggregate the yearly values to obtain the total across 2007-2009
    total_value = round(sum(yearly_values), 2)

    # 4) Write result to the specified output file formatted with two decimals
    with open(args.output, "w") as f:
        f.write(f"{total_value:.2f}")


if __name__ == "__main__":
    main()
