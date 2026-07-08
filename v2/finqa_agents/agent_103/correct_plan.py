import argparse
from tools import (
    list_available_property_categories,
    get_category_square_feet,
    compute_percentage,
)


def derive_us_property_share() -> str:
    """Derive the percentage of the company’s total property that is located
    in the United States using only the exposed tools.
    """
    # 1. Discover which categories are available (not strictly necessary for
    #    the arithmetic, but demonstrates multi-tool usage and guards against
    #    hard-coding.
    categories = [c.lower() for c in list_available_property_categories()]
    if "total" not in categories:
        raise RuntimeError("Required 'total' category missing from data set")

    # 2. Fetch the square-foot figures for the United States slice and the
    #    worldwide total.
    us_sqft = get_category_square_feet("total", "united_states")
    worldwide_sqft = get_category_square_feet("total", "total")

    # 3. Convert to a percentage using the helper utility.
    answer = compute_percentage(us_sqft, worldwide_sqft, precision=1)
    return answer


def main(output_path: str):
    answer = derive_us_property_share()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where answer will be written")
    args = parser.parse_args()
    main(args.output)
