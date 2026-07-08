import argparse
from pathlib import Path

from tools import get_amount_for_item, get_total_purchase_consideration


def compute_common_stock_percentage() -> str:
    """Calculate the percentage of purchase consideration allocated to Visa Inc. common stock.

    Returns
    -------
    str
        The percentage formatted with one decimal place and a trailing percent sign,
        e.g. "97.4%".
    """
    # Fetch the required monetary amounts (values are stored in millions of USD)
    common_stock_amount = get_amount_for_item("visa inc . common stock")
    if common_stock_amount is None:
        raise ValueError("Could not retrieve amount for 'Visa Inc. common stock'.")

    total_purchase_consideration = get_total_purchase_consideration()
    if total_purchase_consideration == 0:
        raise ZeroDivisionError("Total purchase consideration is zero – cannot compute proportion.")

    percentage = common_stock_amount / total_purchase_consideration * 100
    return f"{percentage:.1f}%"  # one decimal place as specified by the sample answer


def main(output_path: str):
    answer = compute_common_stock_percentage()

    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the portion of total purchase consideration allocated to Visa Inc. common stock."
    )
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
