import argparse
from tools import (
    list_available_acquisitions,
    get_total_assets_for_acquisition,
    get_amount_allocated_to_category,
)


def compute_percentage(part: float, whole: float) -> float:
    """Compute percentage with one-decimal rounding."""
    if whole == 0:
        raise ValueError("Total assets cannot be zero while computing percentage.")
    return round(part / whole * 100, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total assets allocated to undeveloped land."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – find which acquisition(s) contain an allocation for
    #          'undeveloped land'.  The problem statement implicitly
    #          targets the Mark Winkler portfolio, but we keep the code
    #          generic so that it works even if multiple acquisitions are
    #          present in the DB.
    # ------------------------------------------------------------------
    acquisition_names = list_available_acquisitions()
    target_acq = None
    land_amount = None
    total_assets = None

    for acq in acquisition_names:
        amount = get_amount_allocated_to_category(acq, "undeveloped land")
        if amount is not None:
            # Take the first match (there should be exactly one for our
            # controlled synthetic DB).
            target_acq = acq
            land_amount = amount
            total_assets = get_total_assets_for_acquisition(acq)
            break

    if target_acq is None:
        raise RuntimeError("No acquisition with an 'undeveloped land' allocation found.")

    # ------------------------------------------------------------------
    # STEP 2 – compute the percentage and format the answer.
    # ------------------------------------------------------------------
    percentage = compute_percentage(land_amount, total_assets)
    answer = f"{percentage}%"

    # ------------------------------------------------------------------
    # STEP 3 – output
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()