import argparse
from tools_augmented import (
    list_companies,
    list_fiscal_years_for_company,
    get_revenue,
)


TARGET_COMPANY_NAME = "Aon"  # The company mentioned in the scenario text


def find_company(target: str) -> str:
    """Return the canonical company name from the DB that matches *target*.

    The match is performed case-insensitively so that minor differences in the
    scenario wording do not break the logic.
    """
    companies = list_companies()
    for comp in companies:
        if comp.lower() == target.lower():
            return comp
    raise ValueError(
        f"Company '{target}' not found in database. Available entries: {companies}"
    )


def compute_highest_revenue(company_name: str) -> int:
    """Determine the highest revenue across all fiscal years for *company_name*."""
    years = list_fiscal_years_for_company(company_name)
    if not years:
        raise RuntimeError(f"No fiscal years available for company '{company_name}'.")

    max_rev = None
    for yr in years:
        rev = get_revenue(company_name, yr)
        if (max_rev is None) or (rev > max_rev):
            max_rev = rev
    # We return an *integer* value because the original table contained whole numbers.
    return int(max_rev)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the highest revenue observed for the scenario company using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    canonical_name = find_company(TARGET_COMPANY_NAME)
    answer = compute_highest_revenue(canonical_name)

    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
