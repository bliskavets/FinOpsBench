import argparse

from tools import get_tax_examination_years, calculate_year_span


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – retrieve the first and last open tax years for Mississippi
    start_year, end_year = get_tax_examination_years("mississippi")

    # Step 2 – compute the number of open examination years
    years_open = calculate_year_span(start_year, end_year)

    # Step 3 – write the answer
    with open(args.output, "w") as f:
        f.write(str(years_open))


if __name__ == "__main__":
    main()
