import argparse
from tools import fetch_total_for_obligation, fetch_overall_commitments_total


def compute_purchase_obligation_percentage() -> str:
    """Return percentage of total commitments that are purchase obligations.

    The function pulls two independent facts via separate tools and then
    combines them.  No single tool discloses the final answer directly,
    forcing a two-hop reasoning chain (retrieve the two values -> derive
    percentage).
    """
    purchase_total = fetch_total_for_obligation("purchase obligations")
    if purchase_total is None:
        raise ValueError("Could not retrieve purchase obligations total from DB.")

    grand_total = fetch_overall_commitments_total()

    # Compute the share as an integer percentage rounded to the nearest whole
    # number, then append the percent sign as required by the expected answer
    percentage = round((purchase_total / grand_total) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_purchase_obligation_percentage()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
