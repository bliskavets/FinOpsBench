import argparse
from pathlib import Path

# Import the public tools that are available to the agent.
from tools import (
    get_category_total,
    get_overall_contractual_total,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Derive the percentage share of purchase obligations in total contractual payments.")
    parser.add_argument("--output", required=True, help="File where the answer string should be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: fetch the relevant raw figures from the database via tools.
    # ------------------------------------------------------------------
    purchase_total = get_category_total("purchase obligations")
    overall_total = get_overall_contractual_total()

    # ------------------------------------------------------------------
    # Step-2: transform the raw numbers into the requested percentage.
    # ------------------------------------------------------------------
    pct_value = compute_percentage(purchase_total, overall_total, digits=1)

    # Format precisely as requested (e.g. "44.7%")
    answer = f"{pct_value}%"

    # ------------------------------------------------------------------
    # Persist the answer for the test harness.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
