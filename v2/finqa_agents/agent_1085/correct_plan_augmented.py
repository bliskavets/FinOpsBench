import argparse
from pathlib import Path

# Import the *augmented* tool layer -------------------------------------------
from tools_augmented import (
    get_expense_component_id,
    get_component_amount_millions,
    get_component_percent_of_total,
    calculate_total_operating_expenses,
)


TARGET_YEAR = 2014
FUEL_COMPONENT_NAME = "Fuel"  # exactly as stored in the DB


def main(output: Path):
    """Derive total mainline operating expenses for 2014 using ONLY the
    public, high-level tools that sit on top of the augmented DB.
    The path deliberately involves multiple hops:
        1. map component *name* → component_id
        2. fetch the component's absolute amount (USD-millions)
        3. fetch its percent share of total expenses
        4. compute the total via the helper formula
    """

    # 1️⃣  name → id ----------------------------------------------------------
    comp_id = get_expense_component_id(FUEL_COMPONENT_NAME)
    if comp_id is None:
        raise RuntimeError(f"Component '{FUEL_COMPONENT_NAME}' missing in DB")

    # 2️⃣  obtain raw figures -------------------------------------------------
    fuel_amount_mil = get_component_amount_millions(TARGET_YEAR, component_id=comp_id)
    fuel_pct_total = get_component_percent_of_total(TARGET_YEAR, component_id=comp_id)

    if fuel_amount_mil is None or fuel_pct_total is None:
        raise RuntimeError(f"Required data for year {TARGET_YEAR} not present in DB")

    # 3️⃣  derive total operating expenses (millions USD) --------------------
    total_operating_exp_mil = calculate_total_operating_expenses(
        fuel_amount_mil, fuel_pct_total
    )

    # 4️⃣  Cast to *integer* string, matching the expected answer format
    answer = str(int(round(total_operating_exp_mil)))

    # 5️⃣  Persist answer -----------------------------------------------------
    with open(output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    main(args.output)