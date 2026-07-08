import argparse

from tools_augmented import (
    list_acquisitions_for_acquirer,
    get_component_amount,
    get_total_estimated_purchase_price,
)


def select_acquisition_id(acquirer: str, target: str) -> int:
    """Utility: given *acquirer* and *target* company names, return the PK id."""
    acquisitions = list_acquisitions_for_acquirer(acquirer)
    for acq in acquisitions:
        if acq["target_company"].lower() == target.lower():
            return acq["id"]
    raise ValueError(f"{acquirer} never acquired {target} in the synthetic DB.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % share of goodwill in the AEG purchase price using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: identify the acquisition ID for Hologic's purchase of AEG
    # ------------------------------------------------------------------
    acquisition_id = select_acquisition_id("Hologic", "AEG")

    # ------------------------------------------------------------------
    # Step-2: fetch the numeric amounts needed for the ratio
    # ------------------------------------------------------------------
    goodwill_amount = get_component_amount(acquisition_id, "Goodwill")
    total_price = get_total_estimated_purchase_price(acquisition_id)

    # ------------------------------------------------------------------
    # Step-3: compute percentage and format to one decimal place
    # ------------------------------------------------------------------
    percentage = (goodwill_amount / total_price) * 100.0
    answer = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
