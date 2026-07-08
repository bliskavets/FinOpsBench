import argparse
from tools import fetch_aoce_value, list_available_aoce_years, calculate_percentage_change


def main(output_path: str):
    # 1) Discover which years we can work with (demonstrates multi-hop usage of tools).
    years = list_available_aoce_years()

    # We know the question concerns the percentage change between 2006 and 2007.
    if 2006 not in years or 2007 not in years:
        raise ValueError("Required AOCE years are missing from the database.")

    # 2) Retrieve the AOCE figures for those two years.
    aoce_2006 = fetch_aoce_value(2006)
    aoce_2007 = fetch_aoce_value(2007)

    # 3) Compute the rounded percentage change.
    pct_change = calculate_percentage_change(aoce_2006, aoce_2007)

    answer = f"{pct_change}%"

    # 4) Persist the answer for evaluation.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    main(args.output)
