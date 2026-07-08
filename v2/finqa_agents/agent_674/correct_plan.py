import argparse
from tools import list_years_with_tax_rate, get_effective_tax_rate, compute_average


def main(output_path: str):
    """Use the public tools to compute the average effective tax rate.

    The procedure purposefully does not rely on any hidden knowledge of the
    database schema. It strictly follows the public tool interface that an
    agent will also have access to:
        1. Discover which years have data (list_years_with_tax_rate).
        2. For each year, retrieve the rate (get_effective_tax_rate).
        3. Average the resulting list (compute_average).
    """

    years = list_years_with_tax_rate()
    rates = [get_effective_tax_rate(y) for y in years]
    avg_rate = compute_average(rates)

    # Write the numeric answer as required
    with open(output_path, "w") as f:
        f.write(str(avg_rate))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan to compute the average effective income tax rate on continuing operations."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written",
    )
    args = parser.parse_args()

    main(args.output)
