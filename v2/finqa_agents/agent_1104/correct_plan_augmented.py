import argparse

from tools_augmented import (
    get_segment_id,
    get_contract_term_years,
    get_annual_depreciation_change,
    to_absolute,
)


def main() -> None:  # noqa: D401 – script entry-point
    """Derive the **total** depreciation expense over the standard 10-year
    contract for the *Electronics and Performance Materials* segment using the
    augmented tool set.

    Required reasoning chain (4 hops + arithmetic):
        1. Convert the human segment name to its internal numeric ID.
        2. Look-up the standard initial contract term (years) for that ID.
        3. Retrieve the *annual* change in depreciation expense when useful
           life is increased by one year (signed value, millions USD).
        4. Take the absolute value to obtain the magnitude of the annual
           depreciation (we ignore the sign for total cost purposes).
        5. Multiply the annual amount by the term length to get the aggregate
           10-year expense.
    """

    parser = argparse.ArgumentParser(
        description="Compute total depreciation expense for Electronics and Performance Materials (augmented env).",
    )
    parser.add_argument("--output", required=True, help="File to write final numeric answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: locate segment ID
    # ------------------------------------------------------------------
    SEGMENT_NAME = "Electronics and Performance Materials"
    seg_id = get_segment_id(SEGMENT_NAME)

    # ------------------------------------------------------------------
    # Step 2: fetch contract term (years) – should be 10 according to scenario
    # ------------------------------------------------------------------
    contract_years = get_contract_term_years(seg_id, term_type="standard_initial")

    # ------------------------------------------------------------------
    # Step 3: obtain *signed* annual depreciation change (−11 for +1-year adj.)
    # ------------------------------------------------------------------
    signed_annual_change = get_annual_depreciation_change(
        seg_id, adjustment_type="increase_life_1_year"
    )

    # ------------------------------------------------------------------
    # Step 4: convert to absolute magnitude (i.e., 11)
    # ------------------------------------------------------------------
    annual_expense = to_absolute(signed_annual_change)

    # ------------------------------------------------------------------
    # Step 5: aggregate over full contract horizon
    # ------------------------------------------------------------------
    total_expense = annual_expense * contract_years  # -> 11 × 10 = 110

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(total_expense))


if __name__ == "__main__":
    main()
