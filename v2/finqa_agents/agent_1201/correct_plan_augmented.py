import argparse
from tools_augmented import (
    list_filings_for_company,
    get_requested_retail_rate_increase_dollars,
    get_net_revenue_increase_dollars,
    dollars_to_millions,
)


def compute_ratio(company: str, year: int) -> float:
    """Compute the requested-to-net increase ratio for a given filing.

    The augmented DB stores monetary values in *raw* US dollars.
    This helper converts both values to millions before dividing so
    that the numerical magnitude stays readable and consistent with
    the wording of the question.
    """
    # --- Hop 1: verify the filing exists ---------------------------------
    available_years = list_filings_for_company(company)
    if year not in available_years:
        raise ValueError(f"No filing for {company} in {year} found. Available: {available_years}")

    # --- Hop 2: fetch raw dollar amounts ---------------------------------
    requested_dollars = get_requested_retail_rate_increase_dollars(company, year)
    net_dollars = get_net_revenue_increase_dollars(company, year)

    if requested_dollars is None or net_dollars is None:
        raise ValueError("Missing monetary metrics in database.")
    if net_dollars == 0:
        raise ZeroDivisionError("Net increase is zero; cannot divide.")

    # --- Hop 3: unit conversion -----------------------------------------
    requested_mln = dollars_to_millions(requested_dollars)
    net_mln = dollars_to_millions(net_dollars)

    # --- Hop 4: final ratio ---------------------------------------------
    return round(requested_mln / net_mln, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file for the answer")
    args = parser.parse_args()

    answer = compute_ratio("Entergy Arkansas", 2016)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()