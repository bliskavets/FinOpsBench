import argparse
from pathlib import Path

from tools import (
    get_plant_acquisition_date,
    get_plant_license_expiry_date,
    extract_year,
    years_between,
)


def main(output_path: Path):
    """Derive the length of Pilgrim's lease strictly via the exposed tools."""
    plant_name = "Pilgrim"

    # 1. Retrieve the raw ISO-formatted dates from the database.
    acquisition_date = get_plant_acquisition_date(plant_name)
    expiry_date = get_plant_license_expiry_date(plant_name)

    # 2. Convert both dates to their calendar years.
    acquired_year = extract_year(acquisition_date)
    expiry_year = extract_year(expiry_date)

    # 3. Compute the difference in years (lease length).
    lease_length_years = years_between(acquired_year, expiry_year)

    # 4. Persist the answer as a plain string.
    output_path.write_text(str(lease_length_years))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=str, help="Destination file path for the answer.")
    args = parser.parse_args()
    main(Path(args.output))