import argparse
from pathlib import Path

# Import the higher-level helper functions ("tools")
from tools import (
    get_amount_for_category,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the portion of the final purchase price related to developed technology.")
    parser.add_argument("--output", required=True, help="File where the answer string should be written")
    args = parser.parse_args()

    # 1) Fetch the numeric amounts for the two relevant categories via the provided tools.
    developed_tech_amount = get_amount_for_category("developed technology and know how")
    final_purchase_price = get_amount_for_category("final purchase price")

    # 2) Use the helper to convert that ratio into a percentage string (rounded to one decimal).
    answer_str = calculate_percentage(developed_tech_amount, final_purchase_price, decimals=1)

    # 3) Persist the answer so the evaluation harness can read it.
    Path(args.output).write_text(answer_str)

if __name__ == "__main__":
    main()
