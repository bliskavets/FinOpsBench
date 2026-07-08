import argparse
from pathlib import Path

from tools import get_avg_exposure, get_derivative_receivables


def calculate_percentage(avg: float, receivables: float) -> str:
    """Return avg as a percentage of receivables, rounded to whole number."""
    if receivables == 0:
        raise ZeroDivisionError("Derivative receivables figure is zero — cannot compute percentage.")
    pct = round(avg / receivables * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # Step 1 – fetch the required metrics for 2017 via the public tools
    year = 2017
    avg_exposure = get_avg_exposure(year)
    derivative_receivables = get_derivative_receivables(year)

    # Step 2 – compute the desired percentage
    answer = calculate_percentage(avg_exposure, derivative_receivables)

    # Step 3 – persist the answer for evaluation
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
