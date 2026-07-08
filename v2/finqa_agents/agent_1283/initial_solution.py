"""initial_solution.py
This script computes the percentage of total inventories that was comprised of
raw materials and packaging in 2007, based on the data given in the scenario
description.  It should be executed with

python initial_solution.py --output path_to_output_file

and it will write the answer as a string to the provided output file.
"""

import argparse
import json


def get_inventory_data_2007():
    """Return the raw numbers for 2007 from the table.

    In a more general setting we might parse the scenario description.  For the
    purpose of this initial, deterministic solution, we embed the numbers that
    appear in the table.  They are taken verbatim from the table contained in
    the prompt.
    """
    # Values are in millions of dollars, as presented in the table.
    data_2007 = {
        "raw_materials_and_packaging": 1154.2,
        "work_in_progress": 95.2,
        "finished_goods": 1008.1,
        "supplies_and_other": 91.0,
        "total": 2348.5,
    }
    return data_2007


def compute_raw_materials_percentage_2007():
    """Compute the share of inventories made up by raw materials & packaging."""
    data = get_inventory_data_2007()
    raw = data["raw_materials_and_packaging"]
    total = data["total"]
    # Calculate percentage and round to nearest whole percent as per standard
    # financial statement presentation.
    percentage = round((raw / total) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute 2007 raw materials inventory share.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = compute_raw_materials_percentage_2007()

    # Write the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # For convenience when running directly, also print to stdout.
    print(answer)


if __name__ == "__main__":
    main()
