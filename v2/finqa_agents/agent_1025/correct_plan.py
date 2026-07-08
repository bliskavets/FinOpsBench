import argparse

# Import the public tools created in tools.py
from tools import get_net_cash_from_operating, compute_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Use tooling layer to answer the finance question.")
    parser.add_argument("--output", required=True, help="Path to the file where the final answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Fetch the needed data through the provided abstractions.
    # ------------------------------------------------------------------
    cash_2012 = get_net_cash_from_operating(2012)
    cash_2011 = get_net_cash_from_operating(2011)

    # ------------------------------------------------------------------
    # Step 2: Compute the required percentage change using the helper tool.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(cash_2012, cash_2011)

    # ------------------------------------------------------------------
    # Step 3: Persist the answer where the evaluation harness expects it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Print to stdout for manual debugging convenience.
    print(answer)


if __name__ == "__main__":
    main()