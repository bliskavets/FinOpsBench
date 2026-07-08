import argparse
from tools import (
    list_tax_related_captions,
    get_prepaid_current_asset_amount,
    get_total_prepaid_current_assets,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    target_year = 2011  # The question explicitly asks about 2011.

    # ------------------------------------------------------------------
    # STEP 1: Identify which captions are considered “tax-related”.
    # ------------------------------------------------------------------
    tax_captions = list_tax_related_captions()

    # ------------------------------------------------------------------
    # STEP 2: Aggregate the amounts of those captions for the target year.
    # ------------------------------------------------------------------
    tax_related_total = 0
    for caption in tax_captions:
        amount = get_prepaid_current_asset_amount(target_year, caption)
        tax_related_total += amount

    # ------------------------------------------------------------------
    # STEP 3: Fetch the consolidated total of prepaid & other current assets
    #         for the same year (the “balance” row).
    # ------------------------------------------------------------------
    total_prepaids = get_total_prepaid_current_assets(target_year)

    # ------------------------------------------------------------------
    # STEP 4: Compute the percentage share of tax-related assets.
    # ------------------------------------------------------------------
    percentage = round((tax_related_total / total_prepaids) * 100)
    answer = f"{percentage}%"  # Format per the example (e.g., "45%").

    # ------------------------------------------------------------------
    # STEP 5: Persist the answer so the grading script can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)

if __name__ == "__main__":
    main()