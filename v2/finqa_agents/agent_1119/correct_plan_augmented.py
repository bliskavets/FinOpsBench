import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    list_companies,
    get_company_id,
    list_metrics_for_company,
    get_metric_id,
    list_years_for_metric,
    get_yearly_amount,
    calculate_difference,
)

TARGET_COMPANY_CANONICAL = "Entergy Arkansas Inc."
TARGET_METRIC_CANONICAL = "net revenue"


def pick_target_company(companies: List[str]) -> str:
    """Return the exact name of the company that matches the canonical label.

    The DB may contain the name with different casing.  We therefore do a
    case-insensitive match first, then return the actual DB entry to preserve
    exact spelling.
    """
    for name in companies:
        if name.lower() == TARGET_COMPANY_CANONICAL.lower():
            return name
    raise ValueError("Target company not found in database.")


def select_comparison_years(years: List[int]) -> tuple[int, int]:
    """Choose the two most recent consecutive fiscal years from the list."""
    if len(years) < 2:
        raise ValueError("Need at least two fiscal years to compute a change.")
    years_sorted = sorted(years)
    return years_sorted[-2], years_sorted[-1]  # (older, newer)


def main():
    parser = argparse.ArgumentParser(description="Compute net change in net revenue (augmented plan)")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Discover the company entry.
    company_name_db = pick_target_company(list_companies())
    company_id = get_company_id(company_name_db)

    # 2️⃣  Verify the metric exists for this company.
    metrics_for_co = list_metrics_for_company(company_id)
    if TARGET_METRIC_CANONICAL not in metrics_for_co:
        raise ValueError(f"Metric '{TARGET_METRIC_CANONICAL}' not recorded for {company_name_db}.")
    metric_id = get_metric_id(TARGET_METRIC_CANONICAL)

    # 3️⃣  Determine which years to compare (last two available).
    years_available = list_years_for_metric(company_id, metric_id)
    year_old, year_new = select_comparison_years(years_available)

    # 4️⃣  Retrieve the amounts for those years.
    amount_old = get_yearly_amount(company_id, metric_id, year_old)
    amount_new = get_yearly_amount(company_id, metric_id, year_new)

    # 5️⃣  Compute the net change.
    net_change = calculate_difference(amount_new, amount_old, decimals=1)

    # 6️⃣  Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(f"{net_change:.1f}")


if __name__ == "__main__":
    main()
