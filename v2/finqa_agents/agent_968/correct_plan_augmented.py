import argparse
from tools_augmented import (
    list_companies,
    list_years_for_company,
    list_cash_component_names,
    get_component_amount,
)

TARGET_COMPANY = "BlackRock"
TARGET_COMPONENT = "cash and cash equivalents ( 1 )"


def _select_company() -> str:
    """Return the canonical company name that matches TARGET_COMPANY."""
    companies = list_companies()
    # Use a case-insensitive match just in case the DB capitalisation changes.
    for name in companies:
        if name.lower() == TARGET_COMPANY.lower():
            return name
    raise ValueError(f"{TARGET_COMPANY} not found in database. Available: {companies}")


def _ensure_component_exists(company: str, year: int) -> None:
    """Guard against schema drift by verifying that the target component exists."""
    components = list_cash_component_names(company, year)
    if TARGET_COMPONENT not in components:
        raise ValueError(
            f"Component '{TARGET_COMPONENT}' not present for {company} in {year}. Found: {components}"
        )


def compute_cash_difference(company: str, comp_name: str, year_new: int, year_old: int) -> int:
    """Retrieve the specified component for two years and return the difference."""
    # Ensure component exists for both years (multi-hop validation)
    _ensure_component_exists(company, year_new)
    _ensure_component_exists(company, year_old)

    amt_new = get_component_amount(company, year_new, comp_name)
    amt_old = get_component_amount(company, year_old, comp_name)
    return amt_new - amt_old


def main():
    parser = argparse.ArgumentParser(
        description="Compute the cash difference between 2017 and 2016 for BlackRock using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final numeric answer.")
    args = parser.parse_args()

    # Step 1: Dynamically locate the company (hop 1)
    company = _select_company()

    # Step 2: Discover which fiscal years are recorded (hop 2)
    years_available = list_years_for_company(company)
    if not {2016, 2017}.issubset(years_available):
        raise ValueError(f"Expected years 2016 and 2017 not found. Available: {years_available}")

    # Step 3 & 4: Validate that the relevant component exists for each year and fetch amounts (hop 3+)
    cash_difference = compute_cash_difference(company, TARGET_COMPONENT, 2017, 2016)

    # Step 5: Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(cash_difference))


if __name__ == "__main__":
    main()
