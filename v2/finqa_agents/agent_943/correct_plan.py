import argparse
import os

# Import the abstracted tools the agent will also have access to
from tools import get_wholesale_commitment, compute_ratio


def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of wholesale lending-related commitments in 2010 vs 2009 ``correctly'' using only the published tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the individual commitment amounts (in $ billions)
    # ------------------------------------------------------------------
    amount_2010 = get_wholesale_commitment(2010)
    amount_2009 = get_wholesale_commitment(2009)

    if amount_2010 is None or amount_2009 is None:
        raise ValueError("Required commitment values are missing from the database.")

    # ------------------------------------------------------------------
    # Step 2: Compute the ratio, truncating to two decimal places
    # ------------------------------------------------------------------
    ratio_str = compute_ratio(amount_2010, amount_2009, precision=2)

    # ------------------------------------------------------------------
    # Step 3: Persist the result for the grader
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w") as f:
        f.write(ratio_str)


if __name__ == "__main__":
    main()
