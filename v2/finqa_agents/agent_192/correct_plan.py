import argparse
from tools import get_available_years_for_item, get_item_amount_for_year

ITEM_NAME = "foreign currency translation adjustment"
TARGET_YEARS = {2013, 2014}  # years we are interested in

def compute_mathematical_range() -> int:
    """Compute the mathematical range (max - min) for the specified item.

    The function will:
    1. Identify all years in the database that match the TARGET_YEARS set.
    2. Retrieve their corresponding amount values (expressed in thousands).
    3. Calculate the numerical range (max minus min).
    """
    # 1. Discover which years are available for the item in the DB
    available_years = get_available_years_for_item(ITEM_NAME)

    # 2. Filter only the years that matter for the question (2013 and 2014)
    relevant_years = [year for year in available_years if year in TARGET_YEARS]
    if len(relevant_years) != 2:
        raise ValueError("Did not find both 2013 and 2014 records for the item in the database.")

    # 3. Retrieve the amounts
    amounts = [get_item_amount_for_year(ITEM_NAME, year) for year in relevant_years]

    # Basic sanity-check: ensure no None values slipped in
    if any(a is None for a in amounts):
        raise ValueError("Missing amount for one of the target years.")

    # 4. Compute mathematical range (max - min)
    value_range = max(amounts) - min(amounts)
    return value_range


def main():
    parser = argparse.ArgumentParser(description="Compute mathematical range for foreign currency translation adjustments (2013 & 2014)")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    answer = str(compute_mathematical_range())

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()