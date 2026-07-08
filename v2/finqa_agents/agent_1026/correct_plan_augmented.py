import argparse

from tools_augmented import (
    get_company_id_by_name,
    list_lease_ids,
    get_all_payments_for_lease,
)

TARGET_COMPANY = "Analog Devices, Inc."


def compute_percentage_due_after_five_years() -> str:
    """Compute % of future minimum rental payments due after 5 years.

    Logic (using augmented-DB abstractions):
      1. Resolve the company id for Analog Devices, Inc.
      2. Retrieve IDs of all operating-type lease contracts for that company.
      3. For each lease, fetch its full payment schedule (year_offset → amount).
      4. Aggregate (a) total of all offsets, (b) amount at offset 6, which
         represents payments due *after five years*.
      5. Compute (later / total) × 100, round to one decimal place, append "%".
    """
    company_id = get_company_id_by_name(TARGET_COMPANY)

    operating_lease_ids = list_lease_ids(company_id, lease_type="operating")
    if not operating_lease_ids:
        raise ValueError("No operating leases found for the target company")

    total_payments = 0
    later_year_payments = 0  # offset 6 corresponds to payments after year 5

    for lease_id in operating_lease_ids:
        schedule = get_all_payments_for_lease(lease_id)
        total_payments += sum(schedule.values())
        later_year_payments += schedule.get(6, 0)

    if total_payments == 0:
        raise ValueError("Total future minimum rental payments cannot be zero.")

    percentage = later_year_payments / total_payments * 100
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute portion of rental payments due after 5 years (augmented DB).")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_percentage_due_after_five_years()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
