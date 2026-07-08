import argparse
from tools_augmented import (
    list_available_companies,
    list_years_for_company,
    calculate_annual_net_revenue,
)


def compute_net_change_for_entergy_texas() -> float:
    """Compute the net change in net revenue for Entergy Texas, Inc. (2008 vs 2007).

    Steps (multi-hop, mirroring what an autonomous agent is expected to do):
    1. Discover that "Entergy Texas, Inc." exists among the companies.
    2. Retrieve all fiscal years for which the company has data.
    3. Identify the two target years (2007 and 2008 – earliest & latest).
    4. Obtain the *annual* net-revenue figures by summing quarterly numbers
       (via the helper tool `calculate_annual_net_revenue`).
    5. Return the rounded difference (2008 minus 2007).
    """

    company_name = "Entergy Texas, Inc."

    # 1. Verify the company is present (defensive programming)
    companies = list_available_companies()
    if company_name not in companies:
        raise ValueError(f"{company_name} not found in available companies: {companies}")

    # 2. Get all years that have quarterly data
    years = list_years_for_company(company_name)
    if 2007 not in years or 2008 not in years:
        raise ValueError("Required fiscal years 2007 and 2008 are not present in the DB.")

    # 3. We specifically need the change 2008 – 2007
    revenue_2007 = calculate_annual_net_revenue(company_name, 2007)
    revenue_2008 = calculate_annual_net_revenue(company_name, 2008)

    # 4. Compute net change and round to one decimal place (per the scenario)
    net_change = round(revenue_2008 - revenue_2007, 1)
    return net_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    result = compute_net_change_for_entergy_texas()

    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()