import argparse
from pathlib import Path

from tools_augmented import (
    list_available_schedules,
    get_schedule_id,
    get_year_range,
    fetch_payments,
    extract_amounts,
    calculate_total,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path where the final answer will be written"
    )
    args = parser.parse_args()

    # 1) Discover which schedules exist and pick the one that contains the
    #    expected benefit payments.  We purposely perform the discovery step
    #    so that the logic does not rely on a hard-coded primary key.
    available = list_available_schedules()
    if "expected_benefit_payments" not in available:
        raise RuntimeError(
            "Required schedule 'expected_benefit_payments' not present in the database"
        )

    schedule_id = get_schedule_id("expected_benefit_payments")
    if schedule_id is None:
        raise RuntimeError("Could not resolve schedule ID for expected benefit payments")

    # 2) Construct the list of years we are interested in: 2007-2011 inclusive
    years = get_year_range(2007, 2011)

    # 3) Pull the payment rows for that schedule & year set
    payments = fetch_payments(schedule_id, years)

    # 4) Strip the year component, leaving just the numerical amounts
    amounts = extract_amounts(payments)

    # 5) Sum them up to obtain the total expected benefit payments (in thousands)
    total_thousands = calculate_total(amounts)

    # 6) Persist the result as a plain integer string
    Path(args.output).write_text(str(total_thousands))


if __name__ == "__main__":
    main()
