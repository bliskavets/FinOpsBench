import argparse
from tools import (
    get_annual_lease_obligation,
    get_total_future_commitments,
    calculate_percentage,
)


def solve_question() -> str:
    """Use the public tools to derive the final answer for the user question."""
    # Step 1 – obtain the 2016 lease-obligation figure
    lease_2016 = get_annual_lease_obligation("2016")  # in millions

    # Step 2 – obtain the 2016 total future-commitment figure
    total_2016 = get_total_future_commitments("2016")  # in millions

    # Step 3 – compute what percentage the lease amount represents of the total
    answer = calculate_percentage(lease_2016, total_2016, precision=0)

    return answer  # e.g. "12%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the requested percentage using the provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    result = solve_question()

    # Persist the answer so the test harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
