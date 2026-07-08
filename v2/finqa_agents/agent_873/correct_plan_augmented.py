import argparse
from tools_augmented import (
    list_available_lease_types,
    get_lease_summary_ids_by_type,
    get_lease_amount_for_year,
    compute_percentage_change,
)

"""correct_plan_augmented.py
This script showcases the *ground-truth* multi-hop reasoning chain that an
agent is expected to follow in the **augmented** environment.  The steps are:

1. Discover which lease categories exist by calling `list_available_lease_types()`.
2. Select the category that corresponds to operating leases (the question is
   explicitly about “rent expense under operating leases”).
3. Retrieve the internal `summary_id`(s) representing that category via
   `get_lease_summary_ids_by_type()`.
4. Use the `summary_id` to fetch the monetary amounts for FY-2012 and FY-2011
   with two separate calls to `get_lease_amount_for_year()`.
5. Calculate the percentage change using the generic math helper
   `compute_percentage_change()`.
6. Round to the nearest whole percent and write the answer to `--output`.

An autonomous agent must chain at least *three* tool invocations to reach the
solution, satisfying the “multi-hop” requirement of the benchmark.
"""

def main(output_path: str):
    # Step 1: list categories and pick the operating-lease one
    lease_types = list_available_lease_types()
    operating_type = None
    for lt in lease_types:
        if "operating" in lt.lower():
            operating_type = lt
            break
    if operating_type is None:
        raise RuntimeError("Could not locate the operating-lease category in DB.")

    # Step 2: fetch summary_id(s) for this category
    summary_ids = get_lease_summary_ids_by_type(operating_type)
    if not summary_ids:
        raise RuntimeError("No summary_id found for operating leases.")

    # The dataset currently stores a single summary per type; take the first.
    summary_id = summary_ids[0]

    # Step 3 & 4: obtain the two yearly figures needed
    rent_2012 = get_lease_amount_for_year(summary_id, 2012)
    rent_2011 = get_lease_amount_for_year(summary_id, 2011)

    # Step 5: compute percentage change
    pct_change_raw = compute_percentage_change(rent_2012, rent_2011)

    # Step 6: round and format
    pct_change = round(pct_change_raw)
    answer = f"{pct_change}%"

    # Persist result
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Reference solution (augmented DB): percentage change in operating-lease rent expense 2011→2012"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer string.")
    args = parser.parse_args()
    main(args.output)