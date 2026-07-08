import argparse
from pathlib import Path

# Import ONLY the public tool layer (exactly what an agent would see)
from tools_augmented import (
    list_companies,
    list_metrics_for_company,
    list_years_for_metric,
    fetch_metric_value,
    compute_percentage_change,
)


TARGET_COMPANY_KEYWORDS = [
    "entergy",  # core identifier
    "mississippi",  # subsidiary identifier
]
TARGET_METRIC = "net_revenue"
REFERENCE_YEAR = 2007
CURRENT_YEAR = 2008


def _identify_target_company() -> str:
    """Return the exact company name for *Entergy Mississippi, Inc.* found in DB.

    We search the list of companies for one whose name contains *all* the
    keywords in `TARGET_COMPANY_KEYWORDS` (case-insensitive).  This replicates
    the discovery an external agent may have to perform instead of relying on
    a hard-coded constant.
    """
    candidates = []
    for name in list_companies():
        name_lower = name.lower()
        if all(kw in name_lower for kw in TARGET_COMPANY_KEYWORDS):
            candidates.append(name)
    if len(candidates) != 1:
        raise RuntimeError(
            "Failed to uniquely identify Entergy Mississippi, Inc. in company list"
        )
    return candidates[0]


def _verify_metric_available(company: str):
    """Ensure the desired metric exists for the company; raise otherwise."""
    metrics = list_metrics_for_company(company)
    if TARGET_METRIC not in metrics:
        raise RuntimeError(f"Metric '{TARGET_METRIC}' not present for {company}.")


def _ensure_years_exist(company: str):
    """Confirm both REFERENCE_YEAR and CURRENT_YEAR exist for the metric."""
    years = list_years_for_metric(company, TARGET_METRIC)
    if REFERENCE_YEAR not in years or CURRENT_YEAR not in years:
        raise RuntimeError("Required fiscal years not available in DB for computation.")


def derive_growth_rate() -> str:
    """Main multi-hop logic mirroring what an agent must do to solve task."""
    # Hop 1 – discover / confirm company identity
    company = _identify_target_company()

    # Hop 2 – verify metric availability for that company
    _verify_metric_available(company)

    # Hop 3 – inspect years present for the metric and ensure both years exist
    _ensure_years_exist(company)

    # Hop 4 – fetch the two individual values
    previous_val = fetch_metric_value(company, TARGET_METRIC, REFERENCE_YEAR)
    current_val = fetch_metric_value(company, TARGET_METRIC, CURRENT_YEAR)

    # Hop 5 – compute percentage change via helper tool
    growth_rate = compute_percentage_change(previous_val, current_val, rounding=1)
    return growth_rate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the final answer string will be written.",
    )
    args = parser.parse_args()

    answer = derive_growth_rate()

    # Persist answer
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
