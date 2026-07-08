import argparse
from tools import get_business_unit_revenue, get_all_business_units


def compute_ratio(year: int) -> float:
    """Compute Investor Services to Treasury Services revenue ratio for a given year."""
    # First, make sure both required business units exist for the supplied year.
    available_units = [u.lower() for u in get_all_business_units(year)]
    required = {"treasury services", "investor services"}
    if not required.issubset(set(available_units)):
        missing = required - set(available_units)
        raise RuntimeError(f"Missing required business units for year {year}: {missing}")

    treasury_revenue = get_business_unit_revenue(year, "Treasury Services")
    investor_revenue = get_business_unit_revenue(year, "Investor Services")

    if treasury_revenue == 0:
        raise ZeroDivisionError("Treasury Services revenue is zero, cannot compute ratio.")

    ratio = investor_revenue / treasury_revenue
    return round(ratio, 2)


def main(output_path: str):
    answer = compute_ratio(2003)
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute ratio of Investor Services to Treasury Services revenues for 2003 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
