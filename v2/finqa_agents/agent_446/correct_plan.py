import argparse

from tools import (
    get_beginning_balance,
    get_ending_balance,
    compute_percentage_change,
)

def main(output_path: str) -> str:
    """Derives the growth rate in the balance of unrecognized tax benefits
    during fiscal year 2011 using the provided abstraction layer (tools).

    Steps:
        1. Fetch the beginning and ending balances for 2011 via dedicated tools.
        2. Compute the percentage change using the helper utility tool.
        3. Persist the resulting percentage string to the requested output file.

    The answer is returned so that external callers (e.g., the testing harness)
    can still capture it programmatically if they wish.
    """

    # 1️⃣  Retrieve required data through high-level tools (no direct SQL)
    beginning_2011 = get_beginning_balance(2011)
    ending_2011 = get_ending_balance(2011)

    # 2️⃣  Calculate growth rate with one decimal place (financial rounding)
    growth_rate_str = compute_percentage_change(beginning_2011, ending_2011, decimals=1)

    # 3️⃣  Write the answer to the designated output path
    with open(output_path, "w") as fp:
        fp.write(growth_rate_str)

    return growth_rate_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()
    main(args.output)
