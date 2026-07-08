import argparse
from typing import List

from tools_augmented import (
    list_snapshot_dates,
    list_component_types_for_snapshot,
    get_component_amount,
    sum_components,
    simple_math_percentage,
)


def choose_snapshot(target: str, available: List[str]) -> str:
    """Return the exact target date if present; otherwise pick the latest date
    that is not later than the target (this mirrors logic in the simpler plan
    and adds robustness if the augmented DB is tweaked)."""
    if target in available:
        return target
    # Fallback – pick the most recent snapshot <= target
    not_later = [d for d in available if d <= target]
    if not not_later:
        raise RuntimeError("No suitable snapshot date found in database.")
    return sorted(not_later)[-1]


def compute_heloc_percentage(snapshot_date: str) -> int:
    """Compute rounded percentage of HELOC loans within total portfolio."""
    # 1. Identify which component types exist for the snapshot.
    components = list_component_types_for_snapshot(snapshot_date)
    if not components:
        raise ValueError(f"Snapshot {snapshot_date} has no component data.")

    # 2. Obtain HELOC amount specifically.
    heloc_amount = get_component_amount(snapshot_date, "HELOC")
    if heloc_amount is None:
        raise ValueError("HELOC component missing – cannot compute answer.")

    # 3. Calculate total portfolio by summing all components discovered.
    total_amount = sum_components(snapshot_date, components)
    if total_amount is None or total_amount == 0:
        raise ValueError("Total amount missing or zero – cannot compute percentage.")

    # 4. Percentage math.
    pct_float = simple_math_percentage(heloc_amount, total_amount)
    return round(pct_float)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Discover snapshot dates present in the DB.
    available_dates = list_snapshot_dates()
    if not available_dates:
        raise RuntimeError("Database appears empty – run the DB generator first.")

    target_date = choose_snapshot("2015-12-31", available_dates)

    percentage = compute_heloc_percentage(target_date)

    answer = f"{percentage}%"
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
