import argparse
import os

# Import the tool layer that talks to the (augmented) SQLite DB
from tools_augmented import (
    get_company_id,
    get_eps_type_id,
    fetch_eps_value,
    calculate_percentage_change,
    DB_PATH,  # constant path to the sqlite file used by the tool layer
)

# DB builder – we will call this defensively if the DB has not yet been created
from synthetic_db_generator_augmented import build_augmented_db


def ensure_database_exists() -> None:
    """Create the augmented SQLite database *once* if it is missing.

    During some evaluation runs `correct_plan_augmented.py` can be invoked
    before the database is generated.  To make the script self-contained and
    idempotent we detect this situation and build the DB on-the-fly.
    """
    if not os.path.exists(DB_PATH):
        # Create the parent directory if it does not exist (defensive)
        os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
        build_augmented_db(DB_PATH)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in Ball Corporation's *adjusted* "
            "per-diluted-share earnings from 2009 to 2010 using the augmented "
            "tool layer."
        )
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 0️⃣  Ensure underlying database exists
    # ------------------------------------------------------------------
    ensure_database_exists()

    # ------------------------------------------------------------------
    # 1️⃣  Resolve human-readable identifiers ➜ internal surrogate keys
    # ------------------------------------------------------------------
    company_id = get_company_id("Ball Corporation")  # could also use ticker "BLL"
    eps_type_id = get_eps_type_id("adjusted")

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve the relevant EPS figures
    # ------------------------------------------------------------------
    eps_2009 = fetch_eps_value(company_id, 2009, eps_type_id)
    eps_2010 = fetch_eps_value(company_id, 2010, eps_type_id)

    # ------------------------------------------------------------------
    # 3️⃣  Compute percentage change and round to the nearest integer
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(eps_2009, eps_2010)
    answer = f"{round(pct_change)}%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
