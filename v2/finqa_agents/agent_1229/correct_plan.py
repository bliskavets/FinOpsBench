import argparse

from tools import get_route_miles, get_total_track_miles, compute_percentage

def main() -> str:
    """Compute the percentage of 2013 route miles to total track miles.

    The logic follows exactly the question wording:
      1. Fetch the 2013 route-mile figure via the dedicated tool.
      2. Fetch the 2013 total-track-mile figure via the dedicated tool.
      3. Pass both values to `compute_percentage` to obtain a human-readable
         percentage string formatted to one decimal place.
    """

    year = 2013
    route_miles_2013 = get_route_miles(year)
    total_miles_2013 = get_total_track_miles(year)

    answer = compute_percentage(route_miles_2013, total_miles_2013, decimals=1)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
