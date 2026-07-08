import argparse

from tools import (
    get_excluded_restricted_shares,
    compute_absolute_difference,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Destination file where the answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the data we need through the exposed tools
    # ------------------------------------------------------------------
    shares_2016 = get_excluded_restricted_shares(2016)
    shares_2015 = get_excluded_restricted_shares(2015)

    # ------------------------------------------------------------------
    # 2. Compute the absolute variation (difference) between the years
    # ------------------------------------------------------------------
    variation = compute_absolute_difference(shares_2016, shares_2015)

    answer = str(variation)

    # ------------------------------------------------------------------
    # 3. Persist the answer so that the grader can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
