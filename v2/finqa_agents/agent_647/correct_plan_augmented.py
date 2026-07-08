import argparse
from tools_augmented import (
    get_category_code,
    get_obligation_amount_by_code,
    get_total_contractual_obligations,
)

def compute_percentage(part: float, total: float) -> int:
    """Return the rounded whole-number percentage that `part` constitutes of `total`."""
    if total == 0:
        raise ZeroDivisionError("Total is zero – cannot compute percentage.")
    return round((part / total) * 100)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of 2015 purchase obligations within total contractual obligations using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    year = 2015

    # --- Hop 1: resolve human-readable description to internal category code ---
    purchase_code = get_category_code("purchase_obligations")
    if purchase_code is None:
        raise ValueError("Could not resolve category code for purchase obligations.")

    # --- Hop 2: fetch numeric amounts via category code ---
    purchase_amount = get_obligation_amount_by_code(purchase_code, year)
    total_amount = get_total_contractual_obligations(year)

    if purchase_amount is None or total_amount is None:
        raise ValueError("Missing data in augmented database – cannot proceed with calculation.")

    # --- Hop 3: derive the required percentage ---
    percentage = compute_percentage(purchase_amount, total_amount)
    answer = f"{percentage}%"

    # --- Persist answer ---
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
