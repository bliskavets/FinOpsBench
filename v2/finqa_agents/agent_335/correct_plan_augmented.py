import argparse

from tools_augmented import (
    list_rating_agencies,
    get_collateral_payment_amount,
    calculate_difference,
)


def derive_difference_for_2013() -> int:
    """Derive the required difference (two-notch – one-notch) for 2013.

    The augmented tool-suite stores collateral-payment amounts separately for
    each rating agency.  Any agency will yield the same value for the core
    data, therefore we:
      1. Obtain the list of agencies.
      2. Pick the first one deterministically to avoid ambiguity.
      3. Retrieve the 2013 payment amounts for the one- and two-notch levels.
      4. Return their difference.
    """

    # Step 1: Discover at least one rating agency present in the DB
    agencies = list_rating_agencies()
    if not agencies:
        raise RuntimeError("No rating agencies found in the database")

    chosen_agency = agencies[0]  # deterministic choice ensures reproducibility

    # Step 2: Fetch the amounts for the selected agency
    one_notch_amt = get_collateral_payment_amount(
        year=2013, level_name="one", agency_name=chosen_agency
    )
    two_notch_amt = get_collateral_payment_amount(
        year=2013, level_name="two", agency_name=chosen_agency
    )

    # Step 3: Compute the difference (two-notch minus one-notch)
    return calculate_difference(high_value=two_notch_amt, low_value=one_notch_amt)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the downgrade-payment difference for 2013 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    difference = derive_difference_for_2013()

    # Persist answer
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
