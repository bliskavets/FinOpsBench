import argparse

from tools_augmented import (
    get_lease_type_id,
    get_expense_for_lease_type,
    get_facility_gross_cost_by_name,
    compute_percentage,
)


def main(output_path: str):
    """Derive the required percentage using the *augmented* tool set.

    Steps (multi-hop):
    1. Resolve the numeric lease_type_id for the keyword 'operating'.
    2. Fetch 2015 operating-lease expense via that id.
    3. Retrieve the capital-lease facility gross cost for 2015 for the specific
       facility that the scenario says was funded by the company ("Utility plant JV facilities").
    4. Compute rental-expense-to-gross-cost percentage rounded to one decimal.
    5. Persist as a percentage string (e.g., "13.5%").
    """

    # 1. Lease-type IDs
    operating_id = get_lease_type_id("operating")

    # 2. 2015 expense for operating leases (USD millions)
    rental_expense_2015 = get_expense_for_lease_type(operating_id, 2015)

    # 3. Gross cost for the relevant capital-lease facility (USD millions)
    gross_cost_2015 = get_facility_gross_cost_by_name("Utility plant JV facilities", 2015)

    # 4. Compute percentage
    pct = compute_percentage(rental_expense_2015, gross_cost_2015, decimals=1)

    # 5. Output
    answer = f"{pct}%"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage of rental expense to gross cost (augmented env)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)