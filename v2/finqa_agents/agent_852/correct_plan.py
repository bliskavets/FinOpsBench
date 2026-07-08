import argparse
from tools import (
    get_average_investment_security_amount,
    is_first_number_greater,
)

def main(output_path: str):
    """Derive the answer for the question:
    "For 2017, were available-for-sale securities on average greater than held-to-maturity securities?"

    The function pulls the required figures via the exposed tools and
    determines the correct yes/no response.
    """

    year = 2017

    # Step 1: obtain the average amounts (in millions) for both categories
    afs_avg = get_average_investment_security_amount(year, "AFS")
    htm_avg = get_average_investment_security_amount(year, "HTM")

    if afs_avg is None or htm_avg is None:
        raise ValueError("Missing data in the synthetic database for the requested year.")

    # Step 2: compare the numbers using the comparison utility tool
    afs_greater_than_htm = is_first_number_greater(afs_avg, htm_avg)

    # Step 3: craft the final answer as required by the evaluation harness
    answer = "yes" if afs_greater_than_htm else "no"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)