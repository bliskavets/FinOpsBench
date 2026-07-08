import argparse
from tools import list_credit_commitment_categories, get_commitment_amount_millions

# Target date constant for this task
TARGET_DATE = "2010-12-31"


def compute_us_share_percentage(date: str) -> int:
    """Return the rounded percentage of U.S. commitments out of total commitments."""
    categories = list_credit_commitment_categories(date)

    total_us = 0
    total_all = 0

    for cat in categories:
        us_amt = get_commitment_amount_millions(date, cat, "US")
        o_us_amt = get_commitment_amount_millions(date, cat, "OutsideUS")

        total_us += us_amt
        total_all += us_amt + o_us_amt

    if total_all == 0:
        raise ValueError("Total commitments cannot be zero – check data integrity.")

    pct = round(total_us / total_all * 100)
    return pct


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of Citigroup 2010 credit commitments that are U.S.-based using provided tools.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer string will be written")
    args = parser.parse_args()

    percentage = compute_us_share_percentage(TARGET_DATE)
    answer = f"{percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()