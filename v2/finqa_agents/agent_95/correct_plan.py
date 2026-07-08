import argparse
from tools import get_percentage_rent_amount, add_two_amounts

"""
correct_plan.py
----------------
This script represents the *gold* plan that an agent should be able to
re-discover using only the public tool interface.

Task:  
    "total percentage rents approximated what in thousands for the years ended
     December 31, 2002 and 2001?"

Solution strategy (2-hop):
    1. Retrieve the amount for 2002 with `get_percentage_rent_amount`.
    2. Retrieve the amount for 2001 with the same tool.
    3. Add both amounts via the arithmetic utility `add_two_amounts`.

The resulting value is written to the path supplied via `--output`.
"""


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Compute total percentage rents (in thousands) for 2002 and 2001."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --- Step 1 & 2: Fetch individual amounts ---
    amount_2002 = get_percentage_rent_amount(2002)
    amount_2001 = get_percentage_rent_amount(2001)

    # --- Step 3: Sum them ---
    total_amount = add_two_amounts(amount_2002, amount_2001)

    # --- Persist answer ---
    with open(args.output, "w") as f:
        f.write(str(total_amount))


if __name__ == "__main__":
    main()
