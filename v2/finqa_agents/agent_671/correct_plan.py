import argparse
from typing import List

from tools import list_years_with_share_grants, fetch_share_grants


def compute_average(values: List[int]) -> float:
    """Return the arithmetic mean of a non-empty list of integers."""
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: discover which fiscal years between 2002-2004 have data
    years = list_years_with_share_grants(2002, 2004)

    # Step 2: fetch the number of shares granted for each of those years
    grants = []
    for y in years:
        shares = fetch_share_grants(y)
        if shares is not None:
            grants.append(shares)

    # Step 3: compute the average
    avg = compute_average(grants)

    answer = f"{avg:.1f}"

    # Step 4: output
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
