import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
#  We *first* guarantee the correct (augmented) database is present.  Running
#  the generator here makes the script self-contained and immune to situations
#  where an earlier, simpler DB version exists in the workspace.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database

# After the DB has been (re)built we can safely import the tool layer that
# talks to it in **read-only** mode.
from tools_augmented import (
    get_company_total_mw,
    list_company_totals,
    sum_numbers,
    calculate_percentage,
    format_as_percentage,
)

DB_PATH = Path("synthetic_finance.db")


def solve() -> str:
    """Return the final answer as a string such as ``"26.5%"``."""
    # ---------------------------------------------------------------------
    # Ensure the augmented DB exists and contains the 2008 disclosure data
    # ---------------------------------------------------------------------
    build_database(DB_PATH)

    # 1️⃣  Entergy Louisiana capability (MW) for fiscal year 2008
    el_capability = get_company_total_mw("entergy louisiana", year=2008)

    # 2️⃣  Compute the denominator – sum of *all* Entergy-system companies
    all_totals = list_company_totals(year=2008, include_aggregate=False)
    entergy_system_totals = [tot for name, tot in all_totals
                              if name.lower().startswith("entergy ") or name.lower() == "system energy"]
    system_total_capability = sum_numbers(entergy_system_totals)

    # 3️⃣  Calculate and format the percentage (one decimal place)
    pct_value = calculate_percentage(el_capability, system_total_capability, decimals=1)
    return format_as_percentage(pct_value, decimals=1)


def main(output_path: str):
    answer = solve()
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer.")
    args = parser.parse_args()
    main(args.output)
