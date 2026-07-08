import argparse

from tools import (
    list_issuance_ids_for_issuer,
    filter_ids_by_year_range,
    sum_amounts_thousand,
)


def compute_total_kilimanjaro_notes(start_year: int = 2014, end_year: int = 2017) -> int:
    """Follow the logical multi-hop path using the public tools to obtain the
    total value (in thousands) of notes issued by Kilimanjaro between the
    supplied years.
    
    Steps:
      1. Discover every issuance record id for the issuer "Kilimanjaro".
      2. Keep only those ids whose issue_date year is within the range.
      3. Aggregate their amount_thousand values.
    """

    # 1. Fetch every issuance id belonging to Kilimanjaro
    issuance_ids = list_issuance_ids_for_issuer("Kilimanjaro")

    # 2. Narrow the list to the desired time window
    filtered_ids = filter_ids_by_year_range(issuance_ids, start_year, end_year)

    # 3. Sum the amounts (in thousands)
    total_thousands = sum_amounts_thousand(filtered_ids)
    return total_thousands


def main():
    parser = argparse.ArgumentParser(
        description="Compute total Kilimanjaro notes issued between 2014 and 2017 (in thousands)."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    result = compute_total_kilimanjaro_notes()

    # Write the numeric answer exactly as a string
    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
