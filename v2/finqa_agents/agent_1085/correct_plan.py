import argparse
from pathlib import Path

# Import tool abstractions that sit on top of the SQLite DB
from tools import (
    get_aircraft_fuel_expense_millions,
    get_fuel_percentage_of_total_operating_expenses,
    calculate_total_operating_expenses,
)


def main(output_path: Path):
    """Compute the total mainline operating expenses for 2014 using the
    public tool API and persist the answer to *output_path*.
    """
    target_year = 2014

    # 1️⃣  Retrieve the basic numeric figures via the toolkit -----------------
    fuel_expense_mil = get_aircraft_fuel_expense_millions(target_year)
    pct_of_total = get_fuel_percentage_of_total_operating_expenses(target_year)

    if fuel_expense_mil is None or pct_of_total is None:
        raise RuntimeError(
            f"Required data for year {target_year} not found in synthetic DB."
        )

    # 2️⃣  Derive total operating expenses via the helper tool ---------------
    total_operating_exp_mil = calculate_total_operating_expenses(
        fuel_expense_mil, pct_of_total
    )

    # 3️⃣  The ground-truth answer is expected as an integer (millions USD) ----
    answer_str = str(int(round(total_operating_exp_mil)))

    # 4️⃣  Persist the answer ---------------------------------------------------
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    main(args.output)