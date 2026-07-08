import argparse

from tools import (
    get_asset_retirement_obligation,
    add_two_numbers,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain each year’s obligation (in millions)
    obligation_2007 = get_asset_retirement_obligation(2007)
    obligation_2008 = get_asset_retirement_obligation(2008)

    # Step 2 – add the two numbers (second hop)
    total_obligations = add_two_numbers(obligation_2007, obligation_2008)

    # Persist the result so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(str(total_obligations))


if __name__ == "__main__":
    main()
