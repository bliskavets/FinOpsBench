import argparse
from tools import (
    find_quarter_ids_by_month_and_year,
    get_high_low_by_quarter_id,
)


def compute_max_variance_for_sep_2005() -> float:
    """Follow the tool-based reasoning chain to obtain the answer.

    1. Locate all quarter rows that mention September 2005.
    2. For every such quarter, fetch the intraday high / low prices.
    3. Compute (high − low) for each and return the maximum value rounded to
       two decimal places.
    """
    # Step-1: find candidate quarters
    quarter_ids = find_quarter_ids_by_month_and_year("September", 2005)
    if not quarter_ids:
        raise RuntimeError("No quarter data found for September 2005")

    # Step-2 & 3: compute variances and pick the maximum
    max_variance = None
    for qid in quarter_ids:
        prices = get_high_low_by_quarter_id(qid)
        if prices is None:
            continue  # defensive, though should not occur
        variance = prices["high"] - prices["low"]
        if (max_variance is None) or (variance > max_variance):
            max_variance = variance

    if max_variance is None:
        raise RuntimeError("Could not compute variance – missing price data")

    # Round to 2 decimal places per the formatting in the provided answer.
    return round(max_variance, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = compute_max_variance_for_sep_2005()

    # Write the answer as a plain string
    with open(args.output, "w") as f_out:
        f_out.write(str(result))


if __name__ == "__main__":
    main()
