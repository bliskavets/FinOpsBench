import argparse
from tools import (
    list_acquisitions,
    get_item_fair_value,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # 1. Discover the correct acquisition name first
    acquisitions = list_acquisitions()
    target_acq_name = None
    for name in acquisitions:
        # The scenario clearly refers to the ICOS acquisition. We pick the one that contains the keyword.
        if "icos" in name.lower():
            target_acq_name = name
            break

    if target_acq_name is None:
        raise ValueError("Could not locate the ICOS acquisition inside the database.")

    # 2. Retrieve the necessary fair-value numbers
    tax_benefit_value = get_item_fair_value(target_acq_name, "tax benefit of net operating losses")
    total_purchase_value = get_item_fair_value(target_acq_name, "total purchase price")

    if tax_benefit_value is None or total_purchase_value is None:
        raise ValueError("Missing valuation figures in the database for the calculation.")

    # 3. Compute the percentage in the requested format
    answer = calculate_percentage(tax_benefit_value, total_purchase_value, decimals=1)

    # 4. Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()