import argparse
from pathlib import Path

# Import the tools the agent itself will later use.  We purposefully compose
# them here to demonstrate the multi-hop pathway that an agent will have to
# discover on its own.
from tools import (
    list_future_lease_periods,
    get_lease_payment,
    calculate_percentage,
)


COMPANY = "The Goldman Sachs Group, Inc."
AS_OF_YEAR = 2016
TARGET_PERIOD = "2018"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of future minimum rental payments due in a given period.")
    parser.add_argument("--output", required=True, help="Where the final answer string will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which period labels exist for the requested snapshot so we
    #    do not hard-code any period except the *target* one.  (This is an
    #    illustrative use of the first tool; an agent will have to do the
    #    same enumeration step.)
    # ------------------------------------------------------------------
    available_periods = list_future_lease_periods(COMPANY, AS_OF_YEAR)

    if TARGET_PERIOD not in available_periods:
        raise RuntimeError(
            f"Requested period '{TARGET_PERIOD}' not found for company '{COMPANY}' in {AS_OF_YEAR}. Available: {available_periods}")

    # ------------------------------------------------------------------
    # 2. Retrieve the numerator (payment for 2018) and the denominator (TOTAL).
    #    These calls illustrate the second tool.
    # ------------------------------------------------------------------
    payment_2018 = get_lease_payment(COMPANY, TARGET_PERIOD, AS_OF_YEAR)
    total_payment = get_lease_payment(COMPANY, "total", AS_OF_YEAR)

    # ------------------------------------------------------------------
    # 3. Convert the two raw numbers into a percentage string via the third
    #    tool.
    # ------------------------------------------------------------------
    answer = calculate_percentage(payment_2018, total_payment, round_to=0)

    # ------------------------------------------------------------------
    # 4. Persist the answer so that the testing harness can read it later on.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
