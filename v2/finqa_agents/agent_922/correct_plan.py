import argparse
from tools import (
    list_available_years,
    get_purchase_prices_for_year,
    compute_average,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # STEP 1: Verify that 2012 data is available in the database
    available_years = list_available_years()
    target_year = 2012
    if target_year not in available_years:
        raise RuntimeError(f"Purchase-price data for {target_year} is not present in the database.")

    # STEP 2: Retrieve the two purchase-period prices for 2012
    prices_dict = get_purchase_prices_for_year(target_year)  # returns {period: price}
    if len(prices_dict) == 0:
        raise RuntimeError("No purchase-price rows returned for 2012 – database may be corrupted.")

    # STEP 3: Compute the arithmetic mean of the two values
    average_price = compute_average(list(prices_dict.values()))

    # STEP 4: Format the answer exactly as expected (two decimal places)
    answer = f"{average_price:.2f}"

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()