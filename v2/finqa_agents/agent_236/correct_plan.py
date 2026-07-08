import argparse
from tools import list_available_fiscal_years, get_beginning_balance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1 – discover which fiscal years are present in the roll-forward schedule
    years = list_available_fiscal_years()
    if not years:
        raise RuntimeError("No fiscal years found in database")

    # Step 2 – for every year fetch its beginning balance using the dedicated tool
    beginning_balances = {
        year: get_beginning_balance(year) for year in years
    }

    # Step 3 – determine the highest beginning balance across 2015-2017 period
    highest_value = max(beginning_balances.values())

    # Step 4 – write the result as a plain string so it can be compared later
    with open(args.output, "w") as f:
        f.write(str(highest_value))


if __name__ == "__main__":
    main()
