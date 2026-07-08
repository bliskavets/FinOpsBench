import argparse

from tools import valuation_allowance_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: retrieve percentage change in valuation allowance from 2012 to 2013
    answer = valuation_allowance_change(2012, 2013)

    # Step 2: write the answer to the specified output path
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
