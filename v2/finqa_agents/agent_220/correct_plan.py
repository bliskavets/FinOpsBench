import argparse
from tools import (
    get_component_amount_thousands,
    get_estimated_purchase_price_thousands,
)


def compute_goodwill_percentage() -> str:
    """Compute percentage of estimated purchase price represented by goodwill.

    Steps to derive answer:
    1. Retrieve goodwill allocation (in thousands) via purchase_components table.
    2. Retrieve overall estimated purchase price (in thousands).
    3. Divide goodwill by purchase price, convert to percentage, round to nearest
       whole number, and append the percent sign.
    """
    goodwill = get_component_amount_thousands("goodwill")
    total_purchase_price = get_estimated_purchase_price_thousands()

    if total_purchase_price == 0:
        raise ValueError("Estimated purchase price is zero – cannot compute percentage.")

    percentage = round(goodwill / total_purchase_price * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan to compute answer using tools")
    parser.add_argument("--output", required=True, help="Path to the file where answer will be written")
    args = parser.parse_args()

    answer = compute_goodwill_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
