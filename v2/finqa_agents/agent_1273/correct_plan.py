import argparse
from pathlib import Path

from tools import get_employee_purchased_shares, percent_change


def main() -> str:
    """Compute the required percent change using the exposed tools."""
    # Retrieve the raw figures (in millions) for the two years in question
    shares_2009 = get_employee_purchased_shares(2009)
    shares_2008 = get_employee_purchased_shares(2008)

    # Transform the numeric values into the presentation-ready percentage string
    answer = percent_change(shares_2009, shares_2008)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    result = main()

    # Persist the answer for downstream evaluation
    Path(args.output).write_text(result)
