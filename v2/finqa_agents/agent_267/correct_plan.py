import argparse
from tools import get_sales_percentage, calculate_ratio, list_units_for_year


def derive_ratio_for_2018() -> float:
    """Derive the grocery-to-health&wellness ratio for fiscal-year 2018."""
    fiscal_year = 2018

    # Optional sanity-check: make sure the strategic units we need are present
    available_units = [u.lower() for u in list_units_for_year(fiscal_year)]
    required = {"grocery", "health and wellness"}
    if not required.issubset(available_units):
        missing = required.difference(available_units)
        raise RuntimeError(f"Required unit(s) missing in DB for {fiscal_year}: {missing}")

    grocery_pct = get_sales_percentage("grocery", fiscal_year)
    health_pct = get_sales_percentage("health and wellness", fiscal_year)

    return calculate_ratio(grocery_pct, health_pct)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    ratio = derive_ratio_for_2018()
    answer_str = f"{round(ratio, 1)}"  # one-decimal precision as in ground truth

    with open(args.output, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()