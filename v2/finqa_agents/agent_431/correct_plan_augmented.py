import argparse

from tools_augmented import (
    get_company_id_by_name,
    get_current_obligation_period,
    get_lease_obligation,
    get_total_lease_obligation,
)


COMPANY_NAME = "Marathon Oil Corporation"
LEASE_TYPE = "operating"


def compute_percentage(numerator: float, denominator: float) -> int:
    """Return the percentage (rounded to nearest whole number)."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    return round((numerator / denominator) * 100)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of operating leases that are currently due for Marathon Oil Corporation using the augmented tool set.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # 1) Resolve the internal company ID for Marathon
    marathon_id = get_company_id_by_name(COMPANY_NAME)
    if marathon_id is None:
        raise RuntimeError(f"Company '{COMPANY_NAME}' not found in the database.")

    # 2) Determine which period label represents the current bucket
    current_period = get_current_obligation_period(marathon_id)
    if current_period is None:
        raise RuntimeError("Current obligation period not configured for Marathon.")

    # 3) Fetch the obligation amount for that period (operating leases only)
    current_amount = get_lease_obligation(marathon_id, LEASE_TYPE, current_period)

    # 4) Fetch the total operating lease obligation
    total_amount = get_total_lease_obligation(marathon_id, LEASE_TYPE)

    # 5) Compute the percentage
    pct = compute_percentage(current_amount, total_amount)
    answer = f"{pct}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
