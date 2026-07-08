import sys
from typing import List

# Import the high-level tools created in tools.py
from tools import (
    get_index_values_in_range,
    calculate_percentage_return,
)


def compute_six_year_return(index_name: str, start_year: int, end_year: int) -> str:
    """High-level helper that stitches together the individual tools to obtain the
    six-year cumulative return for the specified index.
    Steps:
      1. Pull ALL yearly values between the two end-points (inclusive).
      2. Extract the first (initial) and last (final) values from that list.
      3. Delegate the arithmetic to the dedicated percentage-return tool.
      4. Round to nearest whole percent and format as a string with a % sign.
    """
    # Tool 1: fetch the ordered list of yearly values
    values: List[float] = get_index_values_in_range(index_name, start_year, end_year)

    if len(values) < 2:
        raise ValueError("Not enough data points returned to compute a return.")

    initial_value = values[0]
    final_value = values[-1]

    # Tool 2: compute percentage change
    pct_return = calculate_percentage_return(initial_value, final_value)

    # Convert to whole-number percent as asked in the question
    answer = f"{round(pct_return)}%"
    return answer


def main():
    # ----- Parse CLI argument for the output path -----
    output_path = None
    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        if idx + 1 < len(sys.argv):
            output_path = sys.argv[idx + 1]

    # According to the question
    index_name = "dow jones u.s. technology supersector index"
    start_year = 2011
    end_year = 2016

    answer = compute_six_year_return(index_name, start_year, end_year)

    if output_path:
        with open(output_path, "w") as f:
            f.write(answer)
    else:
        print(answer)


if __name__ == "__main__":
    main()
