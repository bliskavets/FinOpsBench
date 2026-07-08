import argparse
import runpy
import sqlite3
from pathlib import Path
from typing import List

from tools_augmented import (
    list_available_years,
    get_movements_for_year,
    filter_movements_by_type,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Helper utilities (private to this correct-plan implementation)              
# ---------------------------------------------------------------------------
_DB_FILE = Path("synthetic_finance.db")
_GENERATOR_PATH = Path(__file__).with_name("synthetic_db_generator_augmented.py")


def _ensure_augmented_db_has_data() -> None:
    """Make sure the *augmented* database exists **and** contains the required
    fiscal years (2009 & 2010).  If either condition is not met we (re)generate
    the DB by executing *synthetic_db_generator_augmented.py* in-process.
    """
    # Helper that attempts to query the years; returns list or empty on error
    def _try_get_years() -> List[int]:
        try:
            return list_available_years()
        except (sqlite3.OperationalError, FileNotFoundError):
            # DB missing or wrong schema (e.g. old version) ⇒ treat as no years
            return []

    years = _try_get_years()
    if 2009 in years and 2010 in years:
        return  # ✅ all good

    # Either DB is missing, or it contains the *old* schema.  Re-generate.
    if _DB_FILE.exists():
        _DB_FILE.unlink()  # start from a clean slate

    # Execute the generator script as if it were run via `python …`.
    runpy.run_path(str(_GENERATOR_PATH), run_name="__main__")

    # Sanity-check one last time
    years = _try_get_years()
    if 2009 not in years or 2010 not in years:
        raise RuntimeError("Failed to create augmented DB with required years.")


def _extract_year_end_balance(year: int) -> float:
    """Return the single *balance_end* amount for the given fiscal *year*."""
    movements = get_movements_for_year(year)
    end_balances: List[float] = filter_movements_by_type(movements, "balance_end")
    if not end_balances:
        raise ValueError(f"No year-end balance recorded for year {year}.")
    return end_balances[0]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % change in warranty reserve between 2009 and 2010 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Ensure that the augmented DB is present & correctly populated ------
    _ensure_augmented_db_has_data()

    # 2️⃣  Extract year-end balances via two-step tool usage -------------------
    balance_2009 = _extract_year_end_balance(2009)
    balance_2010 = _extract_year_end_balance(2010)

    # 3️⃣  Compute the percentage change --------------------------------------
    pct_change = calculate_percentage_change(balance_2009, balance_2010)
    answer = f"{round(pct_change)}%"

    # 4️⃣  Write answer to the requested output file ---------------------------
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
