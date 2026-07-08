import argparse
from tools_augmented import (
    list_years_with_fuel_hedges,
    list_fuel_hedge_contracts,
    get_hedged_gallons,
    calculate_ratio,
)


def total_gallons_for_year(year: int) -> int:
    """Aggregate the gallons hedged across *all* fuel-hedge contracts for a given year."""
    total = 0
    # 1st hop – discover contract IDs belonging to the year
    contract_ids = list_fuel_hedge_contracts(year)
    if not contract_ids:
        raise ValueError(f"No fuel-hedge contracts found for year {year}.")

    # 2nd hop – fetch the volume for each contract and sum them
    for cid in contract_ids:
        gallons = get_hedged_gallons(cid)
        total += gallons
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of gallons hedged in 2014 to 2016 using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Preliminary exploration – ensure the required years are present
    years_available = list_years_with_fuel_hedges()
    for year in (2014, 2016):
        if year not in years_available:
            raise ValueError(f"Required year {year} not present in database (available years: {years_available}).")

    # Compute total gallons for each year via multi-hop aggregation
    gallons_2014 = total_gallons_for_year(2014)
    gallons_2016 = total_gallons_for_year(2016)

    # Final hop – calculate the ratio and format it succinctly
    ratio = calculate_ratio(gallons_2014, gallons_2016, precision=2)

    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
