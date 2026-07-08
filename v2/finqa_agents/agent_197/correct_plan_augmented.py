import argparse
from pathlib import Path

from tools_augmented import (
    search_plants_by_name,
    get_latest_acquisition_by_acquirer,
    get_current_license_expiry,
    extract_year,
    years_between,
)


def main(output_path: Path) -> None:
    """Derive Pilgrim's lease length using ONLY the augmented tools.

    The logic purposefully chains several tool calls so that an LLM agent
    following the same steps cannot skip directly to the final arithmetic.
    """
    # ------------------------------------------------------------------
    # 1. Identify the exact canonical plant name from a fuzzy search.
    # ------------------------------------------------------------------
    candidates = search_plants_by_name("pigr")  # intentionally miss-spelled
    if not candidates:
        # fall back to a closer substring if the miss-spell returned nothing
        candidates = search_plants_by_name("pilg")
    # The correct entry should be the unique match "Pilgrim".
    plant_name = None
    for name in candidates:
        if name.lower().startswith("pilgrim"):
            plant_name = name
            break
    if plant_name is None:
        raise RuntimeError("Unable to locate the Pilgrim plant via fuzzy search.")

    # ------------------------------------------------------------------
    # 2. Retrieve Entergy Corporation's most recent acquisition date.
    # ------------------------------------------------------------------
    acquisition_date = get_latest_acquisition_by_acquirer(plant_name)

    # ------------------------------------------------------------------
    # 3. Retrieve the expiry date of the CURRENT NRC operating license.
    # ------------------------------------------------------------------
    license_expiry_date = get_current_license_expiry(plant_name)

    # ------------------------------------------------------------------
    # 4. Convert both ISO dates to integer calendar years.
    # ------------------------------------------------------------------
    acquired_year = extract_year(acquisition_date)
    expiry_year = extract_year(license_expiry_date)

    # ------------------------------------------------------------------
    # 5. Compute the lease length in years.
    # ------------------------------------------------------------------
    lease_length_years = years_between(acquired_year, expiry_year)

    # ------------------------------------------------------------------
    # 6. Persist the final answer.
    # ------------------------------------------------------------------
    output_path.write_text(str(lease_length_years))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=str)
    args = parser.parse_args()
    main(Path(args.output))
