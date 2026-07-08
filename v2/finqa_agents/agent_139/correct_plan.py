import argparse

# Import the *individual* low-level tools (multi-hop)
from tools import (
    get_income_from_continuing_ops,
    get_basic_eps,
    calculate_shares_outstanding,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # --- Step-1: fetch raw data points for 2008 ---
    income_millions = get_income_from_continuing_ops(2008)
    basic_eps = get_basic_eps(2008)

    # --- Step-2: derive the weighted-average basic shares outstanding ---
    shares_outstanding_mil = calculate_shares_outstanding(income_millions, basic_eps)

    # The question wording: "what was the number of shares available for the basic earnings per share"
    # Financial statements present that figure in *millions* of shares.  We therefore output the
    # computed value directly (already rounded to one decimal place by the helper).
    with open(args.output, "w") as f:
        f.write(f"{shares_outstanding_mil}")


if __name__ == "__main__":
    main()