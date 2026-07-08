import argparse

# Import the high-level tools exposed to the agent environment.
from tools import (
    get_available_years_for_nonvested_incentive_shares,
    get_nonvested_incentive_shares_for_year,
)


def compute_change_between_2012_and_2013() -> int:
    """Compute the change (in thousands of shares) in non-vested
    incentive/performance unit shares from 2012 to 2013.

    The change is defined as:
        shares_2013 − shares_2012
    """

    # Ensure that the database actually holds both years.  This makes the
    # logic more robust and guards against accidental schema/data changes
    # in later augmented versions of the environment.
    available_years = set(get_available_years_for_nonvested_incentive_shares())
    required_years = {2012, 2013}
    missing = required_years - available_years
    if missing:
        raise ValueError(
            f"Database is missing required year(s) for computation: {sorted(missing)}"
        )

    shares_2012 = get_nonvested_incentive_shares_for_year(2012)
    shares_2013 = get_nonvested_incentive_shares_for_year(2013)

    return shares_2013 - shares_2012


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Determine the change in non-vested incentive/performance unit "
            "shares (in thousands) between fiscal-year-end 2012 and 2013."
        )
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    change = compute_change_between_2012_and_2013()

    # Write the numeric answer as plain text.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(change))


if __name__ == "__main__":
    main()
