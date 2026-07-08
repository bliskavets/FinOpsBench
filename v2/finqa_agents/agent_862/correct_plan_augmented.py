import argparse

# Import augmented toolset ---------------------------------------------------
from tools_augmented import (
    list_share_type_names,
    get_share_type_id_by_name,
    get_year_end_nonvested_shares_by_id,
)


# ---------------------------------------------------------------------------
# Core logic -----------------------------------------------------------------
# ---------------------------------------------------------------------------

def compute_change_in_nonvested_incentive_shares() -> int:
    """Return the change (∆) in *non-vested incentive/performance unit* shares
    between fiscal-year-end 2012 and 2013.

    The change is defined as:  shares_2013 − shares_2012 (both in thousands).
    """

    # 1. Discover which share types exist.  This step is not strictly needed
    # for the arithmetic itself but demonstrates how an agent could explore
    # the environment in a model-agnostic fashion.
    available_names = set(list_share_type_names())
    target_name = "incentive_performance_unit"
    if target_name not in available_names:
        raise ValueError(
            f"Required share-type {target_name!r} not present in database."
        )

    # 2. Resolve the *internal* identifier for the target share type.
    share_type_id = get_share_type_id_by_name(target_name)

    # 3. Fetch year-end balances for both years.
    shares_2012 = get_year_end_nonvested_shares_by_id(share_type_id, 2012)
    shares_2013 = get_year_end_nonvested_shares_by_id(share_type_id, 2013)

    # 4. Compute and return the delta (in thousands of shares).
    return shares_2013 - shares_2012


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Determine the 2013 change (in thousands) in non-vested "
            "incentive/performance unit shares using the augmented toolset."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    change = compute_change_in_nonvested_incentive_shares()

    # Persist answer as plain text so that external graders can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
