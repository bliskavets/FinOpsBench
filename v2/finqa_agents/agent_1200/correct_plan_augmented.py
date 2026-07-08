import argparse
from tools_augmented import (
    list_company_names,
    list_acquisitions_for_target,
    list_financial_metrics,
    get_metric_value,
)


# ---------------------------------------------------------------------------
# Helper functions – each represents a "hop" in the reasoning chain.
# ---------------------------------------------------------------------------

def find_target_name(canonical_name: str) -> str:
    """Return the exact spelling of *canonical_name* as it appears in the DB."""
    canonical_lower = canonical_name.lower()
    for name in list_company_names():
        if name.lower() == canonical_lower:
            return name
    raise ValueError(f"Company '{canonical_name}' not found in database.")


def select_relevant_acquisition(target_name: str) -> int:
    """Pick the ElderTrust deal from the (possibly many) acquisitions list.

    The current dataset contains only one such deal, but the logic is robust: it
    selects the *latest closed* deal for the target, falling back to the first
    entry if closing information is missing.
    """
    acquisitions = list_acquisitions_for_target(target_name)
    if not acquisitions:
        raise ValueError(f"No acquisitions found for target '{target_name}'.")

    # Prefer rows that contain a close date, ordered by chronological close.
    with_close = [a for a in acquisitions if a["close_date"]]
    if with_close:
        sorted_rows = sorted(with_close, key=lambda r: r["close_date"])
    else:
        sorted_rows = acquisitions  # fall back to announcement order
    return sorted_rows[0]["id"]


def pull_metric(acquisition_id: int, metric_key: str) -> float:
    """Retrieve a metric and validate its presence."""
    value = get_metric_value(acquisition_id, metric_key)
    if value is None:
        raise ValueError(
            f"Metric '{metric_key}' not available for acquisition id={acquisition_id}."
        )
    return float(value)


def compute_leverage(total_liab: float, total_assets: float) -> float:
    if total_assets == 0:
        raise ZeroDivisionError("Cannot compute leverage with zero total assets.")
    return round(total_liab / total_assets, 3)


# ---------------------------------------------------------------------------
# main entry-point (command-line friendly)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute ElderTrust leverage ratio using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Hop 1 – determine canonical target name.
    target_name = find_target_name("ElderTrust")

    # Hop 2 – locate the pertinent acquisition row.
    acquisition_id = select_relevant_acquisition(target_name)

    # Hop 3 – pull the two required metrics individually.
    total_assets = pull_metric(acquisition_id, "total_assets_acquired")
    total_liab = pull_metric(acquisition_id, "total_liabilities_assumed")

    # Hop 4 – compute leverage ratio.
    leverage_ratio = compute_leverage(total_liab, total_assets)

    # Persist the answer.
    with open(args.output, "w") as fout:
        fout.write(str(leverage_ratio))


if __name__ == "__main__":
    main()
