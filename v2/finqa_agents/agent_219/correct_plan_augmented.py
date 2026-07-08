import argparse
from tools_augmented import (
    find_instrument_id_by_name,
    get_yearly_maturity,
    calculate_difference,
    percentage_from_fraction,
)


###############################################################################
# Correct plan for the *augmented* environment                                #
#                                                                             #
# Steps to arrive at the answer:                                              #
#   1. Locate the "Consolidated Debt Maturities" instrument to obtain its ID. #
#   2. Query the scheduled maturity amounts for 2009 and 2010.                #
#   3. Compute the arithmetic difference (2010 − 2009).                       #
#   4. Convert that difference into a percentage of the 2010 figure,          #
#      truncating to one decimal place.                                       #
###############################################################################

def _get_consolidated_debt_instrument_id() -> int:
    """Helper that returns the instrument_id for Consolidated Debt Maturities."""
    candidates = find_instrument_id_by_name("consolidated debt maturities")
    if not candidates:
        # Fall back — search using a looser keyword just in case schema changes.
        candidates = find_instrument_id_by_name("consolidated debt")
    if not candidates:
        raise RuntimeError("Could not locate the Consolidated Debt Maturities instrument in DB.")

    # Prefer the exact match if several candidates are returned.
    for inst_id, name, _ in candidates:
        if name.lower() == "consolidated debt maturities":
            return inst_id
    # Otherwise pick the first candidate (deterministic because SQL returns in insertion order).
    return candidates[0][0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the relevant instrument (one hop via search tool)
    # ------------------------------------------------------------------
    instrument_id = _get_consolidated_debt_instrument_id()

    # ------------------------------------------------------------------
    # 2) Retrieve maturity amounts for 2009 and 2010 (second hop)
    # ------------------------------------------------------------------
    amt_2009 = get_yearly_maturity(instrument_id, "2009")
    amt_2010 = get_yearly_maturity(instrument_id, "2010")

    # ------------------------------------------------------------------
    # 3) Calculate the raw difference & translate to percentage (third hop)
    # ------------------------------------------------------------------
    diff = calculate_difference(amt_2009, amt_2010)
    answer = percentage_from_fraction(diff, amt_2010, decimals=1)

    # ------------------------------------------------------------------
    # 4) Persist the answer so the evaluation script can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()