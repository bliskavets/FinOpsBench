import argparse
from tools import list_available_years, fetch_revenue_for_year


def compute_highest_revenue() -> int:
    """Use the public tool interface to determine the maximum revenue value."""
    years = list_available_years()
    if not years:
        raise RuntimeError("No financial years found in database, cannot compute answer.")

    # Initialise with first year
    max_revenue = fetch_revenue_for_year(years[0])

    # Iterate over remaining years and find maximum
    for yr in years[1:]:
        revenue = fetch_revenue_for_year(yr)
        if revenue > max_revenue:
            max_revenue = revenue
    return max_revenue


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer must be stored")
    args = parser.parse_args()

    answer = compute_highest_revenue()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()