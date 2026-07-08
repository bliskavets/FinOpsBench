import argparse

# ---------------------------------------------------------------------------
# Critical fix: make **sure** the augmented database exists *before* we try
# to query it via the tool-layer.  We generate (or overwrite) the DB **first**
# and only then import the tools that rely on its schema.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database


def main(output_path: str) -> None:  # noqa: D401
    """Derive the operating-income growth rate from 2013 → 2014.

    1. Ensure the *augmented* SQLite database (with `financial_values` table) is
       created.  This fixes the prior runtime error where the table did not
       exist because the DB had the older, simpler schema.
    2. Use the high-level tool abstractions to fetch the two numbers.
    3. Compute the percentage change to one decimal place and persist the
       result so the evaluation harness can read it.
    """

    # ---------------------------------------------------------------------
    # 1️⃣  Guarantee the correct DB schema is present
    # ---------------------------------------------------------------------
    # This call is idempotent: it will (re)create *synthetic_finance.db* with
    # the richer schema that includes `financial_values`.
    create_augmented_database()

    # ---------------------------------------------------------------------
    # 2️⃣  Import tool-layer *after* DB creation so that the required tables
    #     certainly exist when the first query is executed.
    # ---------------------------------------------------------------------
    from tools_augmented import (
        get_years_for_metric,
        get_metric_value_for_year,
        calculate_percentage_change,
    )

    # Discover fiscal years that have operating-income figures
    years_with_data = get_years_for_metric("operating_income")

    if 2013 not in years_with_data or 2014 not in years_with_data:
        raise ValueError("Required years (2013/2014) missing for operating_income.")

    # Fetch the actual numbers
    income_2013 = get_metric_value_for_year("operating_income", 2013)
    income_2014 = get_metric_value_for_year("operating_income", 2014)

    # Calculate growth rate to one decimal place, suffixed with '%'
    growth_rate = calculate_percentage_change(income_2014, income_2013, decimal_places=1)

    # Write answer
    with open(output_path, "w") as f:
        f.write(growth_rate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute operating-income growth rate (2013→2014) using augmented tools, after ensuring the DB is in place.)"
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    main(args.output)
