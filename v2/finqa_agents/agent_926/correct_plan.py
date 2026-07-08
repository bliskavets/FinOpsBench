import argparse
from tools import (
    list_all_acquisitions,
    get_allocation_amount,
    get_total_purchase_price,
    calculate_percentage,
)


def main(output_file: str):
    """Derive the answer – vessels under construction as % of total purchase price –
    by composing the available domain-specific tools in several hops.
    """

    # ------------------------------------------------------------------
    # 1) Discover which acquisition we should analyse.  The database may
    #    contain multiple deals, so we first enumerate them and pick the
    #    one whose name matches the narrative of the scenario (Eastern Echo).
    # ------------------------------------------------------------------
    possible_acqs = list_all_acquisitions()
    target_acq = None
    for name in possible_acqs:
        if "eastern echo" in name.lower():
            target_acq = name
            break

    if target_acq is None:
        raise ValueError("Could not locate the Eastern Echo acquisition in DB.")

    # ------------------------------------------------------------------
    # 2) Fetch the numerical inputs needed for the percentage calculation
    #    (two different domain tools – one for the allocation item, one for
    #    the overall purchase price).
    # ------------------------------------------------------------------
    vessels_amount = get_allocation_amount(target_acq, "vessels under construction")
    total_price = get_total_purchase_price(target_acq)

    if vessels_amount is None or total_price is None:
        raise ValueError("Missing financial figures for calculation.")

    # ------------------------------------------------------------------
    # 3) Pure arithmetic – compute the formatted percentage using the helper
    #    provided in the tool-set so that formatting is consistent.
    # ------------------------------------------------------------------
    answer = calculate_percentage(vessels_amount, total_price, decimals=1)

    # ------------------------------------------------------------------
    # 4) Persist answer for evaluation.
    # ------------------------------------------------------------------
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    args = parser.parse_args()
    main(args.output)
