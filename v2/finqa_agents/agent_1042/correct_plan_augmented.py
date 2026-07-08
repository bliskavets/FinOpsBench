import argparse

from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    get_primary_network_id,
    get_total_route_miles,
    get_owned_route_miles,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of Union Pacific's rail network that is owned (augmented DB)."
    )
    parser.add_argument(
        "--output", required=True, help="File where the answer should be written"
    )
    args = parser.parse_args()

    # Step-1: Discover companies available (not strictly required but shows multi-hop).
    companies = list_all_companies()
    target_name = "Union Pacific Corporation"
    if target_name not in companies:
        raise ValueError("Target company not present in database – generation error")

    # Step-2: Resolve the company_id for Union Pacific.
    company_id = get_company_id_by_name(target_name)

    # Step-3: Identify the primary rail network for that company.
    network_id = get_primary_network_id(company_id)

    # Step-4: Retrieve total and owned route-mile statistics for fiscal year 2017.
    fiscal_year = 2017
    total_route_miles = get_total_route_miles(network_id, fiscal_year)
    owned_route_miles = get_owned_route_miles(network_id, fiscal_year)

    # Step-5: Compute the percentage (rounded to the nearest whole number).
    percentage_owned = round(owned_route_miles / total_route_miles * 100)
    answer = f"{percentage_owned}%"

    # Step-6: Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
