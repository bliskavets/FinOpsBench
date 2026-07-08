import argparse

# Import augmented toolset
from tools_augmented import (
    list_available_companies,
    get_company_id,
    get_eps,
    get_share_count,
    get_reported_net_income,
)


def find_target_company() -> str:
    """Identify the company that appears to match the scenario description.

    For realism, we pretend to inspect the list of companies and pick the one
    containing the keyword "Hartford" (the scenario talks about The Hartford).
    """
    for name in list_available_companies():
        if "Hartford" in name:
            return name
    # Fallback: just take the first if nothing matched (should not happen here)
    all_companies = list_available_companies()
    if not all_companies:
        raise RuntimeError("No companies found in the database.")
    return all_companies[0]


def compute_net_income(company_id: int, fiscal_year: int, use_type: str = "basic") -> float:
    """Compute Net Income (in millions USD) via EPS × Shares.

    Args:
        company_id: internal company identifier.
        fiscal_year: year of interest.
        use_type: "basic" or "diluted" (defaults to "basic").
    Returns:
        Net income in millions of dollars (float).
    """
    eps = get_eps(company_id, fiscal_year, eps_type=use_type)
    shares = get_share_count(company_id, fiscal_year, share_type=use_type)
    return eps * shares  # both components already in the right units


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    fiscal_year = 2007

    # 1. Determine the correct company from the database.
    company_name = find_target_company()
    company_id = get_company_id(company_name)

    # 2. First attempt to fetch a directly reported net income (may be None).
    net_income = get_reported_net_income(company_id, fiscal_year)

    # 3. If the value is unavailable, fall back to the fundamental formula.
    if net_income is None:
        net_income = compute_net_income(company_id, fiscal_year, use_type="basic")

    # 4. Format the answer to one decimal place, matching required precision.
    answer_str = f"{net_income:.1f}"

    # 5. Write result to the designated file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
