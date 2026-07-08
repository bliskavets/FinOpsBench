import argparse
from pathlib import Path

# Import tools that provide data access and helper computations.
from tools import (
    fetch_year_end_allowance_balance,
    compute_numeric_difference,
)

# We reuse the database generator as a safety-net in case the DB has not yet
# been created when this script is executed directly.
import synthetic_db_generator


def _ensure_database_exists() -> None:
    """Create the synthetic database if it is missing.

    The rest of the logic depends on the presence of the SQLite file produced
    by ``synthetic_db_generator.py``.  In most evaluation pipelines that file
    will already be present, but calling the generator here makes the script
    idempotent and easier to run in isolation.
    """
    db_path = Path(__file__).parent / "synthetic_finance.db"
    if not db_path.exists():
        synthetic_db_generator.create_db(str(db_path))


def main(output_path: str) -> None:
    """Compute the required decrease and write it to *output_path*.

    Steps
    -----
    1. Ensure the synthetic database is present.
    2. Retrieve the year-end allowance balances for 2018 and 2017 via the
       abstraction layer (`fetch_year_end_allowance_balance`).
    3. Compute their absolute difference with `compute_numeric_difference`.
    4. Persist the numeric answer as a plain string to the specified file.
    """
    _ensure_database_exists()

    # Tool call 1: obtain 2018 balance
    balance_2018 = fetch_year_end_allowance_balance(2018)

    # Tool call 2: obtain 2017 balance
    balance_2017 = fetch_year_end_allowance_balance(2017)

    # Tool call 3: compute the (absolute) difference
    decrease = compute_numeric_difference(balance_2018, balance_2017, absolute=True)

    # Format as an integer string if the value has no fractional part
    answer_str = str(int(decrease)) if decrease.is_integer() else str(decrease)

    # Write the answer
    with open(output_path, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the decrease in the allowance balance from 2017 to 2018.")
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()
    main(args.output)