import argparse
from pathlib import Path

# Import the high-level tools that abstract away direct DB access
from tools import (
    get_dealer_remarketable_amount_2006,
    get_medium_term_notes_amount_2006,
    compute_ratio,
)

def main():
    """Derive the requested ratio by composing the available tools.

    1. Retrieve the 2006 payment amounts for each debt instrument via their
       dedicated tools (data layer abstraction).
    2. Feed both amounts into the arithmetic helper `compute_ratio` to obtain
       the dealer-to-medium-term-notes ratio, rounded to two decimals.
    3. Persist the answer in the file path provided through `--output`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be saved")
    args = parser.parse_args()

    # Step 1: fetch data
    dealer_amount = get_dealer_remarketable_amount_2006()
    medium_term_amount = get_medium_term_notes_amount_2006()

    # Step 2: compute ratio
    ratio = compute_ratio(dealer_amount, medium_term_amount, digits=2)

    # Step 3: write result
    Path(args.output).write_text(str(ratio))
    # Optional console echo for quick inspection during dev/testing
    print(ratio)


if __name__ == "__main__":
    main()
