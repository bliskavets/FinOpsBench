import argparse
from typing import List, Optional

# Import the tools created in tools.py
from tools import (
    list_all_facilities,
    get_carrying_value_million,
    get_impairment_expense_million,
    calculate_percentage,
)


TARGET_KEYWORDS = {"huntington", "beach"}

def _locate_huntington_beach(facilities: List[str]) -> Optional[str]:
    """Return the exact facility name that corresponds to the Huntington Beach plant.

    We do *not* hard-code the exact name.  Instead, we search through the list of
    facilities provided by the database and pick the first one that contains all
    of the target keywords (ignoring case).  This keeps the logic general while
    still deterministic for our synthetic DB.
    """
    for name in facilities:
        lowered = name.lower()
        if all(kw in lowered for kw in TARGET_KEYWORDS):
            return name
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Discover the facility name programmatically from the database.
    facilities = list_all_facilities()
    huntington_name = _locate_huntington_beach(facilities)
    if huntington_name is None:
        raise ValueError("Could not find Huntington Beach facility in database.")

    # 2. Retrieve numeric facts.
    carrying_val = get_carrying_value_million(huntington_name)
    impairment_val = get_impairment_expense_million(huntington_name)

    if carrying_val is None or impairment_val is None:
        raise ValueError("Necessary financial figures are missing from the database.")

    # 3. Compute percentage write-down.
    pct = calculate_percentage(impairment_val, carrying_val, decimals=1)
    if pct is None:
        raise ValueError("Could not compute percentage write-down.")

    answer = f"{pct}%"

    # 4. Persist the answer for the test harness.
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
