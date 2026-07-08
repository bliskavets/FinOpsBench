import argparse

from tools_augmented import (
    find_acquisition_by_name,
    get_component_amount,
    get_total_purchase_price,
    calculate_ratio,
    to_percent,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of purchase price represented by goodwill using augmented tools"
    )
    parser.add_argument(
        "--output", required=True, help="File path where the computed answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Step-1: identify the correct acquisition record by its name
    # ------------------------------------------------------------
    matches = find_acquisition_by_name("greenline")  # returns list of (id, target)
    if not matches:
        raise ValueError("Could not locate acquisition containing keyword 'greenline'.")
    # Assuming the first match is the intended one; names are unique in our data set.
    acquisition_id, _ = matches[0]

    # ------------------------------------------------------------
    # Step-2: pull the two monetary figures needed for the ratio
    # ------------------------------------------------------------
    goodwill_amount = get_component_amount(acquisition_id, "goodwill")
    total_purchase_price = get_total_purchase_price(acquisition_id)

    # ------------------------------------------------------------
    # Step-3: compute ratio and convert to percentage (one decimal)
    # ------------------------------------------------------------
    ratio = calculate_ratio(goodwill_amount, total_purchase_price)  # e.g. 0.693...
    percentage = to_percent(ratio, decimals=1)                      # round -> 69.3

    answer = f"{percentage}%"

    # ------------------------------------------------------------
    # Step-4: persist result in the required output file
    # ------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
