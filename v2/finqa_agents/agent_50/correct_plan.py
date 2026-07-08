import argparse

from tools import (
    get_pre_true_up_shares,
    get_post_true_up_shares,
    calculate_difference,
)


CLASS_NAME = "class usa"  # the stock class we are interested in


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change in outstanding Class USA shares before vs after Visa's true-up"
    )
    parser.add_argument(
        "--output", required=True, help="Path where the answer should be written"
    )
    args = parser.parse_args()

    # 1. Retrieve the number of shares before the true-up.
    pre_shares = get_pre_true_up_shares(CLASS_NAME)

    # 2. Retrieve the number of shares after the true-up.
    post_shares = get_post_true_up_shares(CLASS_NAME)

    # 3. Compute the numerical difference (multi-hop via a separate tool).
    difference = calculate_difference(pre_shares, post_shares)

    # 4. Persist the result so that the testing harness can verify it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
