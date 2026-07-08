import argparse
from typing import List

# Import the public tools created in tools.py
from tools import (
    list_companies,
    get_company_total_capability,
    get_company_nuclear_capability,
    calculate_percentage,
)


def compute_nuclear_portion() -> str:
    """Compute the system-wide nuclear capability portion for Entergy.

    The calculation follows these logical steps (each backed by a tool call):
        1. Obtain the universe of companies (list_companies).
        2. For every company, retrieve its total and nuclear MW capability.
        3. Aggregate the MW values across all companies.
        4. Convert the aggregate ratio to a human-readable percent string
           (calculate_percentage).
    """

    # Step 1 – enumerate companies
    companies: List[str] = list_companies()

    # Step 2 & 3 – accumulate totals
    grand_total = 0.0
    grand_nuclear = 0.0
    for comp in companies:
        grand_total += get_company_total_capability(comp)
        grand_nuclear += get_company_nuclear_capability(comp)

    # Step 4 – derive percentage string
    return calculate_percentage(grand_nuclear, grand_total)


def main(output_path: str) -> None:
    answer = compute_nuclear_portion()

    # Persist the answer so the harness can read it later.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using tools to compute nuclear capability portion.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)