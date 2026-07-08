import argparse
from pathlib import Path

from tools import (
    fetch_cumulative_return,
    get_default_initial_investment,
    compute_percentage_change,
)


def main(output_path: str):
    """Derive the cumulative five-year return for Edwards Lifesciences.

    Logical steps (each backed by a tool call):
      1. Retrieve the baseline investment amount (Tool: get_default_initial_investment).
      2. Look-up the 2013 cumulative total return for Edwards Lifesciences
         (Tool: fetch_cumulative_return).
      3. Compute the percentage change between the baseline and the 2013 value
         (Tool: compute_percentage_change).
      4. Pretty-print the figure with two decimal places and a percent sign.
    """

    # 1. Baseline amount assumed in the scenario ($100 at 31-Dec-2008)
    baseline = get_default_initial_investment()

    # 2. 2013 cumulative return for Edwards Lifesciences
    ending_value = fetch_cumulative_return("Edwards Lifesciences", 2013)
    if ending_value is None:
        raise RuntimeError("Could not find cumulative return for Edwards Lifesciences, 2013")

    # 3. Compute cumulative percentage increase
    cumulative_pct = compute_percentage_change(baseline, ending_value)

    # 4. Format result
    answer = f"{cumulative_pct:.2f}%"

    # Persist answer
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the five-year cumulative return answer.")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    main(args.output)
