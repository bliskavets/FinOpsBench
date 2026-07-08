import argparse
from pathlib import Path
from typing import Dict

from tools_augmented import (
    get_obligations_for_year,
)

def compute_bank_percentage_2011() -> str:
    """Return the percentage of 2011 obligations attributable to the bank.

    Rationale for the augmented environment:
    ---------------------------------------
    • The augmented DB introduces component-level storage and many noise
      entities.  The helper `get_obligations_for_year` already aggregates all
      components for every entity for a given year, so we leverage it and
      avoid re-implementing aggregation logic.

    • We purposely *do not* assume that a clean entity called exactly "bank"
      is always present.  Instead, after pulling the full list of (name →
      amount) pairs for 2011 we look for the record whose lower-case name is
      exactly "bank".  If that cannot be found we raise – this keeps the logic
      robust across future schema tweaks.

    The function therefore performs two tool hops:
        1. get_obligations_for_year(2011) – obtain a mapping for all entities.
        2. Extract numerator (bank) & denominator (total) and compute the
           percentage rounded to one decimal place.
    """

    # --- Hop 1: pull all 2011 obligations (already aggregated) --------------
    obligations_2011: Dict[str, float] = {
        name.lower(): amt for name, amt in get_obligations_for_year(2011)
    }

    # --- Validate & extract needed numbers ----------------------------------
    try:
        bank_2011 = obligations_2011["bank"]
    except KeyError:
        raise RuntimeError("Expected entity 'bank' not found in obligations for 2011 – DB inconsistent.")

    try:
        total_2011 = obligations_2011["total"]
    except KeyError:
        raise RuntimeError("Expected aggregate entity 'total' not found – DB inconsistent.")

    if total_2011 == 0:
        raise ZeroDivisionError("Total obligations for 2011 is zero; cannot compute percentage.")

    # --- Compute percentage --------------------------------------------------
    percentage = round(bank_2011 / total_2011 * 100, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute 2011 bank obligation percentage using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = compute_bank_percentage_2011()

    # Ensure parent directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
