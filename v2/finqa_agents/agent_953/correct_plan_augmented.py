import argparse
from tools_augmented import (
    list_available_acquisitions,
    get_acquisition_id,
    get_financial_metric_value,
    get_category_id,
    get_allocation_amount,
)


TARGET_CATEGORY = "undeveloped land"
TARGET_METRIC = "total assets acquired"


def compute_percentage(part: float, whole: float) -> float:
    """Compute percentage rounded to one decimal place."""
    if whole == 0:
        raise ValueError("Cannot divide by zero while computing percentage.")
    return round(part / whole * 100, 1)


def find_acquisition_with_category(category_name: str):
    """Return (acq_id, allocation_amount) for the first acquisition that contains
    an allocation for the specified category.  If none found, raise an error."""
    cat_id = get_category_id(category_name)
    if cat_id is None:
        raise RuntimeError(f"Category '{category_name}' does not exist in the DB.")

    for acq_name in list_available_acquisitions():
        acq_id = get_acquisition_id(acq_name)
        if acq_id is None:
            continue  # extremely defensive – should not happen
        amount = get_allocation_amount(acq_id, cat_id)
        if amount is not None:
            return acq_id, amount

    raise RuntimeError(f"No acquisition found with an allocation for '{category_name}'.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total assets allocated to undeveloped land (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Identify an acquisition that actually has an allocation
    #          for the target category.  We search programmatically rather
    #          than hard-coding the Mark Winkler portfolio so that the
    #          logic remains valid even if the underlying DB changes.
    # ------------------------------------------------------------------
    acq_id, land_amount = find_acquisition_with_category(TARGET_CATEGORY)

    # ------------------------------------------------------------------
    # STEP 2 – Retrieve the total assets acquired metric for that same
    #          acquisition.
    # ------------------------------------------------------------------
    total_assets = get_financial_metric_value(acq_id, TARGET_METRIC)
    if total_assets is None:
        raise RuntimeError("Total assets metric not found for the chosen acquisition.")

    # ------------------------------------------------------------------
    # STEP 3 – Compute the desired percentage and format the answer.
    # ------------------------------------------------------------------
    percentage = compute_percentage(land_amount, total_assets)
    answer = f"{percentage}%"

    # ------------------------------------------------------------------
    # STEP 4 – Persist to disk.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
