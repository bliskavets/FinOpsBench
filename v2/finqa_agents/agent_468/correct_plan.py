import argparse
from pathlib import Path

# Import the tools that were exposed in tools.py
from tools import get_sour_percentage, subtract


def main():
    parser = argparse.ArgumentParser(
        description="Compute the change (2012 – 2011) in the percentage of sour crude production."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the individual percentages using the provided tool.
    # ------------------------------------------------------------------
    pct_2012 = get_sour_percentage(2012)
    pct_2011 = get_sour_percentage(2011)

    # ------------------------------------------------------------------
    # Step-2: Compute the change via the arithmetic helper tool.
    # ------------------------------------------------------------------
    change = subtract(pct_2012, pct_2011)

    # ------------------------------------------------------------------
    # Step-3: Persist the final answer.
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(change), encoding="utf-8")


if __name__ == "__main__":
    main()
