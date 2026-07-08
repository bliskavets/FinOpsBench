import argparse
from tools import (
    get_cumulative_value,
    calculate_return_percentage,
    calculate_outperformance,
)


# ---------------------------------------------------------------------------
# This script follows the exact reasoning path an agent is expected to mimic
# using the public tools contained in tools.py.  No hidden shortcuts are used.
# ---------------------------------------------------------------------------

def main(output_path: str):
    """Derive the answer to the question and persist it to *output_path*."""

    # 1. Retrieve starting and ending cumulative values for Apple Inc.
    apple_start = get_cumulative_value("apple inc.", "2008-09-30")
    apple_end = get_cumulative_value("apple inc.", "2013-09-30")

    # 2. Retrieve starting and ending cumulative values for the benchmark
    #    (S&P 500 index).
    sp500_start = get_cumulative_value("s&p 500 index", "2008-09-30")
    sp500_end = get_cumulative_value("s&p 500 index", "2013-09-30")

    # 3. Calculate the total return percentages for both series.
    apple_return_pct = calculate_return_percentage(apple_start, apple_end)
    sp500_return_pct = calculate_return_percentage(sp500_start, sp500_end)

    # 4. Determine Apple’s outperformance relative to the S&P 500.
    outperformance_pct = calculate_outperformance(apple_return_pct, sp500_return_pct)

    # 5. Format the answer exactly as required (e.g., "270%").
    answer = f"{int(outperformance_pct)}%"

    # 6. Persist the answer so that the evaluation script can read it.
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute Apple Inc. outperformance over the S&P 500 index using provided tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    main(args.output)
