import argparse
from typing import List

from tools import (
    list_note_issuance_ids_for_issuer,
    get_note_issuance_year,
    get_note_issuance_value_thousand,
)


def calculate_total_2014_kilimanjaro_notes() -> int:
    """Return total face value (in thousands of USD) of Kilimanjaro notes issued in 2014."""

    total = 0

    # 1. Retrieve every issuance id for the issuer
    issuance_ids: List[int] = list_note_issuance_ids_for_issuer("Kilimanjaro")

    # 2. Iterate through each issuance, filter by year == 2014, accumulate the value
    for note_id in issuance_ids:
        year = get_note_issuance_year(note_id)
        if year == 2014:
            value_thousand = get_note_issuance_value_thousand(note_id)
            total += value_thousand

    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    answer = calculate_total_2014_kilimanjaro_notes()

    # Write the answer into the requested file as a plain string
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
