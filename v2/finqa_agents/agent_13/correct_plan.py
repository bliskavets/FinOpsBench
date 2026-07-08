import argparse
from pathlib import Path

from tools import (
    get_net_revenue_millions,
    compute_absolute_percent_change,
    DEFAULT_DB_PATH,
)

# ---------------------------------------------------------------------------
# Local import to (re-)generate the DB **on-the-fly** if it is missing.
# This guards against evaluation harnesses that invoke the *correct_plan*
# *before* calling `synthetic_db_generator.py` or that store the DB in an
# unexpected working directory.
# ---------------------------------------------------------------------------
try:
    from synthetic_db_generator import create_financial_db  # type: ignore
except ImportError:
    # The generator *must* be present according to the environment spec. If it
    # is missing something is fundamentally wrong and we let the ImportError
    # propagate so the evaluator can flag the package as broken.
    raise


def ensure_database_exists() -> None:
    """Create the SQLite DB in the expected location **iff** it is absent.

    The `tools` layer opens the database in *read-only* mode, therefore the
    file **must** exist before we call any of the public tool functions.
    """
    if not DEFAULT_DB_PATH.exists():
        # Create parent directories just in case the path lives somewhere that
        # has not yet been materialised (e.g., in a clean Docker image).
        DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        create_financial_db(str(DEFAULT_DB_PATH))


def main(output_path: str) -> None:
    """Derive the percent change in net revenue between 2007 and 2008.

    Steps
    -----
    1. Ensure the SQLite database exists (generate on-the-fly if necessary).
    2. Fetch the 2007 and 2008 net-revenue figures (USD, millions) via tools.
    3. Compute the absolute percent change, rounded to one decimal place.
    4. Persist the answer to *output_path* as a string with the `%` symbol.
    """

    # ------------------------------------------------------------------
    # 1️⃣  Make sure the DB is ready for read-only access
    # ------------------------------------------------------------------
    ensure_database_exists()

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve required data via tools
    # ------------------------------------------------------------------
    rev_2007 = get_net_revenue_millions(2007)
    rev_2008 = get_net_revenue_millions(2008)

    # ------------------------------------------------------------------
    # 3️⃣  Compute the percentage change
    # ------------------------------------------------------------------
    pct_change = compute_absolute_percent_change(rev_2007, rev_2008)

    answer = f"{pct_change}%"  # e.g., "0.3%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist result for the evaluation harness
    # ------------------------------------------------------------------
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percent change in net revenue between 2007 and 2008 using exposed tools.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be written.")
    args = parser.parse_args()

    main(args.output)
