import argparse
from tools_augmented import (
    get_acquisition_id_by_name,
    get_category_id_by_name,
    get_allocation_amount,
    get_total_purchase_price,
)

def compute_percentage(part: float, whole: float) -> float:
    """Compute part/whole as a percentage rounded to one decimal place."""
    if whole == 0:
        raise ValueError("Whole value cannot be zero.")
    return round(part / whole * 100, 1)

def main(output_path: str) -> None:
    """Derive the required percentage using augmented tools and persist result."""
    # Step 1: resolve the acquisition and category identifiers
    acquisition_name = "Greenline Financial Technologies Acquisition"
    target_category = "other assets including investment in tradehelm"

    acq_id = get_acquisition_id_by_name(acquisition_name)
    cat_id = get_category_id_by_name(target_category)

    # Step 2: fetch numeric figures (in thousands of USD)
    other_assets_amt = get_allocation_amount(acq_id, cat_id)
    total_purchase_price = get_total_purchase_price(acq_id)

    # Step 3: compute the desired metric
    pct = compute_percentage(other_assets_amt, total_purchase_price)
    answer = f"{pct}%"

    # Step 4: write answer to the designated output file
    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of purchase price comprised by other assets (augmented edition).")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
