import argparse

from tools import (
    list_years_with_rsu_data,
    get_nonvested_rsus_count,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Follow the correct plan using the provided tools to compute the answer."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written."
    )
    args = parser.parse_args()

    # 1. Discover which years are available in the database (demonstrates multi-hop usage).
    years = list_years_with_rsu_data()
    if 2012 not in years or 2013 not in years:
        raise ValueError("Required years 2012 and 2013 are missing from RSU dataset.")

    # 2. Retrieve the non-vested RSU counts for each required year.
    rsus_2012 = get_nonvested_rsus_count(2012)
    rsus_2013 = get_nonvested_rsus_count(2013)

    # 3. Calculate the percentage change.
    pct_change = calculate_percentage_change(rsus_2012, rsus_2013)

    # 4. Round to nearest whole percent (matches expected answer format) and add % sign.
    pct_change_rounded = int(round(pct_change))
    answer = f"{pct_change_rounded}%" if pct_change_rounded < 0 else f"+{pct_change_rounded}%"

    # 5. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
