import argparse
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_year_id,
    lookup_amount,
    calculate_percentage_growth,
    format_percentage,
)


TARGET_COMPANY = "Acme Corp"  # Flagship company inserted by the generator
TARGET_METRIC = "revenue"
TARGET_YEARS = (2013, 2014)


def fetch_revenue(company: str, year: int) -> float:
    """Helper that resolves all required surrogate keys then returns revenue."""
    company_id = get_company_id(company)
    if company_id is None:
        raise ValueError(f"Company '{company}' not found in DB.")

    metric_id = get_metric_id(TARGET_METRIC)
    if metric_id is None:
        raise ValueError("Metric 'revenue' not found in DB.")

    year_id = get_year_id(year)
    if year_id is None:
        raise ValueError(f"Year {year} not present in DB.")

    amount = lookup_amount(company_id, metric_id, year_id)
    if amount is None:
        raise ValueError(
            f"Revenue amount missing for {company} in fiscal year {year}."
        )
    return amount


def main(output_path: str):
    # Step 1: retrieve revenues for both years via multiple hops through tools
    revenue_2013 = fetch_revenue(TARGET_COMPANY, 2013)
    revenue_2014 = fetch_revenue(TARGET_COMPANY, 2014)

    # Step 2: compute growth rate
    growth_pct = calculate_percentage_growth(revenue_2014, revenue_2013)

    # Step 3: human-friendly formatting
    answer = format_percentage(growth_pct, decimals=1)

    # Persist & return
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
