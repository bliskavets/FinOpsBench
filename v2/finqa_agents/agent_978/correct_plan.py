import argparse
from pathlib import Path

from tools import (
    get_entity_obligations,
    get_total_obligations,
    list_entities,
)


def compute_bank_percentage_2011() -> str:
    """Return the percentage of 2011 obligations attributable to the bank.

    The calculation follows two hops of tool usage:
        1. Use `list_entities()` to make sure that the label "bank" is
           actually present in the database.  An agent following this plan
           would first discover valid entity names via this tool.
        2. Fetch the 2011 amount for both the bank (numerator) and the total
           (denominator) and compute the percentage.

    The value is rounded to one decimal place and returned with a trailing
    percent sign, e.g. "49.1%".
    """
    # --- Hop 1: discover entities ------------------------------------------------
    entities = [e.lower() for e in list_entities()]
    if "bank" not in entities:
        raise RuntimeError("Expected entity 'bank' not found in the database.")

    # --- Hop 2: retrieve numeric data -------------------------------------------
    bank_2011 = get_entity_obligations("bank", 2011)
    total_2011 = get_total_obligations(2011)

    # Guard against division by zero just in case
    if total_2011 == 0:
        raise ZeroDivisionError("Total obligations for 2011 is zero; cannot compute percentage.")

    percentage = round(bank_2011 / total_2011 * 100, 1)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute 2011 bank obligation percentage using tools.")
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
