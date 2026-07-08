import argparse
from pathlib import Path

# Import the abstractions ("tools") that the agent will eventually rely on
from tools import (
    fetch_surplus_amount,
    calculate_percentage,
)

def compute_answer() -> str:
    """Derive the percentage of 2014 statutory surplus coming from P&C subsidiaries."""
    # 1. Pull the 2014 surplus for the property & casualty subsidiaries
    p_and_c_2014 = fetch_surplus_amount(2014, "property and casualty")

    # 2. Pull the 2014 total statutory surplus for the company
    total_2014 = fetch_surplus_amount(2014, "total")

    # 3. Convert the ratio into a human-readable percentage string with one decimal
    answer = calculate_percentage(p_and_c_2014, total_2014, precision=1)
    return answer


def main(output_path: str):
    answer = compute_answer()
    # Persist the answer so that the evaluation harness can read it
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan for statutory surplus percentage question")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()
    main(args.output)
