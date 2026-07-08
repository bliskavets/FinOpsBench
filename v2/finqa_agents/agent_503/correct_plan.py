import argparse
from tools import (
    get_obligation_amount,
    get_total_contractual_obligations,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of total contractual obligations represented by non-cancelable operating leases."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # Step 1: Fetch the amount for non-cancelable operating leases.
    leases_total = get_obligation_amount("noncancelable_operating_leases")
    if leases_total is None:
        raise RuntimeError("Could not retrieve amount for non-cancelable operating leases.")

    # Step 2: Fetch the overall contractual-obligations total.
    overall_total = get_total_contractual_obligations()
    if overall_total is None:
        raise RuntimeError("Could not retrieve overall total of contractual obligations.")

    # Step 3: Calculate the percentage.
    answer = calculate_percentage(leases_total, overall_total)

    # Step 4: Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
