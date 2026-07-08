import argparse
from tools import get_industrial_packaging_sales, list_financial_years


def compute_sales_increase(year_earlier: int, year_later: int) -> int:
    """Compute the sales increase (later – earlier) using the helper tools."""
    # Sanity-check that we actually have data for both years so that the agent
    # fails loudly rather than producing a wrong answer if the DB schema/data
    # change in the future.
    available_years = set(list_financial_years())
    if year_earlier not in available_years or year_later not in available_years:
        raise ValueError(
            f"Financial data missing for {year_earlier} or {year_later}. Available years: {sorted(available_years)}"
        )

    sales_earlier = get_industrial_packaging_sales(year_earlier)
    sales_later = get_industrial_packaging_sales(year_later)

    if sales_earlier is None or sales_later is None:
        raise ValueError("Unexpected NULL encountered while retrieving sales figures.")

    return sales_later - sales_earlier


def main():
    parser = argparse.ArgumentParser(description="Derive the increase in industrial packaging sales from 2007 to 2008.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    increase = compute_sales_increase(2007, 2008)

    # Write the answer as a simple string so that the evaluation harness can
    # perform a straight text comparison.
    with open(args.output, "w") as f:
        f.write(str(increase))


if __name__ == "__main__":
    main()
