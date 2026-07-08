import argparse
from pathlib import Path

from tools import fetch_net_revenue, calculate_percent_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # Step-1: gather the two numbers we need via the provided tools
    # -------------------------------------------------------------
    revenue_2013 = fetch_net_revenue(2013)
    revenue_2014 = fetch_net_revenue(2014)

    # -------------------------------------------------------------
    # Step-2: compute the percentage change using the helper tool
    # -------------------------------------------------------------
    pct_change = calculate_percent_change(revenue_2013, revenue_2014)

    # -------------------------------------------------------------
    # Step-3: produce the final, human-readable answer string
    # -------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    # -------------------------------------------------------------
    # Step-4: write the answer to the requested output file
    # -------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()