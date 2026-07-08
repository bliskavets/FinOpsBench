import argparse

from tools import get_total_route_miles, get_owned_route_miles


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of owned route miles using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # Step 1: Identify the fiscal year we need to analyse.  
    # The scenario describes the latest disclosed network statistics, which correspond to fiscal year 2017.
    fiscal_year = 2017

    # Step 2: Retrieve the total size of the network for that year.
    total_route_miles = get_total_route_miles(fiscal_year)

    # Step 3: Retrieve the portion that is owned by the company.
    owned_route_miles = get_owned_route_miles(fiscal_year)

    # Step 4: Compute the ownership percentage.
    percentage_owned = round(owned_route_miles / total_route_miles * 100)

    answer = f"{percentage_owned}%"

    # Step 5: Persist the answer so the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()