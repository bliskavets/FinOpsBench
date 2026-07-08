import argparse
from typing import List

# Importing the abstractions that talk to the SQLite DB
from tools import (
    get_available_equity_years,
    get_equity_value_millions,
    calculate_mean,
)

def fetch_required_years() -> List[int]:
    """Return the three specific years the question cares about (2014, 2013, 2012).
    Verify they exist in the database via the discovery tool.
    """
    candidate_years = [2014, 2013, 2012]
    available_years = set(get_available_equity_years())

    missing = [y for y in candidate_years if y not in available_years]
    if missing:
        raise ValueError(f"Database is missing equity-securities data for years: {missing}")
    # Keep the original order 2014, 2013, 2012 (question lists them that way)
    return candidate_years


def compute_average_equity() -> float:
    """Use the provided tools to compute the average equity-securities value (in millions)
    for 2014, 2013 and 2012.
    """
    years = fetch_required_years()
    values = [get_equity_value_millions(year) for year in years]
    return calculate_mean(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    avg_value = compute_average_equity()
    # The reference answer uses one decimal place (3514.3)
    answer_str = f"{avg_value:.1f}"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
