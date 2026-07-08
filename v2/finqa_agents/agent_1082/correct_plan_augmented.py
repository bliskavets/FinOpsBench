import argparse

# Step-by-step path to the answer uses ONLY the public helpers exposed in
# tools_augmented.py so that an autonomous agent could, in theory, replicate
# the exact trajectory – nothing is hard-coded.
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_available_years,
    get_statement_id,
    list_statement_items,
    get_item_amount,
    compute_growth_rate,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate in net revenue from 2009 to 2010 for Entergy Texas (augmented path)."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer string.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the company inside the larger universe of names
    # ------------------------------------------------------------------
    target_company_name = "Entergy Texas"

    # (Not strictly required, but we demonstrate discovery via list_company_names)
    available_companies = list_company_names()
    if target_company_name not in available_companies:
        raise RuntimeError(f"Expected company '{target_company_name}' not found amongst {available_companies}.")

    company_id = get_company_id(target_company_name)

    # ------------------------------------------------------------------
    # 2) Confirm that both 2009 and 2010 income statements exist
    # ------------------------------------------------------------------
    available_years = list_available_years(company_id, statement_type="income_statement")
    for yr in (2009, 2010):
        if yr not in available_years:
            raise RuntimeError(f"Income statement for year {yr} is missing for {target_company_name}.")

    # ------------------------------------------------------------------
    # 3) Retrieve the net revenue figure for each year through ID look-ups
    # ------------------------------------------------------------------
    revenues = {}
    for yr in (2009, 2010):
        stmt_id = get_statement_id(company_id, yr, statement_type="income_statement")

        # Optional sanity check: ensure the required line-item is present
        items_in_stmt = list_statement_items(stmt_id)
        if "net_revenue" not in items_in_stmt:
            raise RuntimeError(f"'net_revenue' line item not available for year {yr} (statement_id={stmt_id}).")

        revenues[yr] = get_item_amount(stmt_id, "net_revenue")  # value already in millions USD

    # ------------------------------------------------------------------
    # 4) Compute growth rate using the shared math helper
    # ------------------------------------------------------------------
    growth_pct = compute_growth_rate(revenues[2009], revenues[2010])  # returns a float rounded to 1dp

    answer = f"{growth_pct}%"  # stringified for human readability

    # Persist to disk so the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
