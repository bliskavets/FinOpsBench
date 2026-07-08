import argparse
from tools import (
    get_allowance_for_prime_mortgage_option_arm,
    get_net_aggregate_carrying_amount_of_pools,
)

def main():
    parser = argparse.ArgumentParser(description="Compute the desired ratio and write it to a file.")
    parser.add_argument("--output", required=True, help="Path where the answer should be stored.")
    args = parser.parse_args()

    # Step 1: Retrieve individual numeric facts via the dedicated tools
    allowance_bln = get_allowance_for_prime_mortgage_option_arm()            # in billions
    carrying_bln = get_net_aggregate_carrying_amount_of_pools()              # in billions

    # Step 2: Compute the ratio
    ratio = allowance_bln / carrying_bln

    # Step 3: Round to three decimal places for consistency with reference
    answer_str = f"{ratio:.3f}"

    # Step 4: Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()