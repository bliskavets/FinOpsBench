import argparse
from pathlib import Path
import sys

# Import the abstractions (tools) defined for the base environment.
# They wrap every DB interaction we need.
from tools import (
    get_excess_current_over_lifo,
    calculate_percentage_change,
)


def main() -> None:
    """Execute the *human* plan using the published tools.

    1. Retrieve the 2009 figure for the excess of current cost over LIFO cost.
    2. Retrieve the 2008 figure for the same metric.
    3. Feed both numbers into the helper that computes the percentage change.
    4. Persist the answer to the path given via --output.
    """
    parser = argparse.ArgumentParser(description="Compute the required percentage change using the published tools.")
    parser.add_argument("--output", required=True, help="Path where the final answer should be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣ & 2️⃣ Fetch the two disclosure values via the abstraction layer.
    # ------------------------------------------------------------------
    value_2009 = get_excess_current_over_lifo(2009)  # numerator
    value_2008 = get_excess_current_over_lifo(2008)  # denominator

    # ------------------------------------------------------------------
    # 3️⃣ Calculate the percentage change (rounded + suffixed) via tool.
    # ------------------------------------------------------------------
    answer_str = calculate_percentage_change(value_2009, value_2008)

    # ------------------------------------------------------------------
    # 4️⃣ Persist answer for the grader.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
