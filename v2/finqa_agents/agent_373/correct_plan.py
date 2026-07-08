import argparse

from tools import (
    get_cumulative_return,
    calculate_difference,
    format_as_percentage,
)

# ---------------------------------------------------------------------------
# Constants that define the specific query requirements for this task.
# ---------------------------------------------------------------------------
TARGET_DATE = "12/31/2014"
UPS_ENTITY = "united parcel service inc ."
SP500_ENTITY = "standard & poor 2019s 500 index"


def main():
    """Obtain the answer using the public tool interface and write it out."""

    parser = argparse.ArgumentParser(description="Compute the requested percentage difference.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # 1. Retrieve cumulative returns for both entities via the abstraction layer.
    ups_return = get_cumulative_return(UPS_ENTITY, TARGET_DATE)
    sp500_return = get_cumulative_return(SP500_ENTITY, TARGET_DATE)

    # 2. Compute the arithmetic difference (UPS – S&P 500).
    diff_value = calculate_difference(ups_return, sp500_return)

    # 3. Convert to a human-readable percentage string.
    answer = format_as_percentage(diff_value)

    # 4. Persist the final answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()