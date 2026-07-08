import argparse

from tools import (
    get_goodwill_amount,
    get_total_purchase_allocation,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of goodwill in total purchase allocation.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # Step 1: gather the required numeric data using the abstraction tools
    goodwill_amount = get_goodwill_amount()  # numerator (in thousands USD)
    total_allocation = get_total_purchase_allocation()  # denominator (in thousands USD)

    # Step 2: compute the percentage via the helper tool
    answer = calculate_percentage(goodwill_amount, total_allocation)

    # Step 3: output the result for later automatic evaluation
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()