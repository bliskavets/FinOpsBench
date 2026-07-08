import argparse

from tools import (
    get_region_gas_bcf,
    get_total_north_america_gas,
    calculate_percentage,
)


def main():
    """Compute the required percentage using the abstracted tools and store the result."""
    parser = argparse.ArgumentParser(
        description="Determine what percentage of North-America on-shore gas production comes from U.S. on-shore operations."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer will be written.",
    )
    args = parser.parse_args()

    # STEP 1: Retrieve gas production volumes (Bcf)
    us_gas_bcf = get_region_gas_bcf("u.s. onshore")
    total_na_gas_bcf = get_total_north_america_gas()

    # STEP 2: Calculate the percentage contribution
    answer = calculate_percentage(us_gas_bcf, total_na_gas_bcf)

    # STEP 3: Persist the answer
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()