import argparse
from tools import get_all_controversy_ranges, expand_year_range


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1: Obtain all inclusive year ranges that are under controversy
    ranges = get_all_controversy_ranges()

    # Step 2: For each range, expand it into individual years
    years_under_controversy = set()
    for start_year, end_year in ranges:
        years_under_controversy.update(expand_year_range(start_year, end_year))

    # Step 3: Count distinct years
    answer = str(len(years_under_controversy))

    # Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()