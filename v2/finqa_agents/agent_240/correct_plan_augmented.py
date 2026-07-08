import argparse
from tools_augmented import (
    get_property_id_by_name,
    get_average_rent_psf,
)

"""correct_plan_augmented.py
This script follows a short deterministic chain of tool calls to compute the
required value – the change in *average annual rent per square foot* from 2004
to 2005 for Vornado’s New-Jersey industrial warehouse portfolio.
Steps
-----
1. Resolve the human-readable property name ("NJ Industrial Warehouses") to its
   internal `property_id` using `get_property_id_by_name`.
2. Query the average rent for 2005 with `get_average_rent_psf`.
3. Query the average rent for 2004 with the same tool.
4. Subtract the 2004 figure from the 2005 figure.
5. Format the numeric result into a compact string and save it to the path
   supplied via `--output`.
"""

TARGET_PROPERTY_NAME = "NJ Industrial Warehouses"  # inserted by the DB generator
YEAR_OLD = 2004
YEAR_NEW = 2005

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: translate name -> ID
    prop_id = get_property_id_by_name(TARGET_PROPERTY_NAME)

    # Step 2 & 3: fetch the two yearly rents
    rent_new = get_average_rent_psf(prop_id, YEAR_NEW)
    rent_old = get_average_rent_psf(prop_id, YEAR_OLD)

    # Step 4: compute delta
    delta = rent_new - rent_old

    # Step 5: tidy formatting (e.g. 0.23, avoid trailing zeros)
    formatted = f"{delta:.2f}"
    if "." in formatted:
        formatted = formatted.rstrip("0").rstrip(".")

    with open(args.output, "w") as f:
        f.write(formatted)


if __name__ == "__main__":
    main()