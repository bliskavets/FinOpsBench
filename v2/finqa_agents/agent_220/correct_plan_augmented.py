import argparse

from tools_augmented import (
    get_acquisition_id_by_target,
    get_component_id_by_name,
    get_component_amount_for_acquisition,
    get_estimated_purchase_price_for_acquisition,
)


def compute_goodwill_percentage_for_r2() -> str:
    """Compute the percentage of the estimated purchase price represented by
    *goodwill* for the R2 Technology acquisition.

    Execution steps (with matching tool calls):
    1. Locate the row id for the acquisition whose target name is "R2 Technology"
       (get_acquisition_id_by_target).
    2. Look up the global component id for "goodwill" (get_component_id_by_name).
    3. Retrieve the goodwill amount allocated to that acquisition/component
       pair (get_component_amount_for_acquisition).
    4. Retrieve the total estimated purchase price for the same acquisition
       (get_estimated_purchase_price_for_acquisition).
    5. Convert to a whole-number percentage and format with the percent sign.
    """
    acq_id = get_acquisition_id_by_target("R2 Technology")
    if acq_id is None:
        raise ValueError("Acquisition 'R2 Technology' not found in database.")

    goodwill_comp_id = get_component_id_by_name("goodwill")
    if goodwill_comp_id is None:
        raise ValueError("Component 'goodwill' not found in database.")

    goodwill_amt = get_component_amount_for_acquisition(acq_id, goodwill_comp_id)
    total_price = get_estimated_purchase_price_for_acquisition(acq_id)

    if total_price == 0:
        raise ValueError("Estimated purchase price is zero – cannot compute percentage.")

    percentage = round(goodwill_amt / total_price * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) to answer the question using tools",
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    answer = compute_goodwill_percentage_for_r2()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()