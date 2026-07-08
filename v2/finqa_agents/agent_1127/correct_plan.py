import argparse
from tools import get_amount_by_category


def compute_percentage(part: float, whole: float) -> float:
    """Compute percentage and round to one decimal place."""
    if whole == 0:
        raise ValueError("Whole must not be zero when computing percentage.")
    return round(part / whole * 100, 1)


def main(output_path: str) -> None:
    """Obtain required values via tools, compute answer, and write it."""
    # Retrieve required numeric values (in thousands of USD)
    other_assets = get_amount_by_category("other assets including investment in tradehelm")
    total_purchase_price = get_amount_by_category("total purchase price")

    percentage = compute_percentage(other_assets, total_purchase_price)
    answer_str = f"{percentage}%"

    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calculate percentage of purchase price comprised by other assets, and write answer.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
