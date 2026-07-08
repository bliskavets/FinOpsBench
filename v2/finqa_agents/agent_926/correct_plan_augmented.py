import argparse
from tools_augmented import (
    list_all_company_names,
    get_acquisition_id_from_target,
    list_all_allocation_items,
    get_purchase_price_item_amount,
    get_total_purchase_price_usd,
    calculate_percentage,
)


TARGET_COMPANY_KEYWORDS = ["eastern", "echo"]  # lower-case fragments that must be present
ITEM_LABEL = "vessels under construction"


def find_target_company() -> str:
    """Search through every company name and return the one that matches
    the keywords contained in TARGET_COMPANY_KEYWORDS.  Raises if not found.
    """
    for name in list_all_company_names():
        l_name = name.lower()
        if all(k in l_name for k in TARGET_COMPANY_KEYWORDS):
            return name  # first hit is fine because names are unique
    raise ValueError("Unable to locate Eastern Echo company inside DB.")


def main(output_path: str):
    # ------------------------------------------------------------------
    # 1) Identify the *target* company (Eastern Echo Holding PLC) without
    #    hard-coding the exact string – reinforces a discovery hop.
    # ------------------------------------------------------------------
    target_company = find_target_company()

    # ------------------------------------------------------------------
    # 2) Resolve the acquisition id where this company was the *target*.
    # ------------------------------------------------------------------
    acq_id = get_acquisition_id_from_target(target_company)
    if acq_id is None:
        raise ValueError("Acquisition involving target company not found.")

    # ------------------------------------------------------------------
    # 3) (Optional discovery) Ensure the specific allocation item exists so
    #    later steps don’t raise mysterious errors.
    # ------------------------------------------------------------------
    available_items = [x.lower() for x in list_all_allocation_items(acq_id)]
    if ITEM_LABEL.lower() not in available_items:
        raise ValueError(f"Allocation item '{ITEM_LABEL}' missing for acquisition {acq_id}.")

    # ------------------------------------------------------------------
    # 4) Retrieve the *part* (vessels under construction) and the *whole*
    #    (total purchase price in USD, with currency conversion handled by
    #    the tool).
    # ------------------------------------------------------------------
    part_amount = get_purchase_price_item_amount(acq_id, ITEM_LABEL)
    whole_amount_usd = get_total_purchase_price_usd(acq_id)

    if part_amount is None or whole_amount_usd is None:
        raise ValueError("Required financial figures could not be fetched.")

    # ------------------------------------------------------------------
    # 5) Compute the formatted percentage using the shared helper so the
    #    output matches evaluation expectations exactly.
    # ------------------------------------------------------------------
    answer = calculate_percentage(part_amount, whole_amount_usd, decimals=1)

    # ------------------------------------------------------------------
    # 6) Persist answer for external evaluation harness.
    # ------------------------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where answer should be written.")
    args = parser.parse_args()
    main(args.output)
