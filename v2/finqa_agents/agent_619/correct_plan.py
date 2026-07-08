import argparse

# Import the high-level domain tools (these wrap the DB and any maths needed)
from tools import (
    get_option_grant_count,
    get_exercise_price,
    compute_value_in_millions,
)


OFFICER_NAME = "j . wayne leonard"  # spelling follows the DB exactly
GRANT_YEAR = 2008                    # the year the question targets


def main() -> None:
    """Determine the total dollar value (in millions) of J. Wayne Leonard’s
    2008 stock-option grant and persist it to *--output*.

    The required steps mirror the reasoning a human (or later, the agent) would
    take:

    1. Look-up how many option shares Leonard received in 2008.
    2. Retrieve the exercise price that applies to 2008 grants.
    3. Multiply and convert to millions of dollars, rounded to one decimal place.
    4. Write the numeric answer to disk.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Fetch the raw data from the DB via our abstracted tools
    # ------------------------------------------------------------------
    option_count = get_option_grant_count(OFFICER_NAME, GRANT_YEAR)
    price_per_share = get_exercise_price(GRANT_YEAR)

    # ------------------------------------------------------------------
    # 2. Perform the monetary calculation (millions of USD)
    # ------------------------------------------------------------------
    value_millions = compute_value_in_millions(option_count, price_per_share)

    # ------------------------------------------------------------------
    # 3. Persist the answer exactly as a string (e.g. "18.9")
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(value_millions))


if __name__ == "__main__":
    main()
