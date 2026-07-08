import argparse
from typing import List

# Import tools from the augmented toolset
from tools_augmented import (
    list_note_ids_by_type,
    list_years_with_expense,
    get_interest_expense,
    add_values,
)


TARGET_NOTE_TYPE = "long-term subordinated"
START_YEAR = 2014
END_YEAR = 2016


def gather_relevant_expenses() -> List[int]:
    """Return a flat list with every yearly interest-expense figure (thousands
    of USD) for *long-term subordinated* notes in the 2014–2016 range."""

    amounts: List[int] = []

    # 1) Identify all note_ids that are classified as long-term subordinated
    ltsn_ids = list_note_ids_by_type(TARGET_NOTE_TYPE)

    # 2) Iterate through each note → years → expense amount
    for note_id in ltsn_ids:
        years = list_years_with_expense(note_id)
        # keep only 2014–2016 inclusive
        relevant_years = [y for y in years if START_YEAR <= y <= END_YEAR]
        for yr in relevant_years:
            amounts.append(get_interest_expense(note_id, yr))

    return amounts


def main():
    parser = argparse.ArgumentParser(
        description="Compute total 2014-2016 interest expense for long-term subordinated notes (augmented env)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Gather all relevant individual amounts
    expenses = gather_relevant_expenses()

    # Sum them up via dedicated numerical helper
    total_thousands = add_values(expenses)

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(str(total_thousands))


if __name__ == "__main__":
    main()