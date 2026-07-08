import argparse
from tools import find_company_id, get_net_revenue, calculate_growth_rate

COMPANY_NAME = "Entergy New Orleans, Inc."


def main(output_path: str):
    # Step 1: Locate the internal ID for the company of interest
    company_id = find_company_id(COMPANY_NAME)
    if company_id is None:
        raise ValueError(f"Company '{COMPANY_NAME}' was not found in the database.")

    # Step 2: Retrieve net-revenue figures for the two consecutive years
    revenue_2015 = get_net_revenue(company_id, 2015)
    revenue_2016 = get_net_revenue(company_id, 2016)

    if revenue_2015 is None or revenue_2016 is None:
        raise ValueError("Required net-revenue figures are missing from the database.")

    # Step 3: Calculate the year-over-year growth rate, formatted as a percentage string
    answer = calculate_growth_rate(revenue_2015, revenue_2016, precision=1)

    # Step 4: Persist the answer so the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2016 net-revenue growth for Entergy New Orleans, Inc.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()
    main(args.output)
