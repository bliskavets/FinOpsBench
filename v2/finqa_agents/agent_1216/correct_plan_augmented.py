import argparse

# Import the higher-level abstractions ("tools") that encapsulate every DB
# interaction.  No SQL is written here directly – all data retrieval goes
# through the public helpers exposed to the agent.
from tools_augmented import (
    get_company_id_by_name,
    get_fiscal_year_id,
    list_tax_reconciliation_categories,
    get_tax_reconciliation_header_id,
    get_line_amount,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Constants that define the task
# ---------------------------------------------------------------------------
COMPANY_NAME = "Celanese"
TARGET_YEAR = 2007
TARGET_CATEGORY = "unrecognized_tax_benefits"  # as inserted by the DB generator


# ---------------------------------------------------------------------------
# Core logic (deterministic, no LLM involved)
# ---------------------------------------------------------------------------

def derive_percentage_change() -> str:
    """Return the percentage change (formatted) in Celanese’s unrecognized
    tax-benefit balance during 2007.

    The computation follows these conceptual steps:

    1. Resolve the *company* and *fiscal_year* surrogate keys.
    2. Find the reconciliation *header_id* for the target category.
    3. Pull the opening (Jan-1) and closing (Dec-31) balances via
       *get_line_amount*.
    4. Compute the percentage change using the shared utility.
    5. Format the answer with a single decimal place followed by a percent
       sign, e.g. "3.6%".
    """

    # Step 1 – IDs resolution ------------------------------------------------
    company_id = get_company_id_by_name(COMPANY_NAME)
    fiscal_year_id = get_fiscal_year_id(TARGET_YEAR)

    # Optional sanity: make sure the category exists for that (company, year)
    categories = list_tax_reconciliation_categories(company_id, fiscal_year_id)
    if TARGET_CATEGORY not in categories:
        raise RuntimeError(
            f"Category '{TARGET_CATEGORY}' absent for {COMPANY_NAME} in {TARGET_YEAR}."
        )

    # Step 2 – header lookup --------------------------------------------------
    header_id = get_tax_reconciliation_header_id(
        company_id=company_id,
        fiscal_year_id=fiscal_year_id,
        category=TARGET_CATEGORY,
    )

    # Step 3 – retrieve opening & closing line amounts -----------------------
    opening_balance = get_line_amount(header_id, "balance as of january 1")
    closing_balance = get_line_amount(header_id, "balance as of december 31")

    # Step 4 – compute percentage change ------------------------------------
    pct = calculate_percentage_change(opening_balance, closing_balance)

    # Step 5 – format result --------------------------------------------------
    return f"{pct:.1f}%"


# ---------------------------------------------------------------------------
# CLI wrapper – expected by the autograder
# ---------------------------------------------------------------------------

def main(output_path: str):
    answer = derive_percentage_change()
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the % change in Celanese's unrecognized tax benefits during 2007 (augmented env)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
