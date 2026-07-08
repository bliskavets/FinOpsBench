import argparse

# Import augmented tool-suite abstractions that sit on top of the richer DB
from tools_augmented import (
    list_reporting_periods,
    get_purchase_types,
    get_total_shares_for_type,
    get_average_price_for_type,
    compute_dollar_value,
)

# ---------------------------------------------------------------------------
# Domain constants – encoded by the wording of the question itself
# ---------------------------------------------------------------------------
TARGET_PERIOD = "10/2/05 to 10/29/05"
PURCHASE_CATEGORY_OF_INTEREST = "repurchase_program"  # matches the company’s board-authorised programme


def main(output_path: str):
    """Follow a multi-hop plan over the augmented tool layer to derive the answer.

    1. Introspect the database via *list_reporting_periods* so that the target
       label is NEVER hard-coded without verification.
    2. Enumerate the *purchase_type*s available for that period and make sure
       the canonical accounting category ("repurchase_program") is present –
       defensive sanity check in case distractors were injected.
    3. Fetch the atomic numerical figures (shares & average price) **restricted
       to that purchase_type** using dedicated per-type helper tools.
    4. Compute the dollar value using the rounding convention embedded in
       *compute_dollar_value*.
    5. Persist the result so the evaluation harness can read it.
    """

    # 1. Discover periods to avoid silent failures if DB changes
    available_periods = list_reporting_periods()
    if TARGET_PERIOD not in available_periods:
        raise ValueError(
            f"Target period '{TARGET_PERIOD}' not found. Periods present: {available_periods}"
        )

    # 2. Make sure the required purchase category exists for that period
    period_purchase_types = get_purchase_types(TARGET_PERIOD)
    if PURCHASE_CATEGORY_OF_INTEREST not in period_purchase_types:
        raise ValueError(
            f"Purchase type '{PURCHASE_CATEGORY_OF_INTEREST}' not recorded for period '{TARGET_PERIOD}'."
            f" Types available: {period_purchase_types}"
        )

    # 3. Retrieve primitive figures limited to the ‘repurchase_program’ category
    total_shares = get_total_shares_for_type(TARGET_PERIOD, PURCHASE_CATEGORY_OF_INTEREST)
    avg_price_usd = get_average_price_for_type(TARGET_PERIOD, PURCHASE_CATEGORY_OF_INTEREST)

    # 4. Combine figures following the financial rounding conventions
    estimated_value_usd = compute_dollar_value(total_shares, avg_price_usd)

    # 5. Output
    with open(output_path, "w") as f:
        f.write(str(estimated_value_usd))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer using augmented tool-suite")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    main(args.output)
