import argparse

# Import high-level tools that abstract database access
from tools import get_units_by_category, calculate_percentage


def main(out_path: str) -> None:
    """Derive the requested percentage strictly through the exposed tools.

    Steps:
    1. Retrieve the count of units classified as *unconsolidated*.
    2. Retrieve the *total* units count across all ownership categories.
    3. Compute the percentage of (1) over (2) rounded to two decimals.
    4. Persist the answer as plain text to *out_path*.
    """

    unconsolidated_units = get_units_by_category("unconsolidated")
    total_units = get_units_by_category("total")

    # Basic validation to fail loudly if the database content is corrupt.
    if unconsolidated_units is None or total_units is None:
        raise RuntimeError("Required data missing from the database.")

    answer = calculate_percentage(unconsolidated_units, total_units, decimals=2)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the correct plan to obtain the answer.")
    parser.add_argument("--output", required=True, help="File path to write the final answer to")
    args = parser.parse_args()

    main(args.output)
