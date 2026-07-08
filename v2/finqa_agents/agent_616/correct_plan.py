import argparse

from tools import (
    get_operating_lease_commitment_amount,
    get_operating_lease_total_commitments,
)

def main(output_path: str):
    """Derive the requested percentage using the abstraction tools.

    Steps followed (mirrors how an agent should reason):
        1. Retrieve the 2017 operating-lease commitment amount.
        2. Retrieve the grand-total of operating-lease commitments.
        3. Compute the percentage share of the 2017 figure in the total.
        4. Round to a single decimal place and append the percent sign.
    """
    year_amount = get_operating_lease_commitment_amount("2017")  # in millions
    total_amount = get_operating_lease_total_commitments()        # in millions

    if total_amount == 0:
        raise ZeroDivisionError("Total operating-lease commitments cannot be zero.")

    percentage = round(year_amount / total_amount * 100, 1)
    answer = f"{percentage}%"  # Produce exactly the expected string representation

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2017 operating-lease commitment percentage.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()
    main(args.output)
