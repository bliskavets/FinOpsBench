import argparse


def calculate_percentage(us_gas_bcf: float, na_gas_bcf: float) -> str:
    """Return percentage of North America gas that comes from U.S. onshore rounded to 2 decimals."""
    if na_gas_bcf == 0:
        raise ValueError("Total North America gas volume cannot be zero.")
    percentage = (us_gas_bcf / na_gas_bcf) * 100
    # round to two decimals as in the report
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of North America gas coming from U.S. onshore.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Values extracted from the provided table in the scenario description
    us_onshore_gas_bcf = 736  # gas produced in U.S. onshore (bcf)
    north_america_onshore_gas_bcf = 935  # total North America onshore gas (bcf)

    answer = calculate_percentage(us_onshore_gas_bcf, north_america_onshore_gas_bcf)

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()