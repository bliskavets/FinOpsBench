import argparse

from tools import get_year_end_asset_retirement_obligation, add_numbers


def main():
    parser = argparse.ArgumentParser(
        description="Compute the combined 2002 & 2003 year-end asset-retirement obligations (in millions)."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # Step 1: fetch each year-end obligation separately via dedicated DB-backed tools
    obligation_2002 = get_year_end_asset_retirement_obligation(2002)
    obligation_2003 = get_year_end_asset_retirement_obligation(2003)

    # Step 2: combine the two numbers using a separate arithmetic helper tool
    total_obligation = add_numbers([obligation_2002, obligation_2003])

    # Output the answer as a plain string
    with open(args.output, "w") as f:
        f.write(str(total_obligation))


if __name__ == "__main__":
    main()
