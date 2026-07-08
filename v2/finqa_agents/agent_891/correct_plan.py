import argparse
from tools import (
    list_stock_repurchase_fiscal_years,
    get_average_repurchase_price,
    calculate_percentage_change,
)


def select_combined_2005_2006_label(year_labels):
    """Pick the label that represents the combined average price for
    fiscal years 2005 and 2006.  The synthetic DB stores it as a single
    record whose fiscal_year column simultaneously mentions both 2005 and
    2006 (e.g., "2005-2006", "2005/2006", etc.).
    """
    for label in year_labels:
        if "2005" in label and "2006" in label:
            return label
    raise ValueError("Combined 2005 & 2006 label not found in DB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # 1. Discover available fiscal-year labels.
    fiscal_year_labels = list_stock_repurchase_fiscal_years()

    # 2. Identify the combined 2005–2006 entry.
    combined_label = select_combined_2005_2006_label(fiscal_year_labels)

    # 3. Retrieve the required average prices via DB-backed tools.
    avg_2005_2006 = get_average_repurchase_price(combined_label)
    avg_2007 = get_average_repurchase_price("2007")

    # 4. Compute the percentage change (old → new).
    pct_change = calculate_percentage_change(avg_2005_2006, avg_2007)

    # 5. Format to one decimal place, keeping the sign, and append "%".
    answer = f"{round(pct_change, 1)}%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
