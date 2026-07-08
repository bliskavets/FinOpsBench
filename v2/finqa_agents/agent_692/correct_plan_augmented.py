import argparse
import os
import sqlite3
import sys
from pathlib import Path

# Tools exposed to the *agent* and used here as well
from tools_augmented import (
    list_companies,
    get_company_id,
    list_company_plans,
    get_plan_liability,
    calculate_ratio,
)

# We also import the DB generator so we can (re-)build the DB on-the-fly if
# the required tables / data are missing.
import synthetic_db_generator_augmented as db_gen

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _db_has_augmented_schema() -> bool:
    """Return True if the *augmented* schema (with `companies` table) exists."""
    if not DB_PATH.exists():
        return False

    try:
        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='companies';")
        return cur.fetchone() is not None
    except sqlite3.Error:
        return False
    finally:
        con.close()


def _ensure_augmented_db():
    """Guarantee that the augmented DB (step-5 schema) is present.

    If the DB file is missing *or* contains only the earlier minimal schema,
    we rebuild it in-place using the generator from step-5.
    """

    if _db_has_augmented_schema():
        # Already good to go
        return

    # Rebuild database from scratch
    if DB_PATH.exists():
        DB_PATH.unlink()  # remove outdated file so we start clean

    # The generator's helper functions create_schema / populate_data give us
    # full control without wrangling argparse.  We replicate the generator's
    # logic here.
    con = sqlite3.connect(DB_PATH)
    try:
        db_gen.create_schema(con)
        db_gen.populate_data(con)
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Main business logic
# ---------------------------------------------------------------------------

def derive_answer() -> str:
    """Compute the ratio of accrued severance liabilities (2008 / 2007).

    The function first ensures the augmented database exists, then walks
    through the multi-hop reasoning chain an agent is expected to follow.
    """

    # Safety-net – make sure DB is in the expected augmented state
    _ensure_augmented_db()

    # 1️⃣  Verify the target company is present
    companies = list_companies()
    target_name = "Mastercard"
    if target_name not in companies:
        raise RuntimeError(f"{target_name!r} missing even after DB rebuild → data-gen bug.")

    # 2️⃣  Resolve company_id
    company_id = get_company_id(target_name)

    # 3️⃣  Find the Severance benefit plan
    severance_plans = list_company_plans(company_id, plan_type="Severance")
    if not severance_plans:
        raise RuntimeError("No Severance plan found for Mastercard – DB corruption?")

    plan_id, _plan_name, _plan_type = severance_plans[0]

    # 4️⃣  Pull liabilities for 2008 & 2007
    liability_2008 = get_plan_liability(plan_id, 2008)
    liability_2007 = get_plan_liability(plan_id, 2007)

    # 5️⃣  Compute ratio rounded to two decimals
    return calculate_ratio(liability_2008, liability_2007, decimals=2)


# ---------------------------------------------------------------------------
# CLI entry-point (writes answer to --output path)
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Correct plan – augmented (ratio 2008 / 2007)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    try:
        answer = derive_answer()
    except Exception as exc:
        # Emit helpful detail to stderr and exit non-zero so the harness flags it.
        print(f"Error while deriving answer: {exc}", file=sys.stderr)
        sys.exit(1)

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
