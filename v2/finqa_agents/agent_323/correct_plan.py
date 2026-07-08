import argparse

from tools import (
    get_net_undeveloped_acres,
    get_total_net_undeveloped_acres,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1: retrieve data needed for the percentage calculation
    us_acres_2015 = get_net_undeveloped_acres("u.s.", 2015)
    total_acres_2015 = get_total_net_undeveloped_acres(2015)

    # Step 2: compute percentage (rounded to one decimal place)
    answer = calculate_percentage(us_acres_2015, total_acres_2015, decimals=1)

    # Step 3: write the answer so it can be checked later
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
