import argparse
from tools_augmented import (
    list_active_facilities,
    get_latest_metric_for_facility,
    compute_total_credit_limit,
)


def derive_answer() -> str:
    """Derive the portion of the *total* credit-line limits that is provided
    by the *Syndicated Letter of Credit Facility* using ONLY the abstractions
    exposed in ``tools_augmented.py``.

    Logical path (multi-hop):
        1. Discover which facilities are relevant → ``list_active_facilities``.
        2. Fetch the latest *credit_limit* for the *specific* facility of
           interest → ``get_latest_metric_for_facility``.
        3. Compute the grand total of credit limits across all active
           facilities → ``compute_total_credit_limit``.
        4. Calculate the ratio, format with one decimal place, and append the
           percent sign.
    """
    # Step-1: enumerate active facilities (noise facilities were marked inactive)
    active_facs = list_active_facilities()

    # Sanity: the target facility must be among the active ones.
    target_name = "Syndicated Letter of Credit Facility"
    if target_name not in active_facs:
        raise ValueError("Target facility is not active — database inconsistent.")

    # Step-2: credit line limit for the target
    syndicated_limit = get_latest_metric_for_facility(target_name, metric="credit_limit")

    # Step-3: aggregate total across *all* active facilities
    total_limit = compute_total_credit_limit(active_only=True)
    if total_limit == 0:
        raise ZeroDivisionError("No credit limits found; total is zero.")

    # Step-4: compute ratio and format
    pct = syndicated_limit / total_limit * 100.0
    return f"{pct:.1f}%"  # expected: "41.7%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer via augmented tool chain.")
    parser.add_argument("--output", required=True, help="File to write final answer.")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()