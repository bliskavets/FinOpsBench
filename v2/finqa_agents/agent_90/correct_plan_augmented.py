import argparse
import tools_augmented as tools

"""
correct_plan_augmented.py
-------------------------
Compute the net change in Entergy New Orleans’s receivables from the money pool
between 2015 and 2016, using ONLY the high-level tools provided in
`tools_augmented.py`.

The intended reasoning path is deliberately multi-step so that an agent must:
1. Discover the company id via a fuzzy text search (search_companies).
2. Locate the company’s money-pool account(s) (list_money_pool_account_ids).
3. Pick the relevant account (there is only one real money-pool account for the
   company, but the tool returns a list, keeping the path non-trivial).
4. Compute the year-over-year change with compute_year_over_year_change.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute Entergy New Orleans money-pool receivables change 2015→2016 using augmented tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the company (case-insensitive search).
    # ------------------------------------------------------------------
    candidates = tools.search_companies("Entergy New Orleans")
    if not candidates:
        raise RuntimeError("Unable to locate Entergy New Orleans in company list.")
    # If multiple matches, pick the first exact-name match, else first candidate.
    company_id = None
    for c in candidates:
        if c["name"].lower() == "entergy new orleans":
            company_id = c["company_id"]
            break
    if company_id is None:
        company_id = candidates[0]["company_id"]

    # ------------------------------------------------------------------
    # 2. Retrieve IDs of money-pool accounts for this company.
    #    There should be exactly one, but we code defensively.
    # ------------------------------------------------------------------
    mp_account_ids = tools.list_money_pool_account_ids(company_id)
    if not mp_account_ids:
        raise RuntimeError("No money-pool accounts found for Entergy New Orleans.")

    # Use the first money-pool account id returned.
    account_id = mp_account_ids[0]

    # ------------------------------------------------------------------
    # 3. Compute the net change from 2015 to 2016.
    # ------------------------------------------------------------------
    net_change = tools.compute_year_over_year_change(account_id, 2015, 2016)

    # ------------------------------------------------------------------
    # 4. Persist answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
