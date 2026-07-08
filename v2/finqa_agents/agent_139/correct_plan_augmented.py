import argparse
from tools_augmented import (
    search_company_ids_by_name,
    get_period_id,
    get_metric_value,
    calculate_shares_outstanding,
)

# ---------------------------------------------------------------------------
# Correct plan (augmented environment)
# ---------------------------------------------------------------------------
# Logical steps implemented below:
#   1. Locate the company of interest ("Republic Services") via a *name* search
#      – this yields its internal company‐id.
#   2. Resolve the reporting-period (full fiscal year 2008) for that company
#      to obtain the period-id used as foreign-key in the facts table.
#   3. Pull the two required facts for that period:
#        • income from continuing operations available to common stockholders
#        • basic earnings per share
#   4. Feed both figures into the canonical EPS formula to derive the weighted-
#      average basic shares outstanding (in **millions**).
#   5. Persist the answer (rounded to one decimal place) to the output path.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ── Step 1: company lookup via *name* substring ────────────────────────
    matching_cids = search_company_ids_by_name("Republic")
    if not matching_cids:
        raise RuntimeError("No company containing 'Republic' found in the DB.")
    # In the synthetic dataset the first (and only) hit corresponds to
    # Republic Services, Inc.
    company_id = matching_cids[0]

    # ── Step 2: get FY-2008 reporting period id ────────────────────────────
    period_id = get_period_id(company_id, fiscal_year=2008)

    # ── Step 3: fetch raw metric values ────────────────────────────────────
    income_mil = get_metric_value(
        period_id,
        "income_from_continuing_operations_available_to_common_stockholders",
    )
    basic_eps = get_metric_value(period_id, "basic_earnings_per_share")

    # ── Step 4: compute shares outstanding ────────────────────────────────
    shares_outstanding_mil = calculate_shares_outstanding(income_mil, basic_eps)

    # ── Step 5: output ────────────────────────────────────────────────────
    with open(args.output, "w") as f:
        f.write(f"{shares_outstanding_mil}")


if __name__ == "__main__":
    main()
