import argparse
from pathlib import Path

# Import necessary helpers from augmented toolset
from tools_augmented import (
    get_amount_for_instrument_year,
    compute_ratio,
)


def main():
    """Follow the minimal multi-hop chain that an agent is expected to discover.

    1. Fetch 2006 payment amount (USD millions) for dealer remarketable securities.
    2. Fetch 2006 payment amount (USD millions) for medium-term notes.
    3. Compute the rounded ratio dealer / medium-term.
    4. Persist the answer in the file supplied via --output.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be saved")
    args = parser.parse_args()

    # Step 1 & 2: data retrieval through high-level abstractions
    dealer_amt = get_amount_for_instrument_year("dealer remarketable securities", 2006)
    mtn_amt = get_amount_for_instrument_year("medium-term notes", 2006)

    # Step 3: arithmetic
    ratio = compute_ratio(dealer_amt, mtn_amt, digits=2)

    # Step 4: write result
    Path(args.output).write_text(str(ratio))
    print(ratio)  # aid during manual runs


if __name__ == "__main__":
    main()
