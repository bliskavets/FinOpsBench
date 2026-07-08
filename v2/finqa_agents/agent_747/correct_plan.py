import argparse
from pathlib import Path

# Import the abstractions the agent will eventually use.
from tools import get_index_value, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Deterministic correct plan to answer the LKQ cumulative return question.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Fetch the starting and ending index values through the tools.
    # ------------------------------------------------------------------
    company_name = "lkq corporation"
    start_date = "2007-12-31"
    end_date = "2012-12-31"

    start_val = get_index_value(company_name, start_date)
    end_val = get_index_value(company_name, end_date)

    # ------------------------------------------------------------------
    # 2) Compute percentage change with the helper tool.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(start_val, end_val)

    # Round to the nearest whole percent in keeping with the wording of the
    # question ("percentage of cumulative return" is normally shown as an
    # integer in proxy statements).
    answer_str = f"{int(round(pct_change))}%"

    # ------------------------------------------------------------------
    # 3) Persist the answer.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
