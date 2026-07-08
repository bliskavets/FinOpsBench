import argparse

from tools import (
    get_component_amount,
    get_total_purchase_price,
    calculate_ratio,
    to_percent,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute what percentage of the purchase price makes up goodwill using helper tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer (string)")
    args = parser.parse_args()

    # --- Step-1: fetch the raw numbers from the database via domain specific tools ---
    goodwill_amount = get_component_amount("goodwill")
    total_purchase_price = get_total_purchase_price()

    # --- Step-2: derive the intermediate ratio using the arithmetic helper tool ---
    ratio = calculate_ratio(goodwill_amount, total_purchase_price)  # e.g. 0.693123...

    # --- Step-3: convert the ratio into a human-friendly percentage (one decimal place) ---
    percentage = to_percent(ratio, decimals=1)  # 69.3

    answer = f"{percentage}%"  # format exactly as expected

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()