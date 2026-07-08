import argparse
from tools import get_rebased_price, calculate_return, format_percentage

# ---------------------------------------------------------------------------
# This script demonstrates the *reference* reasoning chain that an agent
# should ultimately discover by composing the high-level helper tools defined
# in tools.py.  It retrieves the two necessary rebased price points for the
# S&P 500 index, converts them into a percentage return and finally formats
# the numeric result as a human-readable percentage string.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    index_name = "s&p 500 index"

    # 1) Fetch the rebased price at the time of purchase (end of 2004)
    initial_price = get_rebased_price(index_name, "12/31/04")

    # 2) Fetch the rebased price at the time of sale (end of 2006)
    final_price = get_rebased_price(index_name, "12/31/06")

    # 3) Compute the ROI as a percentage gain/loss
    roi_percent = calculate_return(initial_price, final_price)

    # 4) Convert the numeric ROI into a nicely formatted percentage string
    answer = format_percentage(roi_percent, decimals=1)  # expected: "21.5%"

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()