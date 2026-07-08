import argparse
from tools import (
    get_company_id_by_name,
    get_cumulative_return_on_date,
    calculate_percentage_return,
)


START_DATE = "2006-12-31"
END_DATE = "2011-12-31"
COMPANY_NAME = "Ball Corporation"

def derive_five_year_return() -> str:
    """Derive the five-year shareholder return for Ball Corporation using the toolbox."""

    # 1. Translate the human-readable name to its internal identifier.
    company_id = get_company_id_by_name(COMPANY_NAME)
    if company_id is None:
        raise RuntimeError(f"Company '{COMPANY_NAME}' not found in the database.")

    # 2. Pull the cumulative return figures for the start and end dates.
    start_val = get_cumulative_return_on_date(company_id, START_DATE)
    end_val = get_cumulative_return_on_date(company_id, END_DATE)
    if start_val is None or end_val is None:
        raise RuntimeError("Missing cumulative return data for one of the required dates.")

    # 3. Convert the two figures into the percentage answer expected by the question.
    return calculate_percentage_return(start_val, end_val)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = derive_five_year_return()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
