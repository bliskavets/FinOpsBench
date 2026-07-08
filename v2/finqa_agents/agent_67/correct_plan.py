import argparse

# Importing the exposed tools created in tools.py
from tools import get_obligation_breakdown, compute_percentage


def generate_answer() -> str:
    """Follow the correct multi-step plan to obtain the final answer.

    Steps
    -----
    1. Pull the monetary breakdown for the obligation category ``operating leases``.
    2. Extract the amount that is due in less than one year (numerator).
    3. Extract the total amount of operating lease obligations (denominator).
    4. Calculate the percentage (rounded to the nearest whole number) using
       the dedicated arithmetic helper exposed as a tool.
    """
    # 1. Fetch structured data for the required obligation type.
    breakdown = get_obligation_breakdown("operating leases")
    if not breakdown:
        raise RuntimeError("Could not locate data for 'operating leases'.")

    # 2. & 3. Pull the relevant numeric values.
    due_lt_year = breakdown["due_lt_1yr"]
    total = breakdown["total"]

    # 4. Compute the percentage utilising the arithmetic helper.
    answer = compute_percentage(due_lt_year, total, round_to=0)
    return answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the correct plan and write the answer to a file.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be stored.")
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()