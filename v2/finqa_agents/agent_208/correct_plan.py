import argparse
from pathlib import Path

from tools import (
    get_benefit_payment_for_year,
    get_year_range,
    calculate_total,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: obtain the list of target years (inclusive range 2007-2011)
    years = get_year_range(2007, 2011)

    # Step-2: fetch the expected payment for each year via the dedicated DB tool
    amounts = []
    for year in years:
        amt = get_benefit_payment_for_year(year)
        if amt is None:
            raise ValueError(f"Payment for year {year} not found in database")
        amounts.append(amt)

    # Step-3: add them up with the arithmetic helper tool
    total_payment_thousands = calculate_total(amounts)

    # Step-4: persist the answer (as a plain integer string)
    Path(args.output).write_text(str(total_payment_thousands))


if __name__ == "__main__":
    main()
