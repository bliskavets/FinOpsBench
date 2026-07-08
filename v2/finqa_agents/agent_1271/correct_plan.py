import argparse
import re
from tools import (
    list_available_credit_instruments,
    get_amount_for_instrument_and_year,
    compute_percentage_change,
)


def find_instrument_name(search_phrase: str):
    """Return the canonical instrument name that contains *all* words from
    the search_phrase (case-insensitive). Raises ValueError if not found.
    This indirection mimics what an agent would have to do when it knows
    the concept but not the exact wording stored in the DB.
    """
    words = [w.lower() for w in re.split(r"\s+", search_phrase.strip()) if w]
    for candidate in list_available_credit_instruments():
        lc = candidate.lower()
        if all(w in lc for w in words):
            return candidate
    raise ValueError(f"Instrument matching '{search_phrase}' not found.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # 1. Resolve the exact instrument name stored in the database
    instrument = find_instrument_name("standby letters of credit")

    # 2. Retrieve the amounts for 2008 and 2009 (values are in millions)
    amt_2008 = get_amount_for_instrument_and_year(instrument, 2008)
    amt_2009 = get_amount_for_instrument_and_year(instrument, 2009)

    if amt_2008 is None or amt_2009 is None:
        raise RuntimeError("Failed to retrieve required amounts from the database.")

    # 3. Compute the percentage change from 2008 to 2009
    pct_change = compute_percentage_change(amt_2008, amt_2009, decimals=1)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(pct_change)


if __name__ == "__main__":
    main()
