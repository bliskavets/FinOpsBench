import argparse
import os

# -----------------------------------------------------------------------------
# 1️⃣  Ensure the **augmented** SQLite database exists.  We rebuild it on-the-fly
#     so the script remains self-contained and does not rely on external order
#     of execution.
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_db  # generator from step-5

_DB_PATH = "synthetic_finance.db"  # must coincide with tools_augmented.py
create_db(_DB_PATH)  # idempotent – silently overrides any stale file

# -----------------------------------------------------------------------------
# 2️⃣  Import the public tool APIs that sit on top of the augmented schema.
# -----------------------------------------------------------------------------
from tools_augmented import (
    search_company_by_keyword,
    get_obligation_total_for_company,
    get_total_contractual_payments_for_company,
)

# -----------------------------------------------------------------------------
# 🔧  Helper utilities
# -----------------------------------------------------------------------------

def compute_percentage(part: int, whole: int, decimals: int = 1) -> float:
    """Return `part / whole * 100` rounded to *decimals* decimal places."""
    if whole == 0:
        raise ZeroDivisionError("The grand total of contractual obligations is zero – invalid dataset.")
    return round(part / whole * 100, decimals)


# -----------------------------------------------------------------------------
# 🧠  Deterministic multi-step reasoning that mirrors how an agent would do it.
# -----------------------------------------------------------------------------

def derive_answer() -> str:
    """Follow a 3-hop plan through the tool layer to obtain the requested %."""

    # Step-1 🔍  Locate the exact company record by keyword search (simulates agent behaviour)
    matching_companies = search_company_by_keyword("skyworks")
    if not matching_companies:
        raise ValueError("Skyworks company not found in DB.")
    # There is only one real match – use the first element
    company = matching_companies[0]

    # Step-2 📊  Fetch the two monetary figures that feed into the ratio
    lease_total = get_obligation_total_for_company(company, "operating lease obligations")
    overall_total = get_total_contractual_payments_for_company(company)

    # Step-3 ➗  Calculate percentage & format
    pct = compute_percentage(lease_total, overall_total, decimals=1)
    return f"{pct}%"


# -----------------------------------------------------------------------------
# CLI entry-point – writes the answer to the requested path
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the share of operating lease obligations within total contractual payments (augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    answer = derive_answer()

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
