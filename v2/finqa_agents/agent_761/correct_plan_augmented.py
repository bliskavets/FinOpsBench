import argparse
from tools_augmented import (
    get_tax_related_captions,
    get_amounts_for_captions,
    get_prepaid_and_other_current_assets_total,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of tax-related assets in total prepaids & other current assets for 2011 using the augmented tools layer.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Determine which line-item captions are classified as tax-related.
    # --------------------------------------------------------------
    tax_captions = get_tax_related_captions()  # Tool hop 1

    # --------------------------------------------------------------
    # 2. Retrieve the individual amounts for each of those captions in 2011.
    # --------------------------------------------------------------
    amounts_dict = get_amounts_for_captions(2011, tax_captions)  # Tool hop 2
    tax_related_total = sum(amounts_dict.values())

    # --------------------------------------------------------------
    # 3. Obtain the denominator: the subtotal “prepaid_and_other_current_assets”.
    # --------------------------------------------------------------
    total_prepaid_current_assets = get_prepaid_and_other_current_assets_total(2011)  # Tool hop 3

    # --------------------------------------------------------------
    # 4. Convert to percentage using the dedicated helper.
    # --------------------------------------------------------------
    answer = calculate_percentage(tax_related_total, total_prepaid_current_assets)  # Tool hop 4

    # --------------------------------------------------------------
    # 5. Persist answer for evaluation.
    # --------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
