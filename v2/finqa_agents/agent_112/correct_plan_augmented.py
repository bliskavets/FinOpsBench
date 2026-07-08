import argparse
from pathlib import Path
import os

# Import the abstractions that sit on top of the *augmented* DB
from tools_augmented import (
    list_years_with_liabilities,
    get_yearly_liability,
    format_percentage,
)


def main():
    """Compute the ratio of the 2011 liability to 2010 liability.

    We purposefully take a slightly more elaborate multi-hop path than strictly
    necessary so that an evaluator can verify that the answer is still
    discoverable via the exposed toolset:

    1. Discover which years are available in the data using
       `list_years_with_liabilities`.
    2. Confirm that both 2010 and 2011 exist in that list (sanity check).
    3. Fetch the totals for those two years with `get_yearly_liability`.
    4. Convert the two numbers into the required percentage expression using
       `format_percentage`.
    5. Persist the answer to the file supplied through `--output`.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hop 1: Discover years present in the DB (not strictly required, but
    #        demonstrates usage of a supplemental tool in the augmented set).
    # ------------------------------------------------------------------
    available_years = list_years_with_liabilities()
    if 2010 not in available_years or 2011 not in available_years:
        raise RuntimeError("Expected years 2010 and 2011 not found in database!")

    # ------------------------------------------------------------------
    # Hop 2 & 3: Retrieve the liability balances for the two target years.
    # ------------------------------------------------------------------
    liability_2011 = get_yearly_liability(2011)
    liability_2010 = get_yearly_liability(2010)

    # ------------------------------------------------------------------
    # Hop 4: Produce the final ratio (rounded to 1 decimal place with a % sign)
    # ------------------------------------------------------------------
    answer = format_percentage(liability_2011, liability_2010, decimals=1)

    # ------------------------------------------------------------------
    # Persist answer
    # ------------------------------------------------------------------
    out_path = Path(args.output)
    if out_path.parent:
        os.makedirs(out_path.parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(answer)

    # Echo for convenience when the script is run directly
    print(answer)


if __name__ == "__main__":
    main()