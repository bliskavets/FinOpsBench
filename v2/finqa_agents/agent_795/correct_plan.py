import argparse
from math import floor

from tools import (
    get_year_end_outstanding_shares,
    calculate_percentage_increase,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in shares outstanding from 2011 to 2012 by using the provided tools.",
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file that will contain the final answer"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: obtain the individual data points via the database wrapper
    # ------------------------------------------------------------------
    shares_2011 = get_year_end_outstanding_shares(2011)
    shares_2012 = get_year_end_outstanding_shares(2012)

    # ------------------------------------------------------------------
    # Step-2: compute the raw percentage increase using the helper tool
    # ------------------------------------------------------------------
    pct_increase_raw = calculate_percentage_increase(shares_2011, shares_2012)

    # ------------------------------------------------------------------
    # Step-3: format the answer to mirror the disclosure style in the
    #         original document (i.e. an integer followed by ".%" )
    # ------------------------------------------------------------------
    pct_integer = floor(pct_increase_raw)  # Drop fractional component ⇒ 33
    final_answer = f"{pct_integer}.%"      # "33.%"

    # ------------------------------------------------------------------
    # Output the answer so the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
