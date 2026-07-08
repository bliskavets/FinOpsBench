import argparse

from tools_augmented import (
    get_liability_type_id,
    fetch_liability_balance_million,
    subtract_numbers,
    get_unit_multiplier,
    multiply_numbers,
)

"""
correct_plan_augmented.py
=========================
Ground-truth solution path for the *augmented* synthetic environment.
The reasoning chain mirrors what an ideal tool-calling agent must do:

1. Resolve the internal identifier of the liability named
   "Asset Retirement Obligation" (ARO).
2. Retrieve the year-end balances (in millions of USD) for 2002 and 2003.
3. Compute the delta (2003 minus 2002) — still expressed in millions.
4. Obtain the numeric multiplier to convert from "million_usd" to raw dollars.
5. Apply the multiplier and cast to `int` to yield the final answer.
6. Persist the answer to the file indicated by `--output`.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain liability_type_id for ARO
    aro_id = get_liability_type_id("Asset Retirement Obligation")
    if aro_id is None:
        raise RuntimeError("Could not locate liability type 'Asset Retirement Obligation'.")

    # Step 2 – fetch balances for 2002 and 2003 (in millions USD)
    bal_2002_mil = fetch_liability_balance_million(aro_id, 2002)
    bal_2003_mil = fetch_liability_balance_million(aro_id, 2003)
    if bal_2002_mil is None or bal_2003_mil is None:
        raise RuntimeError("Missing ARO balance for 2002 or 2003.")

    # Step 3 – compute the change (still in millions)
    change_mil = subtract_numbers(bal_2003_mil, bal_2002_mil)

    # Step 4 – convert to absolute dollars
    multiplier = get_unit_multiplier("million_usd")
    if multiplier is None:
        raise RuntimeError("Unit multiplier for 'million_usd' not found.")

    change_dollars = int(multiply_numbers(change_mil, multiplier))

    # Step 5 – write the answer
    with open(args.output, "w") as f:
        f.write(str(change_dollars))


if __name__ == "__main__":
    main()
