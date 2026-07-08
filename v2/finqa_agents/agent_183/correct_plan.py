import argparse
from tools import list_facility_types, get_square_feet, format_percentage

AS_OF_DATE = "2016-12-31"
US_REGION = "United States"
NON_US_REGION = "Other Countries"


def compute_us_facilities_percentage(as_of_date: str) -> str:
    """Compute percentage (rounded) of total major-facility square footage that is
    located in the United States for the given date. Uses only the public tools
    defined in tools.py.
    """
    facility_types = list_facility_types(as_of_date)

    us_total = 0.0
    overall_total = 0.0

    for ftype in facility_types:
        # Square footage in the United States for this facility type
        us_sqft = get_square_feet(ftype, US_REGION, as_of_date)
        # Square footage in other countries for this facility type
        non_us_sqft = get_square_feet(ftype, NON_US_REGION, as_of_date)

        us_total += us_sqft
        overall_total += us_sqft + non_us_sqft  # accumulate both regions

    # Convert to percentage string like "56%"
    return format_percentage(us_total, overall_total)


def main():
    parser = argparse.ArgumentParser(description="Compute % of major facilities in US by sq ft (tools based).")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_us_facilities_percentage(AS_OF_DATE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
