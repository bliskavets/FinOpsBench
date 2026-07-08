import argparse
import os
import sys

# ---------------------------------------------------------------------------
# Guarantee the augmented SQLite database exists before we import any helper
# modules that rely on it.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database

DB_PATH = "synthetic_finance.db"

# Build (or rebuild) the DB if the file is missing.  Using the augmented
# generator ensures we get the richer, multi-table schema.
if not os.path.exists(DB_PATH):
    create_augmented_database(DB_PATH)

# Now it is safe to import the high-level tool abstractions that talk to the
# database.
from tools_augmented import (
    list_metric_names,
    get_metric_id,
    list_years_for_metric,
    get_metric_value,
    compute_difference,
)

# ---------------------------------------------------------------------------
# Core deterministic plan (no LLM / no agent)                                
# ---------------------------------------------------------------------------

TARGET_YEARS = (2014, 2013)  # later, earlier


def locate_target_metric() -> str:
    """Return the *exact* metric name that represents the net derivative
    liabilities under bilateral agreements.  The augmented DB might contain
    many metrics; we look for the one whose name starts with the canonical
    prefix.
    """
    for name in list_metric_names():
        # The generator stored the essential metric with this prefix.
        if name.startswith("net_derivative_liabilities_under_bilateral_agreements"):
            return name
    raise RuntimeError("Target metric not found in database.")


def compute_change_for_metric(metric_name: str, year_later: int, year_earlier: int) -> int:
    """Follow a *multi-hop* retrieval path using the public tools to obtain
    the change between two fiscal years for `metric_name`.
    """
    m_id = get_metric_id(metric_name)

    # Sanity: make sure both years exist for the metric (defensive programming)
    available_years = list_years_for_metric(m_id)
    if year_later not in available_years or year_earlier not in available_years:
        raise ValueError("Required year(s) missing for metric: %s" % metric_name)

    val_later = get_metric_value(m_id, year_later)
    val_earlier = get_metric_value(m_id, year_earlier)

    return compute_difference(val_later, val_earlier)


def main(output_path: str):
    metric_name = locate_target_metric()
    change_millions = compute_change_for_metric(metric_name, *TARGET_YEARS)

    # Persist result
    with open(output_path, "w") as fh:
        fh.write(str(change_millions))


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute change in net derivative liabilities under bilateral agreements (augmented DB version).")
    parser.add_argument("--output", required=True, help="Path to the file where the computed answer should be written.")
    args = parser.parse_args()

    try:
        main(args.output)
    except Exception as exc:
        print(f"[correct_plan_augmented] Failed to compute answer: {exc}", file=sys.stderr)
        sys.exit(1)