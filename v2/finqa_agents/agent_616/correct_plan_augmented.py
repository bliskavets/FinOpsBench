import argparse

from tools_augmented import (
    list_lease_categories,
    get_commitment_amount_for_year_and_category,
    get_total_operating_lease_commitments,
)

def main(output_path: str):
    """Compute the 2017 operating-lease commitment percentage using the
    **augmented** tool-set.

    Logical steps executed (mirrors an agentic chain-of-thought):
        1. Ask the DB which lease categories exist.
        2. For every category, fetch the 2017 commitment amount and sum them
           to obtain the year-specific total.
        3. Retrieve the grand total of all operating-lease commitments from
           the summary table.
        4. Compute  (year_total / grand_total) * 100  and round to one decimal
           place.
        5. Persist the final answer string to *output_path*.
    """

    # Step-1: discover categories
    categories = list_lease_categories()  # e.g. ["Office", "Equipment", "Vehicles"]

    # Step-2: aggregate 2017 commitments across categories
    year_total = 0.0
    for cat in categories:
        year_total += get_commitment_amount_for_year_and_category("2017", cat)

    # Step-3: fetch the overall total
    grand_total = get_total_operating_lease_commitments()
    if grand_total == 0:
        raise ZeroDivisionError("Grand total of operating-lease commitments is zero – invalid dataset.")

    # Step-4: percentage calculation
    percentage = round(year_total / grand_total * 100, 1)
    answer = f"{percentage}%"  # Ensure the percent sign is included exactly once

    # Step-5: write answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2017 lease commitments as % of total (augmented edition)")
    parser.add_argument("--output", required=True, help="Path to write answer string")
    args = parser.parse_args()
    main(args.output)
