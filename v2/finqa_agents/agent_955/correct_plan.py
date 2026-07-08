import argparse
from tools import get_operating_profits_for_two_years, calculate_percentage_change

# ---------------------------------------------------------------------------
# Correct plan for solving the task using ONLY the public tools
# ---------------------------------------------------------------------------

def main() -> str:
    """Derive the answer to the question using the exposed tools.

    Steps:
        1. Retrieve the industry segment operating profits for 2004 and 2005.
        2. Compute the percentage change from 2004 (old) to 2005 (new).
        3. Round to the nearest integer and format with a percent symbol.
    """
    # 1. Get the two required numbers in a single hop via the helper tool.
    profits = get_operating_profits_for_two_years(2005, 2004)
    value_2005 = profits[2005]
    value_2004 = profits[2004]

    # 2. Calculate the percentage change.
    pct_change = calculate_percentage_change(value_2005, value_2004)

    # 3. Round and format.
    pct_change_rounded = int(round(pct_change))  # e.g. -4.76 → -5
    answer = f"{pct_change_rounded}%"  # Negative sign will be included automatically.

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    result = main()

    # Persist the answer so that the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
