import argparse
from tools import (
    get_total_consumer_packaging_sales,
    get_regional_consumer_packaging_sales,
)


def compute_percentage(part: float, whole: float) -> int:
    """Return *rounded* percentage value of part over whole as integer."""
    if whole == 0:
        raise ZeroDivisionError("Total sales figure is zero; cannot compute percentage.")
    return int(round((part / whole) * 100))


def main(output_path: str):
    # Step-1: fetch the required numeric facts via the available tools.
    total_sales_2011 = get_total_consumer_packaging_sales(2011)  # millions USD
    na_sales_2011 = get_regional_consumer_packaging_sales("North America", 2011)  # millions USD

    # Step-2: derive the percentage.
    pct = compute_percentage(na_sales_2011, total_sales_2011)

    # Step-3: format the final answer strictly as requested.
    answer = f"{pct}%"

    # Persist answer.
    with open(output_path, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute requested percentage for consumer packaging sales (2011).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    main(args.output)
