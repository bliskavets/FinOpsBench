import argparse
from tools_augmented import (
    list_all_acquisitions,
    list_categories_for_acquisition,
    get_amount_for_category,
    calculate_percentage,
)

# Categories we need for the computation
NUMERATOR_CATEGORY = "goodwill"
DENOMINATOR_CATEGORY = "total assets acquired"

def select_viable_acquisition() -> str:
    """Return the name of the first acquisition that contains BOTH required
    PPA categories (goodwill and total assets acquired).  Raises an error if
    none qualifies – which should never happen in the curated synthetic DB.
    """
    for acq in list_all_acquisitions():
        categories = [c.lower() for c in list_categories_for_acquisition(acq)]
        if NUMERATOR_CATEGORY in categories and DENOMINATOR_CATEGORY in categories:
            return acq
    raise RuntimeError("No acquisition has the necessary data to compute the percentage.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Identify an acquisition where both line-items exist
    acquisition_name = select_viable_acquisition()

    # 2. Fetch the respective amounts (in thousands USD)
    goodwill_amount = get_amount_for_category(acquisition_name, NUMERATOR_CATEGORY)
    total_assets_amount = get_amount_for_category(acquisition_name, DENOMINATOR_CATEGORY)

    # 3. Calculate goodwill as a percentage of total assets acquired
    answer = calculate_percentage(goodwill_amount, total_assets_amount)

    # 4. Persist the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()