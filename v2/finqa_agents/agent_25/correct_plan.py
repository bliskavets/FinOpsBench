import argparse
from tools import (
    get_backlog_breakdown_for_segment,
    get_companywide_backlog_breakdown,
    list_available_years,
)


def choose_latest_year() -> int:
    """Pick the most recent fiscal year for which backlog data exist."""
    years = list_available_years()
    if not years:
        raise RuntimeError("Database contains no backlog data")
    return max(years)


def compute_ingalls_portion(year: int) -> str:
    """Return the Ingalls share of total backlog for *year* as a percentage string."""
    # 1) Get Ingalls figures
    ingalls = get_backlog_breakdown_for_segment(year, "Ingalls")
    ingalls_total = ingalls["funded"] + ingalls["unfunded"]

    # 2) Get company-wide figures
    company = get_companywide_backlog_breakdown(year)
    company_total = company["funded"] + company["unfunded"]

    # 3) Compute percentage
    portion = ingalls_total / company_total * 100.0
    return f"{portion:.1f}%"


def main():
    # Step 1: decide which fiscal year the question refers to – we pick the most
    # recent one present in the synthetic DB (2017 in our case).
    target_year = choose_latest_year()

    # Step 2: compute the share for that year.
    return compute_ingalls_portion(target_year)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = main()

    with open(args.output, "w") as f:
        f.write(answer)
