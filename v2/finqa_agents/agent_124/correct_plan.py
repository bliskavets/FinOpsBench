import argparse
from typing import List

# Import the abstracted data-access tools created in step 3
from tools import list_companies, get_available_years, get_net_revenue


COMPANY_SEARCH_TERM = "Entergy Arkansas"


def find_exact_company() -> str:
    """Return the exact company name that matches our search term.
    We inspect the list of companies that exist in the DB and look for one
    that contains the words "Entergy Arkansas" (case-insensitive).  If none
    is found we raise an error because the downstream logic requires a
    definitive match.
    """
    companies: List[str] = list_companies()
    for comp in companies:
        if COMPANY_SEARCH_TERM.lower() in comp.lower():
            return comp
    raise ValueError("Could not locate the company in the database.")


def choose_years(company_name: str) -> tuple[int, int]:
    """Return the pair of consecutive years needed to compute the net change.
    For this specific task we need 2016 and 2015.  We nevertheless obtain the
    year list dynamically so the code is data-driven and not hard-coded to
    any particular company.
    """
    years = get_available_years(company_name)
    if 2015 not in years or 2016 not in years:
        raise ValueError("Required fiscal years are missing in the DB.")
    return 2015, 2016


def calculate_change(company_name: str, y_prev: int, y_curr: int) -> float:
    """Fetch the two net-revenue figures and compute the rounded difference."""
    rev_prev = get_net_revenue(company_name, y_prev)
    rev_curr = get_net_revenue(company_name, y_curr)
    return round(rev_curr - rev_prev, 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute Entergy Arkansas, Inc.'s 2016 net-revenue change using DB tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # 1. Identify the exact company identifier held in the DB.
    company = find_exact_company()

    # 2. Determine the two fiscal years of interest (2015 → 2016).
    y_prev, y_curr = choose_years(company)

    # 3. Compute the change.
    delta = calculate_change(company, y_prev, y_curr)

    # 4. Persist answer as plain text.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(delta))


if __name__ == "__main__":
    main()
