import argparse

# Import the abstracted tools created in tools.py
from tools import get_msrs_balance, calculate_ratio

def main():
    """Derive the required MSRS ratio using only the exposed tools.

    1. Fetch the Mortgage Servicing Rights (MSRS) balances for 2008 and 2007
       via get_msrs_balance.
    2. Compute the ratio of the two balances using calculate_ratio.
    3. Persist the result to the file path provided via --output.
    """
    parser = argparse.ArgumentParser(
        description="Compute the ratio of MSRS (2008 vs 2007) using the predefined tools.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # --- Step 1: Retrieve data through tools ---
    msrs_2008 = get_msrs_balance(2008)
    msrs_2007 = get_msrs_balance(2007)

    # --- Step 2: Compute ratio ---
    ratio = calculate_ratio(msrs_2008, msrs_2007)

    # --- Step 3: Persist answer ---
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
