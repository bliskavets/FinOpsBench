import argparse
from tools import get_share_repurchases_for_month, calculate_total_value_millions


def main(output_path: str):
    """Compute the total value (in millions) of shares repurchased during
    December 2012 using only the public tool functions.
    The logic purposefully chains multiple tool calls (multi-hop):
      1. Fetch every repurchase block that overlaps December-2012.
      2. For each block, calculate its dollar value in millions.
      3. Aggregate and round to one decimal place (format used in disclosure).
    """
    # Step 1: pull repurchase rows that overlap the target month
    december_rows = get_share_repurchases_for_month(2012, 12)

    # Step 2: compute individual block values through the helper tool
    block_values = [
        calculate_total_value_millions(r['shares_purchased'], r['average_price_per_share'])
        for r in december_rows
    ]

    # Step 3: aggregate and round once more to ensure consistent formatting
    total_value = round(sum(block_values), 1)

    # Output the final answer as a plain string
    with open(output_path, "w") as f:
        f.write(str(total_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()
    main(args.output)