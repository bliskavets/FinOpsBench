import argparse
from tools import get_amount_millions


def compute_lease_percentage_2015() -> str:
    """Compute the percentage of 2015 lease obligations over 2015 total commitments."""
    # Step 1: pull the two individual numbers from the database via the public tools
    lease_2015 = get_amount_millions("lease obligations", 2015)
    total_2015 = get_amount_millions("total", 2015)

    # Step 2: compute the ratio and convert to a whole-number percentage
    pct = (lease_2015 / total_2015) * 100
    pct_round = round(pct)  # expected disclosure rounds to whole-number
    return f"{pct_round}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_lease_percentage_2015()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()