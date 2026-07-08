import argparse

from tools import (
    get_direct_amount_for_year,
    get_ceded_amount_for_year,
    compute_ratio,
)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of direct amount to ceded amount for 2008")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Fetch values for 2008 using the provided abstraction tools
    direct_2008 = get_direct_amount_for_year(2008)
    ceded_2008 = get_ceded_amount_for_year(2008)

    # Step 2: Compute the ratio with the helper tool
    ratio = compute_ratio(direct_2008, ceded_2008, precision=2)

    # Step 3: Persist the answer
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
