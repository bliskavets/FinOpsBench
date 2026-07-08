import argparse

# Import the high-level tools an autonomous agent would have access to
from tools import (
    get_unrecognized_prior_service_cost,
    get_prepaid_pension_cost,
    calculate_percentage,
)


def main():
    """Derive the requested percentage using the dedicated tools.

    Steps (all via tools):
        1. Pull the unrecognized prior service cost for 1998-12-31.
        2. Pull the prepaid pension cost for the same date.
        3. Compute the percentage (one decimal place).
    The result (e.g., "37.8%") is written to the file supplied by
    --output.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Step 1 & 2 – data retrieval via tools
    date = "1998-12-31"
    prior_service_cost = get_unrecognized_prior_service_cost(date)
    prepaid_pension_cost = get_prepaid_pension_cost(date)

    # Step 3 – percentage calculation via helper tool
    answer = calculate_percentage(prior_service_cost, prepaid_pension_cost, decimals=1)

    # Persist the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
