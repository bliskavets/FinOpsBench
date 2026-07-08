import argparse
from tools import get_energy_price, calculate_percentage


def main():
    parser = argparse.ArgumentParser(description="Compute natural gas prices as a percentage of WTI oil prices for 2017 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step-1: Retrieve the required prices for 2017 from the database via the abstraction tool.
    wti_price_2017 = get_energy_price(2017, "WTI_OIL")
    gas_price_2017 = get_energy_price(2017, "NATURAL_GAS")

    if wti_price_2017 is None or gas_price_2017 is None:
        raise RuntimeError("Could not retrieve the necessary prices from the synthetic database.")

    # Step-2: Calculate the percentage using the dedicated helper tool.
    result = calculate_percentage(gas_price_2017, wti_price_2017, decimals=2)

    # Step-3: Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
