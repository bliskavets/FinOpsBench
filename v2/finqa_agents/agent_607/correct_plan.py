import argparse
from tools import (
    convert_natural_date_to_iso,
    get_cumulative_value,
    calculate_total_return,
)


QUESTION_COMPANY = "Global Payments"
START_DATE_HUMAN = "may 31 2012"
END_DATE_HUMAN = "may 31 2015"
INITIAL_INVESTMENT = 1_000_000  # $1,000,000


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Convert the human-readable dates to ISO format understood by the DB
    # --------------------------------------------------------------
    start_iso = convert_natural_date_to_iso(START_DATE_HUMAN)
    end_iso = convert_natural_date_to_iso(END_DATE_HUMAN)

    # --------------------------------------------------------------
    # 2. Fetch the cumulative values for the company on both dates
    # --------------------------------------------------------------
    start_cum_val = get_cumulative_value(QUESTION_COMPANY, start_iso)
    end_cum_val = get_cumulative_value(QUESTION_COMPANY, end_iso)

    if start_cum_val is None or end_cum_val is None:
        raise RuntimeError("Required price data not found in the database.")

    # --------------------------------------------------------------
    # 3. Compute the total dollar return on the investment
    # --------------------------------------------------------------
    total_return_dollars = calculate_total_return(
        INITIAL_INVESTMENT, start_cum_val, end_cum_val
    )

    # --------------------------------------------------------------
    # 4. Persist the answer
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(total_return_dollars))


if __name__ == "__main__":
    main()
