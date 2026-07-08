import argparse
import os
import sqlite3
from typing import Tuple

# ---------------------------------------------------------------------------
# First-party imports – our own project modules
# ---------------------------------------------------------------------------

# The tool layer that hides all SQL intricacies
from tools_augmented import (
    get_total_balance_million,
    convert_million_to_billion,
    round_up_to_tenth,
    get_balance_component,
    convert_unit,
)

# The augmented DB generator we may need to invoke on-the-fly
from synthetic_db_generator_augmented import build_augmented_db

# ---------------------------------------------------------------------------
# Constants specific to the question
# ---------------------------------------------------------------------------

YEAR: int = 2010
CATEGORY: str = "securities purchased under resale agreements"
FAIR_VALUE_METHOD_CODE: str = "FV"
DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – ensure the augmented DB exists and contains the expected schema
# ---------------------------------------------------------------------------

def _db_has_years_table(db_path: str) -> bool:
    """Return True if *db_path* exists and contains the `years` table."""
    if not os.path.exists(db_path):
        return False
    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='years';"
            )
            return cur.fetchone() is not None
    except sqlite3.DatabaseError:
        # Corrupted or incompatible DB – treat as missing
        return False


def ensure_augmented_db() -> None:
    """Create the augmented synthetic DB *once* if it is not already present."""
    if _db_has_years_table(DB_PATH):
        return  # All good

    # Either the file is missing altogether or it is an old/minimal version.
    # Rebuild from scratch so that the expected tables are guaranteed.
    build_augmented_db(DB_PATH)

# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def compute_adjusted_balance() -> str:
    """Compute the 2010 balance (in billions) excluding fair-value portion.

    Multi-hop path (mirrors what an agent is expected to do):

    1. Retrieve the total year-end balance *in millions* (tool 1).
    2. Convert that figure to *billions* (tool 2).
    3. Apply JPMorgan Chase rounding convention – round *up* to the next
       0.1 billion (tool 3).
    4. Retrieve the fair-value component amount + its unit (tool 4).
    5. Convert that component to *billions* if it is not already (tool 5).
    6. Subtract the fair-value component from the rounded headline figure.
    7. Round the result to one decimal place and return as string.
    """

    # Make sure the underlying database is ready.
    ensure_augmented_db()

    # Step 1 – total balance in millions
    total_millions: float = get_total_balance_million(YEAR, CATEGORY)

    # Step 2 – convert to billions
    total_billions_raw: float = convert_million_to_billion(total_millions)

    # Step 3 – round *up* to the nearest 0.1 billion
    total_billions_display: float = round_up_to_tenth(total_billions_raw)

    # Step 4 – fetch fair-value slice
    fv_amount, fv_unit = get_balance_component(YEAR, CATEGORY, FAIR_VALUE_METHOD_CODE)

    # Step 5 – ensure the FV component is expressed in billions
    fv_amount_billion: float = convert_unit(fv_amount, fv_unit, "billion")

    # Step 6 – exclude the fair-value portion
    adjusted_billions: float = total_billions_display - fv_amount_billion

    # Step 7 – final formatting (single decimal place)
    return str(round(adjusted_billions, 1))

# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Compute adjusted 2010 balance.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer: str = compute_adjusted_balance()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
