import argparse
from tools import list_acquisitions_by_date, get_all_line_items, compute_percentage

def get_goodwill_value(line_items):
    """Extract goodwill amount (expects exactly one goodwill line)."""
    for item in line_items:
        if item["item_name"].strip().lower() == "goodwill":
            return item["item_value"]
    raise ValueError("No goodwill line item found for the acquisition")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of goodwill to total purchase price for the 2007-01-29 ICOS acquisition."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Find acquisition(s) on 2007-01-29
    # ------------------------------------------------------------------
    acquisitions = list_acquisitions_by_date("2007-01-29")
    if not acquisitions:
        raise RuntimeError("No acquisitions found for 2007-01-29 in the database")

    # In this synthetic data set we expect exactly one – ICOS – but the code
    # will work even if there are several by selecting the one whose company
    # contains \"ICOS\" (case-insensitive). If still ambiguous, use the first.
    chosen = None
    for acq in acquisitions:
        if "icos" in acq["company"].lower():
            chosen = acq
            break
    if chosen is None:
        chosen = acquisitions[0]

    acquisition_id = chosen["id"]
    total_purchase_price = chosen["total_purchase_price"]

    # ------------------------------------------------------------------
    # 2) Obtain all line items and locate the goodwill value
    # ------------------------------------------------------------------
    line_items = get_all_line_items(acquisition_id)
    goodwill_value = get_goodwill_value(line_items)

    # ------------------------------------------------------------------
    # 3) Compute percentage rounded to one decimal place
    # ------------------------------------------------------------------
    percent = compute_percentage(goodwill_value, total_purchase_price, decimals=1)

    # ------------------------------------------------------------------
    # 4) Write answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(percent))


if __name__ == "__main__":
    main()
