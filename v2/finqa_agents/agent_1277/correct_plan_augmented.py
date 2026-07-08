import argparse
from tools_augmented import (
    list_companies,
    get_company_id,
    get_reports_for_company,
    get_depreciation_amount,
    compute_difference,
)


def main(output_path: str):
    # 1. Identify the company of interest by browsing the list of companies
    target_name = "Federal Realty Investment Trust"
    companies = list_companies()
    if target_name not in companies:
        raise ValueError(f"{target_name} not found in DB companies list")

    company_id = get_company_id(target_name)
    if company_id is None:
        raise ValueError("Could not resolve company id for target company")

    # 2. Fetch all Schedule III reports for that company up to 2007 (inclusive)
    reports = get_reports_for_company(
        company_id=company_id, report_type="Schedule III", end_year=2007
    )
    if not reports:
        raise ValueError("No Schedule III reports found for the target company")

    # 3. Locate the reports for 2006 and 2007
    report_by_year = {r["fiscal_year"]: r["report_id"] for r in reports}
    if 2006 not in report_by_year or 2007 not in report_by_year:
        raise ValueError("Missing required fiscal years in the available reports")

    rid_2006 = report_by_year[2006]
    rid_2007 = report_by_year[2007]

    # 4. Extract the deductions amounts for each year
    amt_2006 = get_depreciation_amount(rid_2006, "deductions")
    amt_2007 = get_depreciation_amount(rid_2007, "deductions")

    if amt_2006 is None or amt_2007 is None:
        raise ValueError("Deductions category missing in one of the target reports")

    # 5. Compute the requested increase (2007 – 2006)
    increase = compute_difference(amt_2007, amt_2006)

    # 6. Persist answer
    with open(output_path, "w") as f:
        f.write(str(increase))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
