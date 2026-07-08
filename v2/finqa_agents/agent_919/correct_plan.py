import argparse
from typing import List

from tools import get_net_loss_reclassified, list_fiscal_years


def compute_average(values: List[float]) -> float:
    """Return arithmetic mean of a non-empty list of floats."""
    if not values:
        raise ValueError("Cannot compute average of empty list")
    return sum(values) / len(values)


def main(output_path: str):
    # Define the fiscal year range of interest (inclusive)
    start_year = 2017
    end_year = 2019

    # Obtain the list of fiscal years using the provided tool
    years = list_fiscal_years(start_year, end_year)

    # Retrieve the net loss for each year using the database abstraction tool
    yearly_losses = [get_net_loss_reclassified(year) for year in years]

    # Compute the average loss across the period
    avg_loss = compute_average(yearly_losses)

    # Round to one decimal place to match expected formatting
    answer_str = f"{round(avg_loss, 1)}"

    # Write the answer to the designated output file
    with open(output_path, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average net loss on commodity positions reclassified (2017-2019).")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()
    main(args.output)
