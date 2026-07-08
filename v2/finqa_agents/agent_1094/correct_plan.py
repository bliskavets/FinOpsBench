import argparse

from tools import (
    get_available_report_years,
    get_total_customers,
    get_estimated_population_served_millions,
)


def compute_customer_penetration(customers: int, population_millions: float) -> int:
    """Compute the customer penetration percentage rounded to the nearest integer."""
    population_absolute = population_millions * 1_000_000
    penetration = customers / population_absolute * 100  # percentage
    return round(penetration)


def main():
    parser = argparse.ArgumentParser(description="Compute customer penetration percentage using tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: find an available report year (take the most recent for safety)
    years = get_available_report_years()
    if not years:
        raise RuntimeError("No report years available in the synthetic database.")
    target_year = max(years)

    # Step 2: fetch total customers and population served for that year
    customers = get_total_customers(target_year)
    population_millions = get_estimated_population_served_millions(target_year)

    # Step 3: compute penetration percentage
    penetration_percent = compute_customer_penetration(customers, population_millions)

    # Step 4: write the answer (as an approximate integer percentage with % sign)
    answer_str = f"{penetration_percent}%"
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
